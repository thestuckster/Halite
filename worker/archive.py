import zipfile
import os
import platform
import shutil

def unpack(filePath):
    """Unpacks and deletes a zip file into the files current path"""
    folderPath = os.path.dirname(filePath)
    tempPath = os.path.join(folderPath, "bot")
    os.mkdir(tempPath)

    # Extract the archive into a folder call 'bot'
    if platform.system() == 'Windows':
        os.system("7z x -o"+tempPath+" -y "+filePath+". > NUL")
    else:
        os.system("unzip -u -d"+tempPath+" "+filePath+" > /dev/null 2> /dev/null")

    # Remove __MACOSX folder if present
    macFolderPath = os.path.join(tempPath, "__MACOSX")
    if os.path.exists(macFolderPath) and os.path.isdir(macFolderPath):
        shutil.rmtree(macFolderPath)

    # Copy contents of bot folder to folderPath remove bot folder
    for filename in os.listdir(tempPath):
        shutil.move(os.path.join(tempPath, filename), os.path.join(folderPath, filename))

    shutil.rmtree(tempPath)
    os.remove(filePath)

def zipFolder(folderPath, destinationFilePath):
    """Zips a folder to a path"""
    # strict_timestamps=False: files can carry pre-1980 mtimes (zips built with
    # SOURCE_DATE_EPOCH=0 extract as 1970), which ZIP can't store; clamp them.
    destinationFilePath = os.path.abspath(destinationFilePath)
    originalDir = os.getcwd()
    with zipfile.ZipFile(destinationFilePath, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as zipFile:
        os.chdir(folderPath)
        try:
            for rootPath, dirs, files in os.walk("."):
                for file in files:
                    if os.path.basename(file) != os.path.basename(destinationFilePath):
                        zipFile.write(os.path.join(rootPath, file))
        finally:
            # Always come back: staying in folderPath after an error broke every later game.
            os.chdir(originalDir)
