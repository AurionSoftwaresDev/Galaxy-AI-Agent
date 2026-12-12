import re
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from source.tools.features.imageGeneration import (
    GENERATED_IMAGES_ROOT,
    generated_image_path,
)

generatedImagesRouter = APIRouter()


@generatedImagesRouter.get("/generated-images")
async def list_generated_images() -> dict:
    
    """List saved PNG metadata so Flutter can populate its Images gallery."""
    GENERATED_IMAGES_ROOT.mkdir(parents = True, exist_ok = True)

    files = [
        path
        for path in GENERATED_IMAGES_ROOT.glob(pattern = "*.png")
        if re.fullmatch(pattern = r"[0-9a-f]{32}", string = path.stem) and path.is_file()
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
    """Serve a saved PNG only when its opaque generated-image ID is valid."""
    
    try:
        
        path = generated_image_path(image_id)

    except ValueError as error: raise HTTPException(
        status_code = 404, 
        detail = "Image not found"
    ) from error
    
    if not path.is_file(): raise HTTPException(
        status_code = 404, 
        detail = "Image not found"
    )
    
    return FileResponse(path, media_type = "image/png")
