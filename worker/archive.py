"""Zip helpers for the worker.

The worker runs as root, and bot folders are written to by untrusted code: the
uploaded zip, and the compile sandbox (install.sh, the compiler). So nothing
here may follow a symlink or trust a path inside a bot folder:

- unpack() extracts only regular files and directories with safe relative paths.
- scrub() removes everything that isn't a regular file or directory (symlinks,
  FIFOs, sockets, devices). Call it after every sandbox run, before root touches
  the folder again.
- zipFolder() only stores regular files, opened without following symlinks, and
  refuses to write its output through a symlink.
"""

import os
import shutil
import stat
import zipfile

# Generous for a bot, but stops zip bombs from filling the disk.
MAX_UNPACKED_BYTES = 200 * 1024 * 1024
MAX_FILES = 20000


def _safe_member_path(name):
    """Returns a normalised relative path for a zip entry, or None to skip it."""
    name = name.replace("\\", "/")
    if name.startswith("/") or (len(name) > 1 and name[1] == ":"):
        return None
    parts = [p for p in name.split("/") if p not in ("", ".")]
    if not parts or any(p == ".." for p in parts):
        return None
    return os.path.join(*parts)


def unpack(filePath):
    """Unpacks and deletes a zip file into the file's own folder.

    Only regular files and directories are extracted; symlinks, devices and
    entries with absolute or '..' paths are skipped.
    """
    folderPath = os.path.dirname(filePath)
    total = 0
    count = 0
    with zipfile.ZipFile(filePath) as archive:
        for info in archive.infolist():
            relPath = _safe_member_path(info.filename)
            if relPath is None or relPath.split(os.sep)[0] == "__MACOSX":
                continue
            mode = info.external_attr >> 16
            # Many zip tools store permissions without a file type (or no Unix
            # mode at all); only skip entries that say they're something special.
            fileType = stat.S_IFMT(mode)
            if fileType and fileType not in (stat.S_IFREG, stat.S_IFDIR):
                continue  # symlink, device, FIFO, ...
            target = os.path.join(folderPath, relPath)
            if info.is_dir():
                os.makedirs(target, exist_ok=True)
                continue
            count += 1
            total += info.file_size
            if count > MAX_FILES or total > MAX_UNPACKED_BYTES:
                raise ValueError("Bot archive is too large when unpacked")
            os.makedirs(os.path.dirname(target), exist_ok=True)
            # Keep the execute bit (compiled bots run as ./MyBot); never setuid/setgid.
            perms = 0o755 if mode & 0o111 else 0o644
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, perms)
            with archive.open(info) as src, os.fdopen(fd, "wb") as dst:
                shutil.copyfileobj(src, dst)
            os.chmod(target, perms, follow_symlinks=False)
    os.remove(filePath)
    scrub(folderPath)


def scrub(folderPath):
    """Removes every entry under folderPath that isn't a regular file or directory."""
    for rootPath, dirs, files in os.walk(folderPath, topdown=True, followlinks=False):
        for name in dirs + files:
            path = os.path.join(rootPath, name)
            mode = os.lstat(path).st_mode
            if stat.S_ISDIR(mode) or stat.S_ISREG(mode):
                continue
            os.unlink(path)
        # os.walk already lists symlinks to directories under dirs; once unlinked
        # above they must not be descended into.
        dirs[:] = [d for d in dirs if stat.S_ISDIR(os.lstat(os.path.join(rootPath, d)).st_mode)]


def zipFolder(folderPath, destinationFilePath):
    """Zips the regular files in folderPath into destinationFilePath.

    destinationFilePath should be outside folderPath. It's opened with
    O_NOFOLLOW, and source files are opened with O_NOFOLLOW too, so a symlink
    planted by bot code can't redirect either side.
    """
    folderPath = os.path.abspath(folderPath)
    destinationFilePath = os.path.abspath(destinationFilePath)
    if os.path.lexists(destinationFilePath):
        os.unlink(destinationFilePath)
    fd = os.open(destinationFilePath, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
    # strict_timestamps=False: files can carry pre-1980 mtimes (zips built with
    # SOURCE_DATE_EPOCH=0 extract as 1970), which ZIP can't store; clamp them.
    with os.fdopen(fd, "wb") as out, \
         zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as zipFile:
        for rootPath, dirs, files in os.walk(folderPath, topdown=True, followlinks=False):
            dirs[:] = [d for d in dirs if stat.S_ISDIR(os.lstat(os.path.join(rootPath, d)).st_mode)]
            for name in files:
                path = os.path.join(rootPath, name)
                if path == destinationFilePath:
                    continue
                try:
                    srcFd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
                except OSError:
                    continue  # symlink (ELOOP) or vanished
                with os.fdopen(srcFd, "rb") as src:
                    st = os.fstat(src.fileno())
                    if not stat.S_ISREG(st.st_mode):
                        continue  # FIFO, socket, device
                    arcname = os.path.relpath(path, folderPath)
                    info = zipfile.ZipInfo.from_file(path, arcname, strict_timestamps=False)
                    info.compress_type = zipfile.ZIP_DEFLATED
                    info.external_attr = (stat.S_IFREG | (st.st_mode & 0o777)) << 16
                    with zipFile.open(info, "w") as dst:
                        shutil.copyfileobj(src, dst)
