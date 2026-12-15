from source.terminal.ui.modelChangeDialog import showModelChangeDialogSync


def changeModel() -> tuple[str, str] | None:

    return showModelChangeDialogSync(reason = "manual")
