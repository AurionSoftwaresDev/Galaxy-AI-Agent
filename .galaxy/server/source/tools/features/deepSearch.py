import ipaddress
import socket
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlparse

import httpx

from source.utils.logger import logger


class _SearchResultsParser(HTMLParser):

    def __init__(self) -> None:

        super().__init__()
        
        self.results : list[dict[str, str]] = []
        self._anchor : dict[str, str] | None = None
        
        self._anchor_depth = 0
        self._snippet = False
        self._snippet_depth = 0

    def handle_starttag(self, tag : str, attrs : list[tuple[str, str | None]]) -> None:

        attributes : dict[str, str | None] = dict(attrs)

        classes = attributes.get("class", "").split()

        if tag == "a" and "result__a" in classes:

            self._anchor = {
                "url": attributes.get("href", ""), 
                "title": ""
            }

            self._anchor_depth = 1

        elif self._anchor is not None and tag == "a":

            self._anchor_depth += 1
            
        if "result__snippet" in classes:

            self._snippet = True
            self._snippet_depth = 1

    def handle_endtag(self, tag : str) -> None:

        if self._anchor is not None and tag == "a":

            self._anchor_depth -= 1

            if self._anchor_depth <= 0:

                if self._anchor.get("url") and self._anchor.get("title"):

                    self.results.append(self._anchor)

                self._anchor = None

        if self._snippet and tag in {"a", "div", "td"}:

            self._snippet_depth -= 1

            if self._snippet_depth <= 0:

                self._snippet = False

    def handle_data(self, data : str) -> None:
        
        clean = " ".join(data.split())

        if not clean:

            return
        
        if self._anchor is not None:

            self._anchor["title"] += clean + " "

        if self._snippet and self.results:

            self.results[-1]["snippet"] = (
                self.results[-1].get("snippet", "") + " " + clean
            ).strip()


class _PageTextParser(HTMLParser):

    def __init__(self) -> None:

        super().__init__()

        self.skip_depth = 0

        self.parts: list[str] = []

        self.SKIP_TAGS : set[str] = {
            "script", 
            "style", 
            "noscript", 
            "svg", 
            "header", 
            "footer", 
            "nav"
        }
        

    def handle_starttag(self, tag : str, attrs : list[tuple[str, str | None]]) -> None:

        if tag in self.SKIP_TAGS: self.skip_depth += 1

    def handle_endtag(self, tag : str) -> None:

        if tag in self.SKIP_TAGS and self.skip_depth: self.skip_depth -= 1

    def handle_data(self, data : str) -> None:

        clean = " ".join(data.split())

        if clean and not self.skip_depth: self.parts.append(clean)


def _safe_http_url(url : str) -> bool:

    parsed = urlparse(url)
    host = (parsed.hostname or "").rstrip(".").lower()
    if parsed.scheme not in {"http", "https"} or not host or host == "localhost" or host.endswith(".localhost"):
        return False
    try:
        addresses = {ipaddress.ip_address(host)}
    except ValueError:
        try:
            addresses = {
                ipaddress.ip_address(item[4][0])
                for item in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
            }
        except OSError:
            return False
    return bool(addresses) and all(address.is_global for address in addresses)


def _read_limited_html(
    client: httpx.Client,
    url: str,
    *,
    params: dict[str, str] | None = None,
    max_bytes: int = 1_000_000,
) -> tuple[str, str] | None:
    with client.stream("GET", url, params=params) as response:
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        if "text/html" not in content_type:
            return None
        content_length = response.headers.get("content-length")
        if content_length and int(content_length) > max_bytes:
            return content_type, ""
        body = bytearray()
        for chunk in response.iter_bytes(8192):
            if len(body) + len(chunk) > max_bytes:
                body.extend(chunk[: max_bytes - len(body)])
                break
            body.extend(chunk)
        return content_type, body.decode(response.encoding or "utf-8", errors="replace")


def deepSearch(query : str, max_results : int = 5, pages_to_fetch : int = 3) -> str:

    """Search the web, read a bounded set of result pages, and return sourced notes."""
    query = query.strip()
    if not query:

        return "Please provide a non-empty research query."

    query = query[:500]
    max_results = max(1, min(int(max_results), 10))
    pages_to_fetch = max(0, min(int(pages_to_fetch), 5))

    logger.info("Agent started deep web search")

    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; GalaxyAI/1.0; research tool)"
    }
    
    try:
        
        with httpx.Client(
            timeout=httpx.Timeout(8.0, connect=4.0),
            follow_redirects=False,
            headers=headers,
            limits=httpx.Limits(max_connections=4, max_keepalive_connections=2),
        ) as client:

            search_response = _read_limited_html(
                client,
                "https://html.duckduckgo.com/html/",
                params={"q": query},
                max_bytes=2_000_000,
            )
            if search_response is None or not search_response[1]:
                return "The search response was empty, too large, or not HTML."

            parser = _SearchResultsParser()

            parser.feed(search_response[1])

            results = parser.results[:max_results]

            if not results:
                
                return "No web results were found. Try a more specific query."

            output = [f"Deep search findings for : {query}"]

            for index, result in enumerate(iterable = results, start = 1):

                title = result.get("title", "").strip()

                url = result.get("url", "").strip()

                parsed_url = urlparse(url)

                if parsed_url.hostname and parsed_url.hostname.endswith("duckduckgo.com"):

                    destination = parse_qs(parsed_url.query).get("uddg", [])

                    if destination:

                        url = destination[0]

                if not _safe_http_url(url):

                    continue

                snippet = result.get("snippet", "").strip()

                page_text = ""

                if index <= pages_to_fetch:
                    
                    try:
                        page_response = _read_limited_html(client, url)

                        if page_response is not None and page_response[1]:

                            page_parser = _PageTextParser()

                            page_parser.feed(page_response[1])

                            page_text = " ".join(page_parser.parts)[:3500]

                    except httpx.HTTPError as error:
                        
                        logger.warning("Deep search could not read result page: %s", error)

                output.append(

                    f"\n[{index}] {title}\nURL: {url}\n"
                    f"Search snippet: {snippet or 'No snippet available.'}\n"
                    f"Page notes: {page_text or 'Page content could not be extracted; use the search snippet.'}"
                )
                
            logger.info("Deep web search completed with %s results", len(results))

            return "\n".join(output)

    except httpx.HTTPError as error:

        logger.exception("Deep web search request failed")
        
        return f"Deep search failed to reach the search service: {error}"
