from source.utils.Terminal.modelChangeDialog import showModelChangeDialogSync


def changeModel() -> tuple[str | None, str] | None:

    return showModelChangeDialogSync(reason = "manual")
