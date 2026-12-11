from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from source.tools.features.imageGeneration import generated_image_path

generatedImagesRouter = APIRouter()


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
