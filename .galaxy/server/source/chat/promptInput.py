import os
import sys

from rich.console import Console
from rich.rule import Rule

from source.agent.agent import getCurrentProviderAndModel
from source.terminal.cli.commandRegistry import COMMAND_REGISTRY

console = Console()

def _writeEncodedInputText(text: str) -> None:

    """Encode each typed Unicode character as UTF-8 before terminal output."""

    encodedText = text.encode("utf-8", errors = "replace")

    if sys.stdout and hasattr(sys.stdout, "buffer"):

        sys.stdout.buffer.write(encodedText)
        sys.stdout.buffer.flush()

    else:

        sys.stdout.write(encodedText.decode("utf-8"))
        sys.stdout.flush()


def _readEncodedConsoleLine() -> str:

    """Read Windows console input one character at a time and render as UTF-8."""

    import msvcrt

    commandWords = sorted(set(COMMAND_REGISTRY.keys()) | {"quit-agent"})
    characters : list[str] = []
    pendingHighSurrogate = ""

    while True:

        character = msvcrt.getwch()

        if character in ("\x00", "\xe0"):

            msvcrt.getwch()
            continue

        if character in ("\r", "\n"):

            sys.stdout.write("\n")
            sys.stdout.flush()
            return "".join(characters)

        if character == "\x03":

            raise KeyboardInterrupt

        if character == "\x08":

            if characters:

                from rich.cells import cell_len

                removedCharacter = characters.pop()
                sys.stdout.write("\b \b" * max(1, cell_len(removedCharacter)))
                sys.stdout.flush()

            continue

        if character == "\t":

            currentText = "".join(characters)

            if currentText.startswith("/"):

                matches = [
                    command for command in commandWords
                    if command.lower().startswith(currentText.lower())
                ]

                if len(matches) == 1:

                    completion = matches[0][len(currentText):]
                    characters.extend(completion)
                    _writeEncodedInputText(completion)

                elif matches:

                    console.print("\n[dim]" + "  ".join(matches) + "[/dim]")
                    console.print("[bold cyan]╰─❯[/bold cyan] " + currentText, end = "")

            continue

        if 0xD800 <= ord(character) <= 0xDBFF:

            pendingHighSurrogate = character
            continue

        if pendingHighSurrogate and 0xDC00 <= ord(character) <= 0xDFFF:

            character = (pendingHighSurrogate + character).encode(
                "utf-16-le", errors = "surrogatepass"
            ).decode("utf-16-le")
            pendingHighSurrogate = ""

        elif pendingHighSurrogate:

            pendingHighSurrogate = ""

        characters.append(character)
        _writeEncodedInputText(character)


async def readUserPromptAsync() -> str:

    activeProvider, _, activeModel = getCurrentProviderAndModel()

    while True:

        console.print(Rule(style = "dim cyan"))
        console.print(
            f"[dim cyan]╭─[/dim cyan] [bold cyan]Galaxy[/bold cyan] "
            f"[dim]•[/dim] [magenta]{activeProvider}[/magenta][dim]:[/dim][green]{activeModel}[/green] "
            f"[dim]• /help • /change-model[/dim]"
        )

        try:

            useInteractiveSession = (
                sys.stdin is not None
                and sys.stdin.isatty()
            )

            if useInteractiveSession:

                console.print("[bold cyan]╰─❯ [/bold cyan]", end = "")

                if os.name == "nt":

                    userPrompt = _readEncodedConsoleLine()

                else:

                    userPrompt = input()

            else:

                console.print("[bold cyan]╰─❯ [/bold cyan]", end = "")
                userPrompt = input()

            if userPrompt.strip() == "":

                continue

            return userPrompt

        except KeyboardInterrupt:

            console.print("[dim]Input cleared. Type /exit or quit-agent to close.[/dim]")
            continue

        except EOFError:

            return "quit-agent"
