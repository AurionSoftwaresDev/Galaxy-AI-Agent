import time

from rich.console import Console
from rich.live import Live
from rich.spinner import Spinner
from rich.text import Text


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

            self.modelLabel = f"{provider_name} • {model_name}"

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
                text  = f"Running tool: { self.currentTool }...",
                style = "yellow"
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

        self.responseStarted = False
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

        self.currentState = "tool"

        self.currentTool = toolName

        self._refresh()

    def toolCompleted(self) -> None:

        self.currentState = "thinking"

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

        if not self.responseStarted:

            self.stop()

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