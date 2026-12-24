# compiler.py
# Original Author: Jeff Cameron (jeff@jpcameron.com)

import collections
import errno
import fnmatch
import glob
import json
import os
import os.path
import re
import shutil
import stat
import subprocess
import sys
import time

import archive
import sandbox
from optparse import OptionParser

try:
    from server_info import server_info
    MEMORY_LIMIT = server_info.get('memory_limit', 1500)
except ImportError:
    MEMORY_LIMIT = 1500

BOT = "MyBot"
LANGUAGE_FILE = "LANGUAGE"
SAFEPATH = re.compile('[a-zA-Z0-9_.$-]+$')

class CD(object):
    def __init__(self, new_dir):
        self.new_dir = new_dir

    def __enter__(self):
        self.org_dir = os.getcwd()
        os.chdir(self.new_dir)
        return self.new_dir

    def __exit__(self, type, value, traceback):
        os.chdir(self.org_dir)

def safeglob(pattern):
    safepaths = []
    for root, dirs, files in os.walk("."):
        print("Walking: " + root + " " + ", ".join(dirs) + " " + ", ".join(files))
        files = fnmatch.filter(files, pattern)
        for fname in files:
            print(os.path.splitext(fname)[0])
            if SAFEPATH.match(fname) and os.path.splitext(fname)[0] != "RandomBot":
                safepaths.append(os.path.join(root, fname))
    return safepaths

def safeglob_multi(patterns):
    safepaths = []
    for pattern in patterns:
        safepaths.extend(safeglob(pattern))
    return safepaths

def nukeglob(pattern):
    paths = safeglob(pattern)
    for path in paths:
        try:
            os.unlink(path)
        except OSError as e:
            if e.errno != errno.ENOENT:
                raise

def _run_cmd(cmd, working_dir, timelimit):
    """Runs a shell command inside a throwaway sandbox container.

    Returns (stdout_lines, error_lines). error_lines is empty when the command
    exits 0; otherwise it holds stderr, stdout and the exit code, so compilers
    that report errors on stdout (tsc) still surface them to the player.
    """
    absoluteWorkingDir = os.path.abspath(working_dir)
    # The sandbox runs as an unprivileged user, so it must be able to write here.
    os.system("chmod -R a+rwX " + absoluteWorkingDir)
    docker_cmd = sandbox.docker_run_args(absoluteWorkingDir, mode="compile") + \
        ["sh", "-c", "cd " + absoluteWorkingDir + " && " + cmd]
    print(" ".join(docker_cmd))
    process = subprocess.Popen(docker_cmd, cwd=working_dir, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, stdin=subprocess.DEVNULL)
    try:
        rawOut, rawErrors = process.communicate(timeout=timelimit)
        out = [l for l in rawOut.decode("utf-8", "replace").strip().split("\n") if l.strip()]
        stderr = [l for l in rawErrors.decode("utf-8", "replace").strip().split("\n") if l.strip()]
        errors = [] if process.returncode == 0 else \
            stderr + out + ["Command exited with status %d: %s" % (process.returncode, cmd)]
    except subprocess.TimeoutExpired:
        process.kill()
        out = []
        errors = ["Compilation timed out after %d seconds: %s" % (timelimit, cmd)]
    finally:
        sandbox.cleanup()
        # The sandbox could write here. Before root touches the folder again,
        # drop anything that isn't a plain file or directory (planted symlinks
        # pointing at worker files, FIFOs that would hang a read, ...).
        archive.scrub(absoluteWorkingDir)
    return out, errors


def check_path(path, errors):
    print(path)
    if not os.path.exists(path):
        errors.append("Output file " + str(os.path.basename(path)) + " was not created.")
        return False
    else:
        return True

class Compiler(object):
    def compile(self, globs, errors):
        raise NotImplementedError

class ChmodCompiler(Compiler):
    def __init__(self, language):
        self.language = language

    def __str__(self):
        return "ChmodCompiler: %s" % (self.language,)

    def compile(self, bot_dir, globs, errors, timelimit):
        with CD(bot_dir):
            for f in safeglob_multi(globs):
                try:
                    os.chmod(f, 0o644)
                except Exception as e:
                    errors.append("Error chmoding %s - %s\n" % (f, e))
        return True

