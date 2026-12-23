import json
import os
import platform
import queue
import signal
import subprocess
import threading
import uuid

from source.security.permissionManager import PermissionManager
from source.terminal.ui.context import terminalUI
from source.utils.logger import logger


class CommandExecutor:

    def __init__(self):

        logger.info("AI Agent Initialize Command Executor")

        self.userOperatingSystem = platform.system()

        self.isWindows = self.userOperatingSystem == "Windows"

        self.markerPrefix = f"__GALAXY_{uuid.uuid4().hex}__"

        self.process = self._createProcess()

        self.stdoutLock = threading.Lock()
        
        self.currentDirectory = os.getcwd()
        
        self.timeoutSeconds = 45

        self.maxOutputCharacters = 64_000

    def _createProcess(self):

        if self.isWindows:

            shellCommand = [
                "cmd.exe",
                "/Q",
                "/D",
                "/K",
                "chcp 65001>nul",
            ]

        else:

            shellCommand = ["/bin/bash"]

        popen_options = {}

        if self.isWindows:

            popen_options["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
            
            popen_options["encoding"] = "utf-8"
            
            popen_options["errors"] = "replace"

        else:

            popen_options["start_new_session"] = True

        return subprocess.Popen(
            args = shellCommand,
            stdin = subprocess.PIPE,
            stdout = subprocess.PIPE,
            stderr = subprocess.STDOUT,
            text = True,
            bufsize = 1,
            **popen_options,
        )

    def _createMarker(self) -> str:

        return f"{ self.markerPrefix }_{ uuid.uuid4().hex }"

    def _cleanOutputLine(self, line : str) -> str | None:

        if line.startswith("Microsoft Windows [Version"):

            return None

        if line.startswith("(c) Microsoft Corporation"):

            return None

        if line.startswith("(.venv)") and ">" in line:

            return line.split(">", 1)[1]

        return line

    def _writeCommand(self, command : str) -> None:

        self.process.stdin.write(f"{ command }\n")

        self.process.stdin.flush()

    def _readUntilMarker(self, marker : str, outputStream) -> tuple[list[str], int | None]:

        output = []
        
        outputSize = 0

        exitCode = None

        while True:

            line = outputStream.readline()

            if not line:

                break

            line = line.rstrip("\r\n")

            if marker in line:

                parts = line.split()

                try:

                    exitCode = int(parts[-1])
                
                except (ValueError, IndexError):

                    exitCode = None

                break

            line = self._cleanOutputLine(line)

            if line is not None:
                
                if outputSize < self.maxOutputCharacters:
                    
                    clipped = line[:self.maxOutputCharacters - outputSize]
                    
                    output.append(clipped)
                    
                    outputSize += len(clipped)
                elif not output or output[-1] != "[Output truncated at 64,000 characters]":
                    
                    output.append("[Output truncated at 64,000 characters]")

        return output, exitCode

    def _getCurrentDirectory(self) -> str:

        marker = self._createMarker()

        if self.isWindows:

            command = f"cd\necho { marker }"

        else:

            command = f"pwd\necho { marker } $?"

        self.process.stdin.write(f"{command}\n")

        self.process.stdin.flush()

        currentDirectory = []

        while True:

            line = self.process.stdout.readline()

            if not line:

                break

            line = line.rstrip("\r\n")

            if marker in line:

                break

            line = self._cleanOutputLine(line)

            if line is not None:

                currentDirectory.append(line)

        resolved = "\n".join(currentDirectory).strip()
        
        if resolved:
            
            self.currentDirectory = resolved
        
        return self.currentDirectory

    def _executeCommand(self, command : str) -> dict:

        marker = self._createMarker()

        if self.isWindows:

            wrappedCommand = (f"{ command }\n"
                              f"echo { marker } %errorlevel%\n")
        else:
            
            wrappedCommand = (f"{ command }\n"
                              f"echo { marker } $?\n")

        self.process.stdin.write(wrappedCommand)
        
        self.process.stdin.flush()

        result_queue : queue.Queue[tuple[list[str], int | None]] = queue.Queue(maxsize = 1)
        
        process = self.process
        
        reader = threading.Thread(
            target = lambda: result_queue.
            put(self._readUntilMarker(marker = marker, outputStream = process.stdout)),
            daemon = True,
        )
        
        reader.start()
        
        reader.join(timeout = self.timeoutSeconds)
        
        if reader.is_alive():
            
            if self.isWindows:
                
                try:
                    
                    subprocess.run(
                        ["taskkill",
                         "/T",
                         "/F",
                         "/PID",
                         str(self.process.pid)],
                        capture_output = True,
                        timeout = 5,
                        check = False,
                    )
                
                except (OSError, subprocess.TimeoutExpired):
                    
                    self.process.kill()
            else:
                
                try:
                    
                    os.killpg(self.process.pid, signal.SIGKILL)
                
                except OSError:
                    
                    self.process.kill()
            
            self.process.wait(timeout = 5)
            
            reader.join(timeout = 1)
            
            self.process = self._createProcess()
            
            self.currentDirectory = os.getcwd()
            
            return {
                "Command" : command,
                "Current Directory" : self.currentDirectory,
                "Success" : False,
                "Exit Code" : None,
                "Command Output" : f"Command timed out after {self.timeoutSeconds} seconds.",
            }
        
        output, exitCode = result_queue.get_nowait()

        currentDirectory = self._getCurrentDirectory()

        return {
            "Command" : command,
            "Current Directory" : currentDirectory,
            "Success" : exitCode == 0,
            "Exit Code" : exitCode,
            "Command Output" : "\n".join(output).strip()
        }

    def execute(self, commands : list[str]) -> str:

        if not commands:

            return json.dumps(obj = {"Status" : "No Commands Provided", "Commands" : []}, indent = 4)

        commandsOutput = []

        with self.stdoutLock:

            for command in commands:

                if not command or not command.strip():

                    continue

                try:

                    commandOutput = self._executeCommand(command = command)

                    commandsOutput.append(commandOutput)
                
                except Exception as exception:

                    logger.exception(f"AI Agent Problem Command Execution : { exception }")

                    commandsOutput.append(
                        {
                            "Command" : command,
                            "Current Directory" : self._getCurrentDirectory(),
                            "Success" : False,
                            "Exit Code" : None,
                            "Command Output" : str(object = exception)
                        }
                    )

        return json.dumps(
            {
                "Command Executed" : len(commandsOutput),
                "Commands Outputs" : commandsOutput
            },
            indent = 4
        )

    def close(self) -> None:

        if self.process.poll() is not None:

            return

        try:

            self.process.stdin.write("exit\n")

            self.process.stdin.flush()

            self.process.wait(timeout = 5)
        
        except subprocess.TimeoutExpired:

            logger.warning(
                "AI Agent Problem Command Executor did not close gracefully. Force terminating process."
            )

            self.process.kill()
        
        except Exception as exception:

            logger.exception(f"AI Agent Problem Closing Command Executor : { exception }")

            self.process.kill()


def commandsExecutor(commands : list[str], dry_run : bool = False):

    if not isinstance(commands, list):

        return json.dumps(
            {
                "success" : False,
                "status" : "invalid_commands",
                "error" : "Commands must be provided as a list of text values.",
            },
            indent = 2,
        )

    if len(commands) > 8:

        return json.dumps(
            {
                "success" : False,
                "status" : "command_limit_exceeded",
                "error" : "A single request may contain at most 8 commands.",
            },
            indent = 2,
        )

    if any(
        not isinstance(command, str) or len(command) > 4_000
        for command in commands
    ):

        return json.dumps(
            {
                "success" : False,
                "status" : "command_too_long",
                "error" : "Each command must be text no longer than 4000 characters.",
            },
            indent = 2,
        )

    if dry_run:
        return json.dumps(
            {
                "success": True,
                "status": "preview",
                "executed": False,
                "commands": [command for command in commands if command and command.strip()],
            },
            indent=2,
        )

    permissionManager = PermissionManager(
        data = {
            "tool_name" : "commands_executor",
            "title" : "AI Agent Wants To Run Commands : ",
            "details" : commands
        },
        beforePrompt = terminalUI.pause,
        afterPrompt = terminalUI.resume
    )

    userPermission = permissionManager.askPermission()

    if isinstance(userPermission, dict):

        return json.dumps(obj = userPermission, indent = 4)

    commandExecutor = CommandExecutor()

    try:

        return commandExecutor.execute(commands = commands)

    finally:

        commandExecutor.close()
