from pydantic import BaseModel, Field


class OpenBrowserModel(BaseModel):

    url: str | None = Field(default=None, max_length=2048, description="HTTP(S) website URL or search text")

    new_tab: bool = Field(default=False, description="Open in a new tab instead of the current tab")


class BrowserTabIndexModel(BaseModel):

    index: int = Field(ge=0, le=99, description="Zero-based tab index from list_galaxy_browser_tabs")