class ExternalCompiler(Compiler):
    def __init__(self, args, separate=False, out_files=[], out_ext=None):
        self.args = args
        self.separate = separate
        self.out_files = out_files
        self.out_ext = out_ext
        self.stderr_re = re.compile("WARNING: IPv4 forwarding is disabled")

    def __str__(self):
        return "ExternalCompiler: %s" % (' '.join(self.args),)

    def compile(self, bot_dir, globs, errors, timelimit):
        with CD(bot_dir):
            print("GLOBS: " + ", ".join(globs))
            files = safeglob_multi(globs)
            if (len("".join(globs)) != 0 and len(files) == 0):
                # no files to compile
                return True

        try:
            if self.separate:
                for filename in files:
                    print("file: " + filename)
                    cmdline = " ".join(self.args + [filename])
                    cmd_out, cmd_errors = _run_cmd(cmdline, bot_dir, timelimit)
                    cmd_errors = self.cmd_error_filter(cmd_out, cmd_errors);
                    if not cmd_errors:
                        for ofile in self.out_files:
                            check_path(os.path.join(bot_dir, ofile), cmd_errors)
                        if self.out_ext:
                            oname = os.path.splitext(filename)[0] + self.out_ext
                            check_path(os.path.join(bot_dir, oname), cmd_errors)
                        if cmd_errors:
                            cmd_errors += cmd_out
                    if cmd_errors:
                        errors += cmd_errors
                        return False
            else:
                cmdline = " ".join(self.args + files)
                print("Files: " + " ".join(files))
                cmd_out, cmd_errors = _run_cmd(cmdline, bot_dir, timelimit)
                cmd_errors = self.cmd_error_filter(cmd_out, cmd_errors);
                if not cmd_errors:
                    for ofile in self.out_files:
                        check_path(os.path.join(bot_dir, ofile), cmd_errors)
                    if self.out_ext:
                        for filename in files:
                            oname = os.path.splitext(filename)[0] + self.out_ext
                            check_path(os.path.join(bot_dir, oname), cmd_errors)
                    if cmd_errors:
                        cmd_errors += cmd_out
                if cmd_errors:
                    errors += cmd_errors
                    return False
        except:
            pass
        return True

    def cmd_error_filter(self, cmd_out, cmd_errors):
        cmd_errors = [line for line in cmd_errors if line is None or self.stderr_re.search(line) is None]
        return cmd_errors


class ErrorFilterCompiler(ExternalCompiler):
    def __init__(self, args, separate=False, out_files=[], out_ext=None, stdout_is_error=False, skip_stdout=0, filter_stdout=None, filter_stderr=None):
        ExternalCompiler.__init__(self, args, separate, out_files, out_ext)
        self.stdout_is_error = stdout_is_error
        self.skip_stdout = skip_stdout;
        if filter_stdout is None:
            self.stdout_re = None
        else:
            self.stdout_re = re.compile(filter_stdout)
        if filter_stderr is None:
            self.stderr_re = None
        else:
            self.stderr_re = re.compile(filter_stderr)

    def __str__(self):
        return "ErrorFilterCompiler: %s" % (' '.join(self.args),)

    def cmd_error_filter(self, cmd_out, cmd_errors):
        cmd_errors = ExternalCompiler.cmd_error_filter(self, cmd_out, cmd_errors)

        if self.skip_stdout > 0:
            del cmd_out[:self.skip_stdout]
        # Somehow there are None values in the output
        if self.stdout_re is not None:
            cmd_out = [line for line in cmd_out if
                       line is None or not self.stdout_re.search(line)]
        if self.stderr_re is not None:
            cmd_errors = [line for line in cmd_errors if
                          line is None or self.stderr_re.search(line) is None]
        if self.stdout_is_error:
            return [line for line in cmd_out if line is not None] + cmd_errors

        return cmd_errors

class TargetCompiler(Compiler):
    def __init__(self, args, replacements, outflag="-o"):
        self.args = args
        self.replacements = replacements
        self.outflag = outflag

    def __str__(self):
        return "TargetCompiler: %s" % (' '.join(self.args),)

    def compile(self, bot_dir, globs, errors, timelimit):
        with CD(bot_dir):
            sources = safeglob_multi(globs)

        try:
            for source in sources:
                head, ext = os.path.splitext(source)
                if ext in self.replacements:
                    target = head + self.replacements[ext]
                else:
                    errors.append("Could not determine target for source file %s." % source)
                    return False
                cmdline = " ".join(self.args + [self.outflag, target, source])
                cmd_out, cmd_errors = _run_cmd(cmdline, bot_dir, timelimit)
                if cmd_errors:
                    errors += cmd_errors
                    return False
        except:
            pass
        return True

Language = collections.namedtuple("Language",
        ['name', 'out_file', 'main_code_file', 'command', 'nukeglobs',
            'compilers']
        )

TSC_ARGS = ["tsc", "--target", "ES2020", "--module", "commonjs",
            "--esModuleInterop", "--skipLibCheck",
            "--noEmitOnError", "--types", "node",
            "--typeRoots", "/usr/local/lib/node_modules/@types", "MyBot.ts"]

# go.mod present -> module build; otherwise the starter kit's GOPATH layout (src/hlt).
GO_BUILD = ('if [ -f go.mod ]; then go build -o MyBot .; '
            'else GOPATH="$(pwd)" GO111MODULE=off go build -o MyBot MyBot.go; fi')

# Supported languages. Order matters only for the TypeScript/JavaScript tie-break
# in detect_language.
languages = (
    Language("TypeScript", BOT + ".js", "MyBot.ts",
        "node MyBot.js",
        [],
        [([""], ExternalCompiler(TSC_ARGS))]
    ),
    Language("JavaScript", BOT + ".js", "MyBot.js",
        "node MyBot.js",
        [],
        [(["*.js"], ChmodCompiler("JavaScript"))]
    ),
    Language("Go", BOT, "MyBot.go",
        "./MyBot",
        [BOT],
        [([""], ExternalCompiler([GO_BUILD]))]
    ),
    Language("Python", BOT + ".py", "MyBot.py",
        "python3 MyBot.py",
        ["*.pyc"],
        [(["*.py"], ChmodCompiler("Python"))]
    ),
)


