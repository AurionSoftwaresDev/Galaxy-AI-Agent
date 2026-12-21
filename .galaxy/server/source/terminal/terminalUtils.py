import ctypes
import os
import shlex
import struct
import subprocess
import tempfile
import time
from typing import Any

from source.config.RootPaths import ICON_PATH, WINDOW_ICON_PATH
from source.utils.logger import logger


def setWindowsTaskbarIcon(windowTitle : str) -> None:
    """
        Polls for the newly spawned Windows console matching `windowTitle`
        and sets its taskbar and titlebar icon using Win32 user32.dll APIs.
    """
    iconPath = WINDOW_ICON_PATH
    if not iconPath or not os.path.exists(iconPath): return

    # Load user32.dll to access Windows GUI and window management functions.
    user32Library           :   ctypes.WinDLL   =   ctypes.windll.user32

    # Win32 API constants for setting window icons via SendMessageW.
    windowMessageSetIcon    :   int             =   0x0080
    iconSizeSmall           :   int             =   0
    iconSizeBig             :   int             =   1
    imageTypeIcon           :   int             =   1
    loadFromFileFlag        :   int             =   0x00000010

    # Load the .ico file from disk into a native Windows icon handle (HICON).
    iconHandle : Any = user32Library.LoadImageW(
        None, str(object = iconPath), 
        imageTypeIcon, 
        0, 
        0, 
        loadFromFileFlag
    )

    if not iconHandle:

        logger.warning(f"Failed to load Windows icon from: {iconPath}")


        return

    # Poll briefly until the spawned console window registers its title.
    attemptIndex : int

    for attemptIndex in range(30):

        # Retrieve the window handle (HWND) for the classic Windows Console.
        windowHandle : Any = user32Library.FindWindowW(
            "ConsoleWindowClass", 
            str(object = windowTitle)
        )

        if windowHandle:

            # Apply both the small titlebar icon and large taskbar icon.
            user32Library.SendMessageW(
                windowHandle,
                windowMessageSetIcon, 
                iconSizeSmall, 
                iconHandle
            )

            user32Library.SendMessageW(
                windowHandle, 
                windowMessageSetIcon, 
                iconSizeBig, 
                iconHandle
            )
            
            return

        time.sleep(0.1)

def registerLinuxDesktopEntry(
    windowTitle         :   str, 
    windowManagerClass  :   str, 
    executableCommand   :   str
) -> None:
    """
        Creates or updates a .desktop entry in ~/.local/share/applications
        so X11 and Wayland desktop environments map ICON_PATH via WMClass.
    """
    if not ICON_PATH or not os.path.exists(path = ICON_PATH): return

    applicationsDirectory : str = os.path.expanduser(path = "~/.local/share/applications")

    os.makedirs(applicationsDirectory, exist_ok=True)

    desktopFilePath : str = os.path.join(
        applicationsDirectory, f"{windowManagerClass}.desktop"
    )

    absoluteIconPath : str = os.path.abspath(ICON_PATH)

    desktopEntryContent : str = (
        f"[Desktop Entry]\n"
        f"Type=Application\n"
        f"Name={windowTitle}\n"
        f"Exec={executableCommand}\n"
        f"Icon={absoluteIconPath}\n"
        f"StartupWMClass={windowManagerClass}\n"
        f"Terminal=false\n"
    )

    with open(file = desktopFilePath, mode = "w", encoding = "utf-8") as desktopFile:
        
        desktopFile.write(desktopEntryContent)


def launchMacOSCustomAppBundle(shellCommand : str, windowTitle : str) -> None:
    """
        Creates a lightweight .app bundle in temp directory with ICON_PATH (.icns)
        so macOS displays the custom icon in the Dock while launching Terminal.
    """
    sanitizedBundleName : str = (
        "".join(character for character in windowTitle if character.isalnum())
        or "AIAgentTerminal"
    )

    appBundlePath : str = os.path.join(
        tempfile.gettempdir(), f"{sanitizedBundleName}.app"
    )

    contentsDirectory       :    str    =   os.path.join(appBundlePath, "Contents")
    macOSDirectory          :    str    =   os.path.join(contentsDirectory, "MacOS")
    resourcesDirectory      :    str    =   os.path.join(contentsDirectory, "Resources")

    os.makedirs(name = macOSDirectory, exist_ok = True)
    os.makedirs(name = resourcesDirectory, exist_ok = True)

    destinationIconPath     :    str    =   os.path.join(resourcesDirectory, "AppIcon.icns")

    with open(ICON_PATH, "rb") as iconFile:
        pngBytes = iconFile.read()
    iconChunk = b"ic10" + struct.pack(">I", len(pngBytes) + 8) + pngBytes
    with open(destinationIconPath, "wb") as iconFile:
        iconFile.write(b"icns" + struct.pack(">I", len(iconChunk) + 8) + iconChunk)

    infoPlistContent : str = f"""\
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>launcher</string>
    <key>CFBundleIconFile</key>
    <string>AppIcon</string>
    <key>CFBundleIdentifier</key>
    <string>com.aiagent.{sanitizedBundleName.lower()}</string>
    <key>CFBundleName</key>
    <string>{windowTitle}</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
</dict>
</plist>
"""

    infoPlistPath : str = os.path.join(contentsDirectory, "Info.plist")

    with open(file = infoPlistPath, mode = "w", encoding = "utf-8") as plistFile:

        plistFile.write(infoPlistContent)

    appleScriptBlock : str = (
        f'tell application "Terminal"\n'
        f"    activate\n"
        f"    do script {shlex.quote(s = shellCommand)}\n"
        f"end tell"
    )

    launcherScriptContent : str = (
        f"#!/bin/bash\n" f"osascript -e {shlex.quote(s = appleScriptBlock)}\n"
    )

    launcherScriptPath : str = os.path.join(macOSDirectory, "launcher")

    with open(file = launcherScriptPath, mode = "w", encoding = "utf-8") as launcherFile:

        launcherFile.write(launcherScriptContent)

    os.chmod(launcherScriptPath, 0o755)

    subprocess.Popen(["open", appBundlePath])
