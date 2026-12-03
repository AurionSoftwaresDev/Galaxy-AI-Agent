import ctypes
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any

from source.config.RootPaths import BACKEND_PATH, ICON_PATH
from source.utils.logger import logger
from source.utils.Terminal.terminalUtils import (
    setWindowsTaskbarIcon,
    registerLinuxDesktopEntry,
    launchMacOSCustomAppBundle
)


def startWindowsTerminal(
    commandArguments    :   list[Any], 
    windowTitle         :   str
) -> None:
    """
        Opens the command inside a new CMD window with a custom window title
        and taskbar icon.
    """
    stringArguments : list[str] = [
        str(object = argumentPart) for argumentPart in commandArguments
    ]

    formattedCommand : str = subprocess.list2cmdline(seq = stringArguments)

    subprocess.Popen(
        args = [
            "cmd.exe",
            "/c",
            "start",
            windowTitle,
            "cmd.exe",
            "/k",
            f"title {windowTitle} && {formattedCommand}",
        ],
        cwd = BACKEND_PATH,
    )

    if ICON_PATH:
        
        iconThread : threading.Thread = threading.Thread(
            target = setWindowsTaskbarIcon, 
            args = (
                windowTitle,
            ), 
            daemon = True
        )

        iconThread.start()



def startLinuxTerminal(
    commandArguments    :   list[Any], 
    windowTitle         :   str
) -> None:

    stringArguments : list[str] = [
        str(object = argumentPart) for argumentPart in commandArguments
    ]

    quotedCommandString : str = " ".join(
        shlex.quote(argumentPart) for argumentPart in stringArguments
    )

    quotedBackendPath : str = shlex.quote(s = str(object = BACKEND_PATH))

    shellCommand : str = (
        f"cd {quotedBackendPath} && "
        f"printf '\\033]0;{windowTitle}\\007' && "
        f"{quotedCommandString}; "
        f"echo; "
        f"echo 'Process finished. Press Enter to close...'; "
        f"read"
    )

    windowManagerClass  :   str = "AIAgentTerminal"
    terminalCommand     :   list[str]

    # GNOME Terminal.
    if shutil.which("gnome-terminal"):

        if ICON_PATH:

            registerLinuxDesktopEntry(

                windowTitle,
                windowManagerClass,
                executableCommand = f"gnome-terminal --class={windowManagerClass}",
            )

            terminalCommand = [
                "gnome-terminal",
                f"--class={windowManagerClass}",
                "--title",
                windowTitle,
                "--",
                "bash",
                "-c",
                shellCommand,
            ]

        else:

            terminalCommand = [
                "gnome-terminal",
                "--title",
                windowTitle,
                "--",
                "bash",
                "-c",
                shellCommand,
            ]

        subprocess.Popen(args = terminalCommand)

        return

    # KDE Konsole.
    if shutil.which(cmd = "konsole"):

        if ICON_PATH:
            registerLinuxDesktopEntry(
                windowTitle, 
                windowManagerClass,
                executableCommand = "konsole"
            )

        terminalCommand = [
            "konsole",
            "--title",
            windowTitle,
            "-e",
            "bash",
            "-c",
            shellCommand,
        ]

        subprocess.Popen(args = terminalCommand)

        return

    # XFCE Terminal.
    if shutil.which(cmd = "xfce4-terminal"):

        if ICON_PATH:

            registerLinuxDesktopEntry(
                windowTitle, 
                windowManagerClass,
                executableCommand = "xfce4-terminal"
            )

        terminalCommand = [
            "xfce4-terminal",
            "--title",
            windowTitle,
            "--",
            "bash",
            "-c",
            shellCommand,
        ]

        subprocess.Popen(args = terminalCommand)

        return

    # Kitty.
    if shutil.which(cmd = "kitty"):

        if ICON_PATH:

            registerLinuxDesktopEntry(
                windowTitle, 
                windowManagerClass,
                executableCommand = f"kitty --class {windowManagerClass}"
            )

            terminalCommand = [
                "kitty",
                "--class",
                windowManagerClass,
                "--title",
                windowTitle,
                "bash",
                "-c",
                shellCommand,
            ]

        else:

            terminalCommand = [
                "kitty",
                "--title",
                windowTitle,
                "bash",
                "-c",
                shellCommand,
            ]

        subprocess.Popen(args = terminalCommand)

        return

    # Alacritty.
    if shutil.which(cmd = "alacritty"):

        if ICON_PATH:
            
            registerLinuxDesktopEntry(
                windowTitle,
                windowManagerClass,
                executableCommand = f"alacritty --class {windowManagerClass}",
            )

            terminalCommand = [
                "alacritty",
                "--class",
                windowManagerClass,
                "--title",
                windowTitle,
                "-e",
                "bash",
                "-c",
                shellCommand,
            ]

        else:

            terminalCommand = [
                "alacritty",
                "--title",
                windowTitle,
                "-e",
                "bash",
                "-c",
                shellCommand,
            ]

        subprocess.Popen(args = terminalCommand)

        return

    # xterm.
    if shutil.which(cmd = "xterm"):

        if ICON_PATH:

            registerLinuxDesktopEntry(
                windowTitle, 
                windowManagerClass,
                executableCommand = f"xterm -class {windowManagerClass}"
            )
            
            terminalCommand = [
                "xterm",
                "-class",
                windowManagerClass,
                "-T",
                windowTitle,
                "-e",
                "bash",
                "-c",
                shellCommand,
            ]

        else:
            
            terminalCommand = [
                "xterm",
                "-T",
                windowTitle,
                "-e",
                "bash",
                "-c",
                shellCommand,
            ]

        subprocess.Popen(args = terminalCommand)

        return

    logger.exception("No Supported Linux Terminal Emulator Was Found")

    raise RuntimeError("No Supported Linux Terminal Emulator Was Found.")




def startMacOSTerminal(
    commandArguments : list[Any], 
    windowTitle      : str
) -> None:
    
    stringArguments : list[str] = [
        str(object = argumentPart) for argumentPart in commandArguments
    ]

    quotedCommandString : str = " ".join(
        shlex.quote(s = argumentPart) for argumentPart in stringArguments
    )

    quotedBackendPath : str = shlex.quote(str(BACKEND_PATH))

    shellCommand : str = (
        f"cd {quotedBackendPath} && "
        f"printf '\\033]0;{windowTitle}\\007' && "
        f"{quotedCommandString}"
    )

    if ICON_PATH and os.path.exists(ICON_PATH):

        launchMacOSCustomAppBundle(
            shellCommand = shellCommand, 
            windowTitle = windowTitle
        )

        return

    appleScriptCommand : str = (
        f'tell application "Terminal" to do script ' f"{shlex.quote(s = shellCommand)}"
    )

    subprocess.Popen(args = ["osascript", "-e", appleScriptCommand])


def startNewTerminal(
    commandArguments    : list[Any], 
    windowTitle         : str
) -> None:
    
    if sys.platform.startswith("win"):

        startWindowsTerminal(commandArguments, windowTitle)

        return

    if sys.platform.startswith("linux"):

        startLinuxTerminal(commandArguments, windowTitle)

        return

    if sys.platform == "darwin":

        startMacOSTerminal(commandArguments, windowTitle)

        return

    logger.exception("Unsupported Operating System to Run AI Agent")
    
    raise OSError(f"Unsupported Operating System : {sys.platform}")
