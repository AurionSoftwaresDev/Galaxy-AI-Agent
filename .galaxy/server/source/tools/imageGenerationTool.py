from langchain_core.tools import StructuredTool

from source.models.toolModels.imageGenerationModel import ImageGenerationSchema
from source.tools.features.imageGeneration import generate_image

generateImageTool = StructuredTool.from_function(
    func = generate_image,
    name = "generate_image",
    description = (
        "Create an image from a user's visual description. Call only when the user asks to create, "
        "draw, design, or edit an image. Default to Gemini. Do not expose its internal image ID or marker; "
        "the app attaches generated images automatically. "
        "The qwen provider requires a separately running local Qwen Image API; qwen3:8b itself is not an image generator."
     ),
    args_schema = ImageGenerationSchema,
)
