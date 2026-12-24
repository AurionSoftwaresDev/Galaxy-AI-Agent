import os
from pathlib import Path

from source.config.RootPaths import BACKEND_PATH
from source.security.localApiAuth import LOCAL_API_TOKEN_PATH

_SENSITIVE_DIRECTORY_NAMES = {
    ".ssh",
    ".aws",
    ".azure",
    ".gnupg",
    ".kube",
    ".docker",
    "credentials",
    "login data",
    "cookies",
}
_SENSITIVE_FILE_NAMES = {
    "id_rsa",
    "id_ed25519",
    "id_ecdsa",
    "credentials.json",
    "token.json",
    "secrets.json",
    "credentials.db",
    "credential-store.key",
}


def _is_sensitive_path(path: Path) -> bool:
    parts = [part.casefold() for part in path.parts]
    if any(part in _SENSITIVE_DIRECTORY_NAMES for part in parts):
        return True
    for part in parts:
        if part == ".env" or part.startswith(".env."):
            return True
    return path.name.casefold() in _SENSITIVE_FILE_NAMES


def allowed_filesystem_roots() -> tuple[
    Path,
    ...
]:
    
    roots = [
        Path.home(),
        Path.cwd(),
        BACKEND_PATH.parents[1],
    ]
    
    configured = os.getenv(
        "GALAXY_ALLOWED_FILESYSTEM_ROOTS",
        "",
    )
    
    roots.extend(Path(
        item,
    ).expanduser() for item in configured.split(
        os.pathsep,
    ) if item.strip())
    
    unique : dict[
        str,
        Path
    ] = {}
    
    for root in roots:
        
        try:
            
            resolved = root.resolve()
            
            unique[str(
                resolved,
            ).casefold()] = resolved
        
        except OSError:
            
            continue
    
    return tuple(
        unique.values(),
    )


def ensure_allowed_path(
    path : str | Path,
) -> Path:
    
    candidate = Path(
        path,
    ).expanduser().resolve()

    if _is_sensitive_path(candidate):

        raise PermissionError(
            "This path contains credentials or private account data and is protected from filesystem tools.",
        )

    try:

        candidate.relative_to(
            LOCAL_API_TOKEN_PATH.resolve(),
        )

        raise PermissionError(
            "Galaxy's local API authentication token is protected from filesystem tools.",
        )

    except ValueError:

        pass

    roots = allowed_filesystem_roots()
    
    for root in roots:
        
        try:
            
            candidate.relative_to(
                root,
            )
            
            return candidate
        
        except ValueError:
            
            continue
    
    raise PermissionError(
        "Path is outside Galaxy's allowed folders. Allowed roots: " +
                          ", ".join(str(
            root,
        ) for root in roots),
    )
