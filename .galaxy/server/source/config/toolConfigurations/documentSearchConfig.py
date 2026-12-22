from pathlib import Path

DOCUMENT_SEARCH_EXTENSIONS = {
    ".txt",
    ".md",
    ".markdown",
    ".csv",
    ".json",
    ".yaml",
    ".yml",
    ".log",
}
DOCUMENT_SEARCH_MAX_FILES : int = 200
DOCUMENT_SEARCH_MAX_FILE_BYTES : int = 1_000_000
DOCUMENT_SEARCH_MAX_MATCHES : int = 20
DOCUMENT_SEARCH_MAX_DEPTH : int = 8
DOCUMENT_SEARCH_SNIPPET_CHARS : int = 240


def documentSearchRoot(
    path : str,
) -> Path:
    
    return Path(
        path,
    ).expanduser().resolve(
        strict = True,
    )
