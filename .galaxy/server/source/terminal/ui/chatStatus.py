import os
import subprocess
import sys
import time
from pathlib import Path

from rich import box
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.spinner import Spinner
from rich.text import Text

from source.tools.features.imageGeneration import generated_image_path


class TerminalUI:

    def __init__(self) -> None:

        self.console            :   Console       = Console()

        self.currentState       :   str           =     "idle"
        self.currentMessage     :   str           =     ""

        self.currentTool        :   str | None    =     None
        self.responseStarted    :   bool          =     False
        self.modelLabel         :   str           =     ""
        self.requestStartTime   :   float | None  =     None

        self.live               :   Live | None   =     None
        self.spinner            :   Spinner | None =    None

    def setModelContext(self, provider_name : str, model_name : str) -> None:

        if provider_name and model_name and model_name != "Unknown Model":

            self.modelLabel = f"{ provider_name } • { model_name }"

        elif provider_name:

            self.modelLabel = provider_name

        else:

            self.modelLabel = ""

    # Internal Rendering
    def _buildStatus(self) -> Text:

        if self.currentState == "thinking":

            statusMsg = (
                f"Thinking ({self.modelLabel})..."
                if self.modelLabel
                else "Thinking..."
            )

            return Text(
                text  = statusMsg,
                style = "cyan"
            )

        if self.currentState == "tool":

            return Text(
                text  = f"{ self.currentTool }...",
                style = "yellow"
            )

        if self.currentState == "analyzing":

            return Text(
                text = "Reviewing results and planning the next step...",
                style = "bright_cyan",
            )

        if self.currentState == "completed":

            return Text(
                text  = "Completed",
                style = "green"
            )

        if self.currentState == "error":

            return Text(
                text  = "Something went wrong",
                style = "red"
            )

        if self.currentState == "loading":

            return Text(
                text = self.currentMessage,
                style = "yellow"
            )

        return Text(text = "")

    # UI Lifecycle
    def start(self) -> None:

        if self.live is not None:

            return

        if self.requestStartTime is None:

            self.requestStartTime = time.perf_counter()

        self.live = Live(
            renderable = Spinner(
                name = "dots",
                text = self._buildStatus()
            ),
            console = self.console,
            refresh_per_second = 12,
            transient = True
        )

        self.live.start()

    def stop(self) -> None:
        if self.live is not None:

            self.live.stop()

            self.live = None

    def _refresh(self) -> None:

        if self.live is None:

            return

        self.live.update(
            renderable = Spinner(
                name = "dots",
                text = self._buildStatus()
            ),
            refresh = True
        )

    # Agent States
    def thinking(self) -> None:

        self.currentState = "thinking"

        self.currentTool = None

        self._refresh()

    def toolStarted(self, toolName : str) -> None:

        if self.live is None:

            self.start()

        tool_labels = {
            "deep_search": "Searching the web",
            "fetching_news": "Checking current news",
            "search_local_documents": "Searching local documents",
            "search_personal_memory": "Searching saved context",
            "search_conversation_history": "Searching conversation history",
            "generate_image": "Creating an image",
        }

        self.currentState = "tool"

        self.currentTool = tool_labels.get(
            toolName,
            toolName.replace("_", " ").strip().capitalize(),
        )

        self._refresh()

    def toolCompleted(self) -> None:

        self.currentState = "analyzing"

        self.currentTool = None

        self._refresh()

    def completed(self) -> None:

        self.currentState = "completed"

        self.currentTool = None

        self._refresh()

    def error(self) -> None:

        self.currentState = "error"

        self.currentTool = None

        self._refresh()

    def loading(self, loading_message) -> None:

        self.currentState = "loading"

        self.currentMessage = loading_message

        self.currentTool = None

        self._refresh()

    # Permission
    def pauseForPermission(self) -> None:

        self.stop()

    def resumeAfterPermission(self) -> None:

        self.start()

    # Response
    def startResponse(self) -> None:

        self.stop()

        self.responseStarted = True

        header = (
            f"\n[bold bright_green]AI Agent[/bold bright_green] "
            f"[dim]({self.modelLabel})[/dim][bold bright_green]:[/bold bright_green] "
            if self.modelLabel
            else "\n[bold bright_green]AI Agent:[/bold bright_green] "
        )

        self.console.print(header, end = "")

    def printResponseChunk(self, text : str) -> None:

        if self.live is not None:

            self.stop()

        if not self.responseStarted:

            header = (
                f"\n[bold bright_green]AI Agent[/bold bright_green] "
                f"[dim]({self.modelLabel})[/dim][bold bright_green]:[/bold bright_green]\n"
                if self.modelLabel
                else "\n[bold bright_green]AI Agent:[/bold bright_green]\n"
            )

            self.console.print(header, end = "")

            self.responseStarted = True

        self.console.print(
            text,
            end = "",
            style = "white",
            markup = False,
            highlight = False
        )

    def finishResponse(self) -> None:

        self.responseStarted = False

        if self.requestStartTime is not None:

            elapsed = time.perf_counter() - self.requestStartTime
            self.console.print(f"\n\n[dim]✓ Response completed in {elapsed:.2f}s[/dim]")
            self.requestStartTime = None

        else:

            self.console.print()

    def showGeneratedImages(self, imageIds : list[str]) -> None:
        """Show image thumbnails and offer to open each full image from the CLI."""

        for image_id in imageIds:

            image_path : Path = generated_image_path(image_id)

            if not image_path.is_file():

                continue

            preview : Text = Text(
                "Inline thumbnail is unavailable (install Pillow for terminal preview).",
                style = "dim"
            )

            dimensions : str = "PNG image"

            try:

                from PIL import Image

                with Image.open(image_path) as image:

                    dimensions = f"{image.width} × {image.height}"

                    image.thumbnail((48, 24))

                    preview : Text = Text()

                    pixels = image.convert("RGB")

                    for y in range(0, pixels.height, 2):

                        for x in range(pixels.width):

                            top = pixels.getpixel((x, y))

                            bottom = pixels.getpixel((x, min(y + 1, pixels.height - 1)))

                            preview.append(
                                "▀",
                                style = (
                                    f"#{top[0]:02x}{top[1]:02x}{top[2]:02x} "
                                    f"on #{bottom[0]:02x}{bottom[1]:02x}{bottom[2]:02x}"
                                ),
                            )

                        preview.append("\n")

            except ImportError:

                pass

            except Exception:

                preview = Text(
                    "Preview could not be rendered in this terminal.",
                    style = "dim"
                )

            self.console.print(Panel(
                preview,
                title = "✨ Generated Image",
                subtitle = f"{dimensions}  •  {image_path}",
                border_style = "bright_cyan",
                box = box.ROUNDED,
            ))

            try:

                import questionary

                should_open : bool = questionary.confirm(
                    "Open the full image in your system viewer?",
                    default = False,
                ).ask()

            except Exception:

                should_open = False

            if not should_open:

                continue

            try:

                if sys.platform == "win32":

                    os.startfile(filepath = str(object = image_path))

                elif sys.platform == "darwin":

                    subprocess.Popen(["open", str(image_path)])

                else:

                    subprocess.Popen(["xdg-open", str(image_path)])

            except (
                OSError,
                subprocess.SubprocessError
            ) as error:

                self.console.print(f"[yellow]Could not open image viewer: {error}[/yellow]")

    def pause(self) -> None:

        self.stop()

    def resume(self) -> None:

        self.start()

    # Complete request
    def finish(self) -> None:

        self.stop()

        self.responseStarted = False
        self.requestStartTime = None

        self.currentState = "idle"
