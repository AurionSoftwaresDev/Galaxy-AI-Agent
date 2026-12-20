import os
import re

from source.config.RootPaths import BACKEND_PATH

GENERATED_IMAGES_ROOT = BACKEND_PATH / "databases" / "generated_images"
GEMINI_IMAGE_MODEL = os.getenv(
    key = "GALAXY_GEMINI_IMAGE_MODEL",
    default = "gemini-3.1-flash-image",
)

QWEN_IMAGE_MODEL = os.getenv(
    key = "GALAXY_QWEN_IMAGE_MODEL",
    default = "Qwen/Qwen-Image-2.1",
)

QWEN_IMAGE_API_DEFAULT_URL = "http://127.0.0.1:8091/v1/images/generations"

QWEN_IMAGE_API_URL = os.getenv(
    key = "GALAXY_QWEN_IMAGE_API_URL",
    default = QWEN_IMAGE_API_DEFAULT_URL,
).strip() or QWEN_IMAGE_API_DEFAULT_URL

IMAGE_ID_PATTERN = re.compile(
    pattern = r"^[0-9a-f]{32}$",
)

IMAGE_MARKER_PATTERN = re.compile(
    pattern = r"\[\[GALAXY_IMAGE:([0-9a-f]{32})\]\]",
)
