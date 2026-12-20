"""Small compatibility hooks needed by the frozen Python runtime."""

import sys


def enableSetuptoolsDistutilsShim() -> None:
    
    """Expose setuptools' Python 3.13 distutils replacement to legacy packages."""
    
    try:
        
        import setuptools._distutils as distutils_shim
        import setuptools._distutils.spawn as distutils_spawn_shim
    
    except ImportError:
        
        return

    sys.modules.setdefault(
        "distutils",
        distutils_shim,
    )
    
    sys.modules.setdefault(
        "distutils.spawn",
        distutils_spawn_shim,
    )
