from source.config.globeConfigurations import CSS_PATH, JS_PATH, MAPLIBRE_VERSION
from source.config.Urls import CSS_URL, JS_URL
from source.terminal.ui.downloadCLI import DownloadCLI, DownloadItem
from source.utils.globeUtils import is_valid_static_asset, verify_and_download
from source.utils.logger import logger


def _download_items(force_download : bool) -> list[DownloadItem]:

    return [
        DownloadItem(
            name = "MapLibre GL JavaScript",
            operation = lambda report: verify_and_download(
                file_path = JS_PATH,
                url = JS_URL,
                name = "maplibre-gl.js",
                force_download = force_download,
                progress_callback = report, ),
        ),
        DownloadItem(
            name = "MapLibre GL stylesheet",
            operation = lambda report: verify_and_download(
                file_path = CSS_PATH,
                url = CSS_URL,
                name = "maplibre-gl.css",
                force_download = force_download,
                progress_callback = report, ),
        ),
    ]


def _run_download(items : list[DownloadItem], description : str) -> bool:

    downloader = DownloadCLI(
        title = f"MapLibre GL • v{MAPLIBRE_VERSION}",
        description = description,
        items = items,
    )
    
    return downloader.run()


def ensureMapLibreAssets() -> bool:
    
    """Check local MapLibre assets and download any that are missing or invalid."""

    if is_valid_static_asset(JS_PATH) and is_valid_static_asset(CSS_PATH):

        logger.info("MapLibre assets are present and valid.")

        return True

    try:

        return _run_download(
            items = _download_items(force_download = False),
            description = "Checking and downloading the local map assets used by Galaxy's globe.",
        )
    
    except Exception as error:

        logger.exception(f"Could not prepare MapLibre assets: {error}")

        return False


def downloadMapLibre() -> bool:
    
    """Refresh the bundled MapLibre assets with a rich progress interface."""

    return _run_download(
        items = _download_items(force_download = True),
        description = "Refreshing the local map assets used by Galaxy's globe.",
    )
