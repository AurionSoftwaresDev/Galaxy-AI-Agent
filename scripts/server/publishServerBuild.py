"""Merge a staged cx_Freeze build into the runtime directory without touching user data."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path


def migrate_runtime_data(
    source_runtime : Path,
    destination : Path,
) -> None:
    
    destination.mkdir(
        parents = True,
        exist_ok = True,
    )
    
    for name in (".env", "databases", "logs", "cache"):
        
        source = source_runtime / name
        
        target = destination / name
        
        if source.exists() and not target.exists():
            
            if source.is_dir():
                
                shutil.copytree(
                    src = source,
                    dst = target,
                )
            
            else:
                
                shutil.copy2(
                    src = source,
                    dst = target,
                )


def publish(
    staging : Path,
    destination : Path,
    source_runtime : Path,
) -> None:
    
    if not staging.is_dir():
        
        raise FileNotFoundError(

            f"Staged server package not found : { staging }",
        )

    migrate_runtime_data(
        source_runtime,
        destination,
    )
    
    for source in staging.iterdir():
        
        target = destination / source.name
        
        if source.is_dir():
            
            shutil.copytree(
                src = source,
                dst = target,
                dirs_exist_ok = True,
            )
        
        else:
            
            shutil.copy2(
                src = source,
                dst = target,
            )

    shutil.rmtree(
        staging,
    )


if __name__ == "__main__":
    
    try:
        
        publish(
            staging = Path(
                sys.argv[1],
            ).resolve(),
            
            destination = Path(
                sys.argv[2],
            ).resolve(),

            source_runtime = Path(
                sys.argv[3],
            ).resolve(),
        )
    
    except (
        OSError, 
        IndexError
    ) as error:
        
        print(
            f"Could not publish the server package : { error }",
            file = sys.stderr,
        )
        
        raise SystemExit(
            1,
        )