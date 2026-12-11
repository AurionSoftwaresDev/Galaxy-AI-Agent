"""Lazy image generation backends used by the agent image tool."""

from __future__ import annotations

import base64
import json
import os
import re
import uuid
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

from source.config.configs import getGeminiAPIKey
from source.utils.logger import logger

GENERATED_IMAGES_ROOT = Path.home() / ".galaxy" / "generated_images"
GEMINI_IMAGE_MODEL = os.getenv(key = "GALAXY_GEMINI_IMAGE_MODEL", default = "gemini-3.1-flash-image")
QWEN_IMAGE_MODEL = os.getenv(key = "GALAXY_QWEN_IMAGE_MODEL",default =  "Qwen/Qwen-Image-2.1")
_IMAGE_ID_PATTERN = re.compile(pattern = r"^[0-9a-f]{32}$")
IMAGE_MARKER_PATTERN = re.compile(pattern = r"\[\[GALAXY_IMAGE:([0-9a-f]{32})\]\]")


def generated_image_path(image_id : str) -> Path:
    """Resolve a validated image ID inside the private generated-image folder."""
    
    if not _IMAGE_ID_PATTERN.fullmatch(string = image_id):
        
        raise ValueError("Invalid generated image ID")
    
    return GENERATED_IMAGES_ROOT / f"{image_id}.png"


def extract_image_ids(value : object) -> list[str]:
    """Find unique internal image markers in tool or model message content."""
    
    if isinstance(value, str):
        
        return list(dict.fromkeys(
            IMAGE_MARKER_PATTERN.findall(string = value)
            )
        )
    
    if isinstance(value, list):
        
        return list(
            dict.fromkeys(
                image_id for part in value for image_id in extract_image_ids(value = part)
            )
        )
    
    if isinstance(value, dict):
        
        return list(
            dict.fromkeys(
                image_id for part in value.values() for image_id in extract_image_ids(value = part)
                )
            )
    
    return []


def _save_png(data : bytes) -> str:
    """Normalize a bounded image to PNG and persist it under a random ID."""
    
    logger.debug(f"Saving Image Bytes : { bytes }")
    
    if not data or len(data) > 20 * 1024 * 1024:
        
        raise ValueError("Generated image is empty or exceeds the 20 MB limit")
    
    from PIL import Image

    with Image.open(BytesIO(initial_bytes = data)) as image:
        
        if image.width > 8192 or image.height > 8192:
            
            raise ValueError("Generated image dimensions exceed the 8192 pixel limit")
        
        normalized = BytesIO()

        image.convert("RGBA").save(normalized, format = "PNG", optimize = True)
    
    normalized_data = normalized.getvalue()

    if len(normalized_data) > 20 * 1024 * 1024:
        
        raise ValueError("Generated PNG exceeds the 20 MB limit")
    
    GENERATED_IMAGES_ROOT.mkdir(parents = True, exist_ok = True)

    image_id = uuid.uuid4().hex

    generated_image_path(image_id).write_bytes(data = normalized_data)

    return image_id


def _generate_with_gemini(prompt : str, aspect_ratio : str) -> str:
    """Call the Gemini image model using a lazily initialized Google client."""
    
    api_key = getGeminiAPIKey()

    if not api_key:
        
        raise RuntimeError("Set GOOGLE_API_KEY to use Gemini image generation")

    client = _get_gemini_client(api_key)

    from google.genai import types

    response = client.models.generate_content(
        model = GEMINI_IMAGE_MODEL,
        contents = prompt,
        config = types.GenerateContentConfig(
            response_modalities = ["IMAGE"],
            image_config = types.ImageConfig(aspect_ratio = aspect_ratio),
        ),
    )
    for part in response.parts or []:
        
        if part.inline_data is not None and part.inline_data.data:
            
            return _save_png(part.inline_data.data)
    
    raise RuntimeError("Gemini did not return an image. Try a different prompt.")


@lru_cache(maxsize = 1)
def _get_gemini_client(api_key : str):
    """Create and cache the SDK client only when image generation is requested."""
    
    # Import and initialize only when the first image request is made.
    from google import genai

    return genai.Client(api_key = api_key)


def _generate_with_qwen(prompt : str, aspect_ratio : str) -> str:
    """Request an image from a separately hosted OpenAI-compatible Qwen endpoint."""
    
    # Qwen Image is a separate image model/runtime; qwen3:8b remains the agent's
    # text model and is not incorrectly treated as an image generator.
    endpoint = os.getenv(
        key = "GALAXY_QWEN_IMAGE_API_URL", 
        default = "http://127.0.0.1:8091/v1/images/generations"
    )

    request_body = json.dumps(obj = {
        "model" : QWEN_IMAGE_MODEL,
        "prompt" : f"{prompt}\nAspect ratio: {aspect_ratio}",
        "size" : "1024x1024",
        "response_format" : "b64_json",
    }).encode(encoding = "utf-8")

    request = Request(
        url = endpoint,
        data = request_body,
        headers = {"Content-Type" : "application/json"},
        method = "POST",
    )
    try:
        
        with urlopen(url = request, timeout = 240) as response:
            
            payload = json.loads(s = response.read(24 * 1024 * 1024))

    except (
        URLError, 
        TimeoutError, 
        OSError
    ) as error:
        
        raise RuntimeError("Local Qwen Image service is unavailable. Start a compatible image API "
                           "(default: http://127.0.0.1:8091) or select Gemini.") from error
    
    try:
        
        encoded_image = payload["data"][0]["b64_json"]

        return _save_png(data = base64.b64decode(s = encoded_image, validate = True))

    except (
        KeyError, 
        IndexError, 
        TypeError, 
        ValueError
    ) as error:
        
        raise RuntimeError("Local Qwen Image service returned an invalid image response") from error


def generate_image(prompt : str, provider : str = "gemini", aspect_ratio : str = "1:1") -> str:
    """Validate a tool request, generate one image, and return its internal gallery marker."""
    cleaned_prompt = prompt.strip()

    if not cleaned_prompt:
        
        return json.dumps(obj = {"success" : False, "error" : "Image prompt cannot be empty."})
    
    if len(cleaned_prompt) > 4_000:
        
        return json.dumps(obj = {
            "success" : False,
            "error" : "Image prompt is limited to 4,000 characters."
        })
    
    if aspect_ratio not in {"1:1", "3:2", "2:3", "4:3", "3:4", "16:9", "9:16", "21:9"}:
        
        return json.dumps(obj = {"success" : False, "error" : "Unsupported aspect ratio."})

    selected_provider = provider.strip().lower()

    try:
        
        if selected_provider == "gemini":
            
            image_id = _generate_with_gemini(
                prompt = cleaned_prompt, 
                aspect_ratio = aspect_ratio
            )

        elif selected_provider == "qwen":
            
            image_id = _generate_with_qwen(
                prompt = cleaned_prompt, aspect_ratio = aspect_ratio
            )

        else:
            
            return json.dumps(
                obj = {"success" : False, "error" : "Choose provider 'gemini' or 'qwen'."}
            )

    except Exception as error:
        
        logger.exception("Image generation failed (%s)", selected_provider)

        return json.dumps(
            obj = {"success" : False, "provider" : selected_provider, "error" : str(error)}
        )

    return json.dumps(
        obj = {
            "success" : True,
            "provider" : selected_provider,
            "image_id" : image_id,
            "marker" : f"[[GALAXY_IMAGE:{image_id}]]",
            "message" : "Do not expose the internal marker or image ID; the app attaches the image automatically.",
        }
    )
