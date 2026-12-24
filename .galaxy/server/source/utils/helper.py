import os
import random
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import fields
from pathlib import Path
from typing import Any

from source.config.configs import getAgentServerRunningPort
from source.config.LogPaths import (
    EXECUTABLE_PATH,
    SERVER_LOGS_PATH,
    SERVER_PID_STORE_FILE_NAME,
)
from source.config.RootPaths import BACKEND_PATH
from source.constants.agentHelpingMenu import HELPING_MENU
from source.security.localApiAuth import local_api_headers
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
    }

    if sys.platform == "win32" and hasattr(subprocess, "CREATE_NO_WINDOW"):

        popenKwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

    if getattr(sys, "frozen", False):
        server_executable = getExecutableExtension("Galaxy Server")
        if not server_executable.is_file():
            raise FileNotFoundError(
                f"Galaxy Server executable was not found at {server_executable}. "
                "Keep Galaxy Server beside Galaxy Runtime/CLI or rebuild with scripts/server/buildServer.bat."
            )
        serverCommand = [str(server_executable)]
    else:
        python_executable = Path(sys.executable).resolve()
        if not python_executable.is_file():
            raise FileNotFoundError(f"Python executable was not found: {python_executable}")
        serverCommand = [
            str(python_executable),
            "-m",
            "uvicorn",
            "server:agentServer",
            "--host",
            "127.0.0.1",
            "--port",
            f"{ getAgentServerRunningPort() }",
            "--log-level",
            "info",
        ]

    launch_log_path = SERVER_LOGS_PATH / "server-launch.log"
    try:
        with launch_log_path.open("a", encoding="utf-8", buffering=1) as launch_log:
            agentServerProcess = subprocess.Popen(
                args=serverCommand,
                stdout=launch_log,
                stderr=subprocess.STDOUT,
                **popenKwargs,
            )
    except OSError as error:
        raise RuntimeError(
            f"Could not launch Galaxy Server using {serverCommand[0]}: {error}"
        ) from error

    deadline = time.monotonic() + 90
    health_url = f"http://127.0.0.1:{getAgentServerRunningPort()}/health"
    while time.monotonic() < deadline:
        exit_code = agentServerProcess.poll()
        if exit_code is not None:
            raise RuntimeError(
                f"Galaxy Server exited during startup (code {exit_code}). Check {launch_log_path}."
            )
        try:
            health_request = urllib.request.Request(
                health_url,
                headers=local_api_headers(),
            )
            with urllib.request.urlopen(health_request, timeout=0.8) as response:
                if response.status == 200:
                    break
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.2)
    else:
        agentServerProcess.terminate()
        try:
            agentServerProcess.wait(timeout=3)
        except subprocess.TimeoutExpired:
            agentServerProcess.kill()
            agentServerProcess.wait(timeout=3)
        raise RuntimeError(
            f"Galaxy Server did not become healthy within 90 seconds at {health_url}. "
            f"Check {launch_log_path}."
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
