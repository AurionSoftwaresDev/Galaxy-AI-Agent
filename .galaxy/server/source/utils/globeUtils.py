import os
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import QUrl

from source.config.globeConfigurations import (
    CSS_PATH,
    JS_PATH,
    STATIC_DIR,
)
from source.config.Urls import (
    CARTO_STYLES,
    DEM_TILE_URL,
    LIBERTY_STYLE,
    OPENFREEMAP_VECTOR_URL,
    SATELLITE_TILE_URL,
)
from source.constants.gui.globe.globeHTMLTemplate import HTML_GLOBE_TEMPLATE
from source.utils.logger import logger


def is_html_content(content : bytes) -> bool:

    sample = content.lstrip()[:1024].lower()

    return not sample or sample.startswith(b"<") or b"<!doctype html" in sample

def is_valid_static_asset(file_path: Path) -> bool:

    try:

        if not file_path.is_file() or file_path.stat().st_size < 10_000:

            return False

        with file_path.open(mode="rb") as asset_file:

            sample = asset_file.read(1024)

        return not is_html_content(sample)

    except OSError:

        return False

def verify_and_download(
    file_path: Path,
    url: str,
    name: str,
    force_download: bool = False,
    progress_callback: Callable[[int, int | None], None] | None = None,
) -> bool:

    STATIC_DIR.mkdir(parents = True, exist_ok = True)

    if file_path.is_file() and not force_download:

        try:

            if is_valid_static_asset(file_path = file_path):

                logger.info(f"[OK] { name } exists: { file_path }")

                return True

            logger.info(f"[WARNING] { name } is invalid or incomplete; replacing it.")

        except OSError as error:

            print(f"[ERROR] Cannot inspect { name } : { error }")

            return False

    temporary_path = file_path.with_suffix(suffix = file_path.suffix + ".download")

    try:

        request = urllib.request.Request(
            url = url, 
            headers = {
                "User-Agent": "StarkGlobe/1.0"
            }
        )
        
        logger.debug(f"[INFO] Downloading { name } from { url }")

        downloaded_bytes = 0
        sample = bytearray()

        with urllib.request.urlopen(url=request, timeout=35) as response:
            content_type = response.headers.get("Content-Type", "").lower()
            content_length = response.headers.get("Content-Length")
            total_bytes = int(content_length) if content_length and content_length.isdigit() else None

            with temporary_path.open(mode="wb") as temporary_file:
                while chunk := response.read(64 * 1024):
                    if len(sample) < 1024:
                        sample.extend(chunk[: 1024 - len(sample)])

                    temporary_file.write(chunk)
                    downloaded_bytes += len(chunk)

                    if progress_callback is not None:
                        progress_callback(downloaded_bytes, total_bytes)

        if "text/html" in content_type or is_html_content(bytes(sample)):
            logger.error(f"[ERROR] The server returned HTML instead of {name}.")
            return False

        if downloaded_bytes < 10_000:
            logger.exception(
                f"[ERROR] Downloaded {name} is unexpectedly small "
                f"({downloaded_bytes} bytes)."
            )

            return False

        os.replace(src = temporary_path, dst = file_path)

        logger.info(f"[OK] Downloaded {name} ({downloaded_bytes:,} bytes).")

        return True

    except (OSError, urllib.error.URLError, TimeoutError) as error:

        logger.exception(f"[ERROR] Download failed for { name } : { error}")

        return False
    
    finally:

        try:

            temporary_path.unlink(missing_ok = True)

        except OSError:

            pass

def create_map_html() -> str:

    js_url : str = QUrl.fromLocalFile(str(object = JS_PATH)).toString()

    css_url : str = QUrl.fromLocalFile(str(object = CSS_PATH)).toString()

    template = HTML_GLOBE_TEMPLATE
   
    replacements : dict = {
        "__CSS_URL__": css_url,
        "__JS_URL__": js_url,
        "__STYLES__": __import__("json").dumps(CARTO_STYLES),
        "__LIBERTY_STYLE__": __import__("json").dumps(LIBERTY_STYLE),
        "__SATELLITE_URL__": __import__("json").dumps(SATELLITE_TILE_URL),
        "__DEM_URL__": __import__("json").dumps(DEM_TILE_URL),
        "__VECTOR_URL__": __import__("json").dumps(OPENFREEMAP_VECTOR_URL),
    }
    
    for placeholder, value in replacements.items():

        template = template.replace(placeholder, value)
        
    return template
