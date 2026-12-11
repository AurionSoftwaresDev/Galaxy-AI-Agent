from typing import Literal

from pydantic import BaseModel, Field


class ImageGenerationSchema(BaseModel):
    """Arguments the agent may select for one image-generation request."""
    
    prompt : str = Field(
        min_length = 1,
        max_length = 4_000,
        description = "Detailed visual description of the image to generate"
    )

    provider : Literal["gemini", "qwen"] = Field(
        default = "gemini",
        description = "Use Gemini cloud generation or the configured local Qwen Image service"
    )

    aspect_ratio : Literal[
        "1:1", 
        "3:2", 
        "2:3", 
        "4:3", 
        "3:4", 
        "16:9", 
        "9:16",
        "21:9"] = Field(
            default = "1:1", 
            description = "Requested image shape"
        )
