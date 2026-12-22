import re
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from source.tools.features.imageGeneration import (
    GENERATED_IMAGES_ROOT,
)

generatedImagesRouter = APIRouter()
_GALLERY_IMAGE_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def _gallery_image_path(image_id: str):
    """Resolve a gallery PNG by safe file stem, including manually added files."""

    if not _GALLERY_IMAGE_ID_PATTERN.fullmatch(image_id):
        raise ValueError("Invalid gallery image ID")

    root = GENERATED_IMAGES_ROOT.resolve()
    path = (root / f"{image_id}.png").resolve()
    if path.parent != root:
        raise ValueError("Invalid gallery image path")
    return path


@generatedImagesRouter.get("/generated-images")
async def list_generated_images() -> dict:
    
    """List saved PNG metadata so Flutter can populate its Images gallery."""
    GENERATED_IMAGES_ROOT.mkdir(parents = True, exist_ok = True)

    files = [
        path
        for path in GENERATED_IMAGES_ROOT.glob(pattern = "*.png")
        if (
            _GALLERY_IMAGE_ID_PATTERN.fullmatch(path.stem)
            and path.is_file()
            and path.resolve().parent == GENERATED_IMAGES_ROOT.resolve()
        )
    ]
    files.sort(key = lambda path: path.stat().st_mtime, reverse = True)

    return {
        "images": [
            {
                "id": path.stem,
                "created_at": datetime.fromtimestamp(
                    timestamp = path.stat().st_mtime, tz = timezone.utc
                ).isoformat(),
                "size_bytes": path.stat().st_size,
            }
            for path in files
        ]
    }


@generatedImagesRouter.get("/generated-images/{image_id}")
async def get_generated_image(image_id : str) -> FileResponse:
    """Serve a saved PNG when its gallery ID resolves inside the image folder."""
    
    try:
        
        path = _gallery_image_path(image_id)

    except ValueError as error: raise HTTPException(
        status_code = 404, 
        detail = "Image not found"
    ) from error
    
    if not path.is_file(): raise HTTPException(
        status_code = 404, 
        detail = "Image not found"
    )
    
    return FileResponse(path, media_type = "image/png")
