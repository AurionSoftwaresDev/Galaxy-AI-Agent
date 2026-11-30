import os
import platform
import random
import subprocess
import sys
import time
from dataclasses import fields
from pathlib import Path
from typing import Any

from PyQt6.QtCore import QLoggingCategory
from PyQt6.QtWidgets import QApplication

from source.config.configs import getAgentServerRunningPort
from source.config.EnviromentKeys import ENVRIOMENTAL_KEYS
from source.config.LogPaths import (
    EXECUTABLE_PATH,
    SERVER_LOGS_PATH,
    SERVER_PID_STORE_FILE_NAME,
)
from source.config.RootPaths import BACKEND_PATH
from source.constants.agentHelpingMenu import HELPING_MENU
from source.gui.widgets.DialogBox import NeonPremiumDialog
from source.utils.logger import logger


def sleep(startRange : int, endRange : int) -> int:
    
    try:
        
        sleepDelay : int = random.randint(startRange, endRange)
            
        time.sleep(sleepDelay)
        
        return (-1 if sleepDelay == -1 else sleepDelay) 
    
    except KeyboardInterrupt:
        
        print("[!] Error: Program Closed You Are Press CTRL + C")
        
        return int(os._exit(0))

def clearTerminalScreen(operatingSystem : str):
    
    if operatingSystem == "Windows":
        
        os.system("cls")

    elif operatingSystem == "Linux" or operatingSystem == "Darwin":
        
        os.system("clear")

    else:

        os._exit(1)

def validateUserEnviromentVariables():

    logger.info("AI Agent Checking Enviroment Variables Key...")

    foundedEmptyKeys : dict[str, bool] = {}
    avaliableAPIKeys : dict[str, bool] = {}

    for key, keyValue in ENVRIOMENTAL_KEYS.items():

        if not keyValue:

            foundedEmptyKeys[key] = True

        else:

            avaliableAPIKeys[key] = True

    if foundedEmptyKeys.get("geminiAPIKey") and foundedEmptyKeys.get("mistralAPIKey"):

        logger.exception("AI Agent Provider Keys Not Found 1 Key Is IMPORTANT Your Choose In This Keys \"GOOGLE_API_KEY\" OR \"MISTRAL_API_KEY\" ")

        print("[Exception] Providers Keys Not Found Check Logs.")

        try:

            QLoggingCategory.setFilterRules("*debug=false\n*.info=false\n*.warning=false")

            QApplication(sys.argv)

            dialog = NeonPremiumDialog(
                title_text = "CRTICAL AI Agent Error",
                error_text = "Your Environment Variables Are Missing Both \"GOOGLE_API_KEY\" And \"MISTRAL_API_KEY\". At Least One Of These API Keys Must Be Configured To Continue"
            )

            dialog.show()

            dialog.exec()

        except Exception as guiError:

            logger.warning(f"Could not display GUI error dialog: {guiError}")

        os._exit(404)

    logger.info(f"Empty OR Not Added API Keys : { foundedEmptyKeys } ")
    logger.info(f"Avaliable API Keys : { avaliableAPIKeys } ")


def getArguments():

    arguments = {
        "server": False,
        "agent": False
    }

    if "-h" in sys.argv[1:] or "--help" in sys.argv[1:]:

        print(HELPING_MENU)

        sys.exit(0)

    for argument in sys.argv[1:]:

        if "=" not in argument:

            continue

        key, value = argument.split("=", 1)

        if key in arguments:

            arguments[key] = value.lower() == "true"

    if len(sys.argv) == 1:

        arguments["server"] = True
        arguments["agent"] = True

    return arguments

def findServerPID() -> int:

    serverPID : int

    serverPIDStoreFilePath = f"{ SERVER_LOGS_PATH }/{ SERVER_PID_STORE_FILE_NAME }"

    try:
        with open(file = serverPIDStoreFilePath, mode = "r") as serverPIDFile:

            try:

                serverPID = int(serverPIDFile.readline())

                return serverPID

            except TypeError:

                logger.info("Wrong Type Casting. I Think Someone Change server.pid File!")  

                return -1

    except FileNotFoundError:

        logger.exception(f"{ SERVER_PID_STORE_FILE_NAME } File Does't Exsits!")

        return -1

    except Exception as unexpectedException:

        logger.exception(f"Unexpected Exception To Find Server PID : { unexpectedException }")

        return -1

    return serverPID

def getExecutableExtension(executable : str) -> Path:

    if sys.platform == "win32":

        return EXECUTABLE_PATH / f"{ executable }.exe"

    return EXECUTABLE_PATH / f"{ executable }"

def startServer():

    logger.info("Starting Agent Server And Routers...")
        
    logger.info("Creating Server Logs File And Folder Or Configure...")

    SERVER_LOGS_PATH.mkdir(parents = True, exist_ok = True)

    popenKwargs : dict[str, Any] = {
        "cwd": BACKEND_PATH,
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }

    if sys.platform == "win32" and hasattr(subprocess, "CREATE_NO_WINDOW"):

        popenKwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

    agentServerProcess = subprocess.Popen(
        args = [
            sys.executable,
            "-m",
            "uvicorn",
            "server:agentServer",
            "--host",
            "127.0.0.1",
            "--port",
            f"{ getAgentServerRunningPort() }",
            "--log-level",
            "info"
        ],
        **popenKwargs
    )

    serverPID = agentServerProcess.pid

    logger.debug(f"AI Agent Server Run At PID : { serverPID }")

    SERVER_LOGS_PATH.mkdir(exist_ok = True, parents = True)

    with open(file = f"{ SERVER_LOGS_PATH }/{ SERVER_PID_STORE_FILE_NAME }", mode = "w") as serverPIDFile:

        serverPIDFile.write(str(serverPID))

    logger.info("Uvicorn Galaxy AI Agent Server Started In The Background")

'''
    This Function Always Extract @dataclass class object keys
    and object wrap in *args
'''
def extract_keys(*args) -> dict[str, Any]:

    user_metadata = {} # Extract All Keys Here And Store And Return
    
    for obj in args:

        for field in fields(obj):

            key = field.name

            value = getattr(obj, key)

            user_metadata[key] = value

    return user_metadata
