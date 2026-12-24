import archive
import backend

import random

import os
import os.path
import stat
import glob

import platform
import tempfile

from time import sleep, gmtime, strftime

from compiler import *

import smtplib
from email.mime.text import MIMEText

import configparser

import copy

import traceback

import shutil
import gzip

parser = configparser.ConfigParser()
parser.read("../halite.ini")

# Code lives in the (read-only) image; the current directory is only scratch space.
CODE_DIR = os.path.dirname(os.path.abspath(__file__))
RUN_GAME_FILE_NAME = os.path.join(CODE_DIR, "runGame.sh")
HALITE_EMAIL = parser["email"]["email"]
HALITE_EMAIL_PASSWORD = parser["email"]["password"]
SECRET_FOLDER = parser["hce"]["secretFolder"]

def makePath(path):
    """Deletes anything residing at path, creates path, and chmods the directory"""
    if os.path.exists(path):
        shutil.rmtree(path)
    os.makedirs(path)
    os.chmod(path, 0o777)

def executeCompileTask(user, backend):
    """Downloads and compiles a bot. Posts the compiled bot files to the manager."""
    print("Compiling a bot with userID %s\n" % str(user["userID"]))

    try:
        workingPath = "workingPath"
        makePath(workingPath)

        botPath = backend.storeBotLocally(int(user["userID"]), workingPath, isCompile=True)
        archive.unpack(botPath)

        while len([name for name in os.listdir(workingPath) if os.path.isfile(os.path.join(workingPath, name))]) == 0 and len(glob.glob(os.path.join(workingPath, "*"))) == 1:
            singleFolder = glob.glob(os.path.join(workingPath, "*"))[0]
            bufferFolder = os.path.join(workingPath, SECRET_FOLDER)
            os.mkdir(bufferFolder)

            for filename in os.listdir(singleFolder):
                shutil.move(os.path.join(singleFolder, filename), os.path.join(bufferFolder, filename))
            os.rmdir(singleFolder)

            for filename in os.listdir(bufferFolder):
                shutil.move(os.path.join(bufferFolder, filename), os.path.join(workingPath, filename))
            os.rmdir(bufferFolder)

        # Drop symlinks and other special files the upload may have carried.
        archive.scrub(workingPath)

        language, errors = compile_anything(workingPath)
        didCompile = True if errors == None else False
    except Exception as e:
        language = "Other"
        errors = ["Your bot caused unexpected behavior in our servers. If you cannot figure out why this happened, please email us at halite@halite.io. We can help.", "For our reference, here is the trace of the error: " + traceback.format_exc()]
        didCompile = False

    # Outside workingPath: the sandbox could write anywhere in there.
    compiledZip = os.path.abspath(workingPath) + ".zip"
    try:
        if didCompile:
            print("Bot did compile\n")
            archive.zipFolder(workingPath, compiledZip)
            backend.storeBotRemotely(int(user["userID"]), compiledZip)
    except Exception:
        # Without this, a failed upload left the bot stuck at "compiling" forever.
        didCompile = False
        errors = ["Your bot compiled, but the server failed to store it. Please submit it again.",
                  "Server trace: " + traceback.format_exc()]
    finally:
        if not didCompile:
            print("Bot did not compile\n")
            print("Bot errors %s\n" % str(errors))
        backend.compileResult(int(user["userID"]), didCompile, language, errors=(None if didCompile else "\n".join(errors)))
        if os.path.isdir(workingPath):
            shutil.rmtree(workingPath, ignore_errors=True)
        if os.path.lexists(compiledZip):
            os.unlink(compiledZip)

def downloadUsers(users):
    for user in users:
        userDir = str(user["userID"])
        if os.path.isdir(userDir):
            shutil.rmtree(userDir)
        os.mkdir(userDir)
        archive.unpack(backend.storeBotLocally(user["userID"], userDir))

def runGame(width, height, users):
    runGameCommand = " ".join([RUN_GAME_FILE_NAME, str(width), str(height), str(len(users))]+[a["userID"] for a in users]+["\""+a["username"]+" v"+a["numSubmissions"]+"\"" for a in users])

    print("Run game command %s\n" % runGameCommand)
    print("Waiting for game output...\n")
    lines =  subprocess.Popen("bash "+runGameCommand, shell=True, stdout=subprocess.PIPE).stdout.read().decode('utf-8').split('\n')
    print("\n-----Here is game output: -----")
    print("\n".join(lines))
    print("--------------------------------\n")
    return lines

