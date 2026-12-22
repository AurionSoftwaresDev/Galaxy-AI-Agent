"""Bounded, local-only search over explicitly selected text document folders."""

import os
from pathlib import Path

from source.config.toolConfigurations.documentSearchConfig import (
    DOCUMENT_SEARCH_EXTENSIONS,
    DOCUMENT_SEARCH_MAX_DEPTH,
    DOCUMENT_SEARCH_MAX_FILE_BYTES,
    DOCUMENT_SEARCH_MAX_FILES,
    DOCUMENT_SEARCH_MAX_MATCHES,
    DOCUMENT_SEARCH_SNIPPET_CHARS,
    documentSearchRoot,
)


def _iter_files(
    root : Path,
):
    
    seen = 0
    
    for current, directories, filenames in os.walk(
        root,
        followlinks = False,
    ):
        
        current_path = Path(
            current,
        )
        
        depth = len(
            current_path.relative_to(
                root,
            ).parts,
        )
        
        directories[:] = [
            name for name in directories
            if not name.startswith(
            ".",
        ) and not (current_path / name).is_symlink()
        ]
        
        if depth >= DOCUMENT_SEARCH_MAX_DEPTH:
            
            directories.clear()
        
        for filename in filenames:
            
            path = current_path / filename
            
            if filename.startswith(
                ".",
            ) or path.is_symlink() or path.suffix.lower(
            ) not in DOCUMENT_SEARCH_EXTENSIONS:
                
                continue
            
            seen += 1
            
            if seen > DOCUMENT_SEARCH_MAX_FILES:
                
                return
            
            yield path


def searchLocalDocuments(
    directory : str,
    query : str,
    file_types : list[str] | None = None,
    max_results : int = 10,
) -> dict:
    
    """Search supported local text files under one user-selected directory."""
    
    try:
        
        root = documentSearchRoot(
            directory,
        )
    
    except (OSError, RuntimeError) as error:
        
        return {
            "status" : "failed",
            "reason" : f"Could not open the selected directory: {error}",
        }
    
    if not root.is_dir():
        
        return {
            "status" : "failed",
            "reason" : "The selected path is not a directory.",
        }

    requested_types = {extension.strip().lower().lstrip(
        ".",
    ) for extension in (
        file_types or
        []
    )}
    
    valid_types = {extension.lstrip(
        ".",
    ) for extension in DOCUMENT_SEARCH_EXTENSIONS}
    
    invalid_types = sorted(
        requested_types - valid_types,
    )
    
    if invalid_types:
        
        return {
            "status" : "failed",
            "reason" : f"Unsupported file types: {', '.join(invalid_types)}.",
        }

    needle = query.casefold()
    
    results = []
    
    scanned = 0
    
    matched = 0
    
    for path in _iter_files(
        root,
    ):
        
        if requested_types and path.suffix.lower().lstrip(
            ".",
        ) not in requested_types:
            
            continue
        
        try:
            
            if path.stat().st_size > DOCUMENT_SEARCH_MAX_FILE_BYTES:
                
                continue
            
            content = path.read_text(
                encoding = "utf-8-sig",
                errors = "replace",
            )
        
        except (OSError, UnicodeError):
            
            continue
        
        scanned += 1
        
        for line_number, line in enumerate(
            content.splitlines(),
            start = 1,
        ):
            
            index = line.casefold().find(
                needle,
            )
            
            if index < 0:
                
                continue
            
            matched += 1
            
            if len(
                results,
            ) < min(
                max_results,
                DOCUMENT_SEARCH_MAX_MATCHES,
            ):
                
                start = max(
                    0,
                    index - 80,
                )
                
                snippet = line[start:start + DOCUMENT_SEARCH_SNIPPET_CHARS].strip()
                
                results.append(
                    {
                        "file" : str(
                            path.relative_to(
                                root,
                            ),
                        ),
                        "line" : line_number,
                        "snippet" : snippet,
                    },
                )
    
    return {
        "status" : "ok",
        "directory" : str(
            root,
        ),
        "query" : query,
        "files_scanned" : scanned,
        "match_count" : matched,
        "results" : results,
        "truncated" : matched > len(
            results,
        ),
        "note" : "Search covers supported text formats only; binary PDF and Office files are not parsed.",
    }