def compile_function(language, bot_dir, timelimit):
    with CD(bot_dir):
        print("cd")
        for glob in language.nukeglobs:
            print("nuke")
            nukeglob(glob)

    errors = []
    for globs, compiler in language.compilers:
        try:
            if not compiler.compile(bot_dir, globs, errors, timelimit):
                return False, errors
        except Exception as exc:
            raise
            errors.append("Compiler %s failed with: %s"
                    % (compiler, exc))
            return False, errors
    print("joining")
    compiled_bot_file = os.path.join(bot_dir, language.out_file)
    print("joined")
    return check_path(compiled_bot_file, errors), errors

_LANG_NOT_FOUND = """Did not find a recognized MyBot.* file.
Please add one of the following filenames to your zip file:
%s"""

def detect_language(bot_dir):
    with CD(bot_dir):
        detected_langs = [
            lang for lang in languages if os.path.exists(lang.main_code_file)
        ]
        names = set(l.name for l in detected_langs)
        if names == {"TypeScript", "JavaScript"}:
            # A TypeScript bot may ship its compiled MyBot.js; the .ts source wins.
            detected_langs = [l for l in detected_langs if l.name == "TypeScript"]
        if len(detected_langs) > 1:
            return None, ['Found multiple MyBot.* files: \n'+
                          '\n'.join([l.main_code_file for l in detected_langs])]
        elif len(detected_langs) == 0:
            return None, [_LANG_NOT_FOUND % (
                '\n'.join(l.name +": "+ l.main_code_file for l in languages),)]
        else:
            return detected_langs[0], None

def detect_language_file(bot_dir):
    # Read at most a short line from a regular file, never through a symlink:
    # a planted LANGUAGE -> /etc/shadow link would otherwise publish its first
    # line as the bot's language.
    path = os.path.join(bot_dir, LANGUAGE_FILE)
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    with os.fdopen(fd, 'rb') as lang_file:
        if not stat.S_ISREG(os.fstat(lang_file.fileno()).st_mode):
            return None
        print("detected %s file" % LANGUAGE_FILE)
        language_name = lang_file.read(64).decode('utf-8', 'replace').split('\n')[0].strip()
    if not re.match(r'^[A-Za-z0-9 +#._-]{1,32}$', language_name):
        return None
    return language_name

def get_run_cmd(submission_dir):
    with CD(submission_dir):
        if os.path.exists('run.sh'):
            with open('run.sh') as f:
                for line in f:
                    if line[0] != '#':
                        return line.rstrip('\r\n')

def get_run_lang(submission_dir):
    with CD(submission_dir):
        if os.path.exists('run.sh'):
            with open('run.sh') as f:
                for line in f:
                    if line[0] == '#':
                        return line[1:-1]

def compile_anything(bot_dir, installTimeLimit=600, timelimit=600, max_error_len = 3072):
    if os.path.exists(os.path.join(bot_dir, "install.sh")):
        # `sh install.sh`: the sandbox user can't chmod a file it doesn't own, so
        # `chmod +x; ./install.sh` silently skipped scripts uploaded without +x.
        _, errors = _run_cmd("sh install.sh", bot_dir, installTimeLimit)
    detected_language, errors = detect_language(bot_dir)
    print("detected language")
    if detected_language:
        print("compiling")
        compiled, errors = compile_function(detected_language, bot_dir, timelimit)
        print("done compiling")
        if compiled:
            name = detected_language.name
            run_cmd = detected_language.command
            run_filename = os.path.join(bot_dir, 'run.sh')
            print("filename:")
            print(run_filename)
            content = '#%s\n%s\n' % (name, run_cmd)
            # Never write through a path the bot could have planted: remove whatever
            # is there and create a fresh file, refusing to follow a symlink.
            if os.path.lexists(run_filename):
                os.unlink(run_filename)
            fd = os.open(run_filename, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
            with os.fdopen(fd, 'w') as f:
                f.write(content)
            print("file:")
            print(content)

            # allow LANGUAGE file to override language name
            override_name = detect_language_file(bot_dir)
            if override_name:
                name = override_name
            return name, None
        else:
            # limit length of reported errors
            if len(errors) > 0 and sum(map(len, errors)) > max_error_len:
                first_errors = []
                cur_error = 0
                length = len(errors[0])
                while length < (max_error_len / 3): # take 1/3 from start
                    first_errors.append(errors[cur_error])
                    cur_error += 1
                    length += len(errors[cur_error])
                first_errors.append("...")
                length += 3
                end_errors = []
                cur_error = -1
                while length <= max_error_len:
                    end_errors.append(errors[cur_error])
                    cur_error -= 1
                    length += len(errors[cur_error])
                end_errors.reverse()
                errors = first_errors + end_errors

            return detected_language.name, errors
    else:
        return "Unknown", errors

if __name__ == "__main__":
    if len(sys.argv) > 1:
        workingPath = sys.argv[1]
        print(compile_anything(workingPath))