def parseGameOutput(output, users):
    users = copy.deepcopy(users)

    width, height = [int(sz) for sz in output[len(output) - (len(users)+4)].split(" ")]
    replayPath = output[len(output) - (len(users)+3)].split(" ")[0][2:]

    # Get player ranks and scores by parsing shellOutput
    for lineIndex in range(len(output)-(len(users)+2), len(output)-2):
        components = output[lineIndex].split(" ")
        for cIndex in range(len(components)):
            if components[cIndex] == "nan" or components[cIndex] == "-nan":
                components[cIndex] = 0
        playerTag = int(components[0])
        users[playerTag-1]["playerTag"] = playerTag
        users[playerTag-1]["rank"] = int(components[1])

    for user in users:
        user["didTimeout"] = False
        user["errorLogName"] = None

    errorLine = output[len(output)-1]
    errorPaths = []
    if errorLine.isspace() == False:
        errorPaths = errorLine.strip().split(" ")

    timeoutLine = output[len(output)-2]
    if timeoutLine.isspace() == False:
        timeoutTags = [int(a) for a in timeoutLine.strip().split(" ")]
        for index in range(len(timeoutTags)):
            playerTag = timeoutTags[index]
            users[playerTag-1]["didTimeout"] = True
            users[playerTag-1]["errorLogName"] = os.path.basename(errorPaths[index])

    return width, height, users, replayPath, errorPaths

# Text that means a sandbox never started (Docker/host trouble), not that the bot crashed.
INFRA_FAILURE_MARKERS = [
    "pthread_create failed",
    "Error response from daemon",
    "Cannot connect to the Docker daemon",
    "OCI runtime",
    "failed to create shim",
]

def infrastructureFailure(users, errorPaths):
    """Returns a reason to discard the game if the server, not the bots, failed."""
    for path in errorPaths:
        try:
            text = open(path, errors="replace").read()
        except OSError:
            continue
        for marker in INFRA_FAILURE_MARKERS:
            if marker in text:
                return "sandbox failed to start (%s in %s)" % (marker, os.path.basename(path))
    if len(users) > 0 and all(user["didTimeout"] for user in users):
        return "every bot failed"
    return None

def executeGameTask(width, height, users, backend):
    """Downloads compiled bots, runs a game, and posts the results of the game"""
    print("Running game with width %d, height %d\n" % (width, height))
    print("Users objects %s\n" % (str(users)))

    downloadUsers(users)
    width, height, users, replayPath, errorPaths = parseGameOutput(runGame(width, height, users), users)

    # Don't score games the server broke: they'd move everyone's rating for nothing.
    reason = infrastructureFailure(users, errorPaths)
    if reason is not None:
        print("Discarding game, not reporting it: %s\n" % reason)
        for f in glob.glob("*.log") + [replayPath]:
            if os.path.exists(f):
                os.remove(f)
        sleep(10)  # don't spin through bogus games while the host is in trouble
        return

    replayArchivePath = "ar"+replayPath
    fIn = open(replayPath, 'rb')
    fOut = gzip.open(replayArchivePath, 'wb')
    shutil.copyfileobj(fIn, fOut)
    fIn.close()
    fOut.close()

    backend.gameResult(width, height, users, replayArchivePath, errorPaths)
    filelist = glob.glob("*.log")
    for f in filelist:
        os.remove(f)

    os.remove(replayPath)
    os.remove(replayArchivePath)

if __name__ == "__main__":
    print("\n\n\n\nStarting up worker...\n\n\n")
    # A compile that was in progress when this worker last stopped would otherwise
    # stay at "compiling" forever. This is the only worker, so requeue all of them.
    try:
        print("Requeued %s interrupted compile(s)\n" % backend.requeueCompiles())
    except Exception as e:
        print("Could not requeue interrupted compiles: %s\n" % str(e))
    HOME_DIR = os.getcwd()
    while True:
        # Every task assumes it starts here (runGame.sh, workingPath, ...).
        os.chdir(HOME_DIR)
        try:
            print("\n\n\nQuerying for new task at time %s (GMT)\n" % str(strftime("%Y-%m-%d %H:%M:%S", gmtime())))
            task = backend.getTask()
            # The manager returns null when it couldn't fill a game this time.
            if isinstance(task, dict) and task.get("type") in ("compile", "game"):
                print("Got new task at time %s (GMT)\n" % str(strftime("%Y-%m-%d %H:%M:%S", gmtime())))
                print("Task object %s\n" % str(task))
                if task["type"] == "compile":
                    print("Running a compilation task...\n")
                    try:
                        executeCompileTask(task["user"], backend)
                    except Exception:
                        # Last resort: never leave a claimed compile unreported.
                        print("Compile task crashed:\n" + traceback.format_exc())
                        try:
                            backend.compileResult(int(task["user"]["userID"]), False, "Other",
                                errors="The server hit an error while compiling your bot. Please submit it again.")
                        except Exception as e:
                            print("Could not report the failed compile: %s\n" % str(e))
                else:
                    print("Running a game task...\n")
                    executeGameTask(int(task["width"]), int(task["height"]), task["users"], backend)
            else:
                print("No task available at time %s (GMT). Sleeping...\n" % str(strftime("%Y-%m-%d %H:%M:%S", gmtime())))
                sleep(2)
        except Exception as e:
            print("Error on get task %s\n" % str(e))
            print("Sleeping...\n")
            sleep(2)

