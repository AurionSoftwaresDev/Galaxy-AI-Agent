import os
from pathlib import Path

from source.config.RootPaths import BACKEND_PATH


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
