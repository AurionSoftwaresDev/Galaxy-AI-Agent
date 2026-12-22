"""Interactive local OAuth setup for the Calendar and Google Tasks connectors."""

import argparse
import json
import os
import secrets
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen

from source.config.RootPaths import BACKEND_PATH
from source.config.serviceUrls import (
    GOOGLE_OAUTH_AUTHORIZATION_URL,
    GOOGLE_OAUTH_TOKEN_URL,
)

GOOGLE_WORKSPACE_SCOPES = (
    "https://www.googleapis.com/auth/calendar.events.readonly",
    "https://www.googleapis.com/auth/tasks",
)
BACKEND_ENV_PATH = BACKEND_PATH / ".env"


class _OAuthCallbackHandler(BaseHTTPRequestHandler):

    expected_state = ""
    
    result_state : dict[str, str]

    def do_GET(self) -> None:
        
        query = parse_qs(urlsplit(self.path).query)
        
        returned_state = query.get("state", [""])[0]
        
        code = query.get("code", [""])[0]
        
        error = query.get("error", [""])[0]

        if not secrets.compare_digest(returned_state, self.expected_state):
            
            self.result_state["error"] = "OAuth state verification failed."
            
            status, body = 400, b"Authorization check failed. You may close this window."
        
        elif error:
            
            self.result_state["error"] = "Google authorization was denied."
            
            status, body = 400, b"Authorization was denied. You may close this window."
        
        elif not code:
            
            self.result_state["error"] = "Google did not return an authorization code."
            
            status, body = 400, b"No authorization code was returned. You may close this window."
        
        else:
            
            self.result_state["code"] = code
            
            status, body = 200, b"Google Workspace authorization completed. You may close this window."

        self.send_response(status)
        
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        
        self.send_header("Content-Length", str(len(body)))
        
        self.send_header("Cache-Control", "no-store")
        
        self.end_headers()
        
        self.wfile.write(body)

    def log_message(self, format : str, *args) -> None:
        
        return


def _store_credentials(client_id : str, client_secret : str, refresh_token : str) -> None:
    
    BACKEND_ENV_PATH.parent.mkdir(parents = True, exist_ok = True)
    
    try:
        
        original = BACKEND_ENV_PATH.read_text(encoding = "utf-8")
    
    except FileNotFoundError:
        
        original = ""

    updates = {
        "GOOGLE_CALENDAR_CLIENT_ID" : client_id,
        "GOOGLE_CALENDAR_CLIENT_SECRET" : client_secret,
        "GOOGLE_CALENDAR_REFRESH_TOKEN" : refresh_token,
    }
    
    remaining = set(updates)
    
    output_lines = []
    
    for line in original.splitlines():
        
        key = line.split("=",
                         1)[0].strip() if "=" in line and not line.lstrip().startswith("#") else ""
        
        if key in updates:
            
            output_lines.append(f"{key}={json.dumps(updates[key])}")
            
            remaining.discard(key)
        
        else:
            
            output_lines.append(line)
    
    output_lines.extend(f"{key}={json.dumps(updates[key])}" for key in sorted(remaining))

    temp_path = BACKEND_ENV_PATH.with_suffix(".env.tmp")
    
    temp_path.write_text("\n".join(output_lines) + "\n", encoding = "utf-8")
    
    os.replace(temp_path, BACKEND_ENV_PATH)


def setup_google_calendar_oauth(credentials_path : Path) -> None:
    
    credentials = json.loads(credentials_path.read_text(encoding = "utf-8"))
    
    client_config = credentials.get("installed")
    
    if not isinstance(client_config, dict):
        
        raise ValueError("Download an OAuth client with application type 'Desktop app'.")

    client_id = client_config.get("client_id")
    
    client_secret = client_config.get("client_secret", "")
    
    if not isinstance(client_id, str) or not client_id:
        
        raise ValueError("OAuth credentials JSON is missing client_id.")

    state = secrets.token_urlsafe(32)
    
    result_state = {"code" : "", "error" : ""}
    
    callback_handler = type(
        "CalendarOAuthCallbackHandler",
        (_OAuthCallbackHandler,
         ),
        {
            "expected_state" : state,
            "result_state" : result_state
        },
    )
    
    server = HTTPServer(("127.0.0.1", 0), callback_handler)
    
    server.timeout = 300
    
    port = server.server_address[1]
    
    redirect_uri = f"http://127.0.0.1:{port}/oauth/callback"
    
    authorization_url = GOOGLE_OAUTH_AUTHORIZATION_URL + "?" + urlencode(
        {
            "client_id" : client_id,
            "redirect_uri" : redirect_uri,
            "response_type" : "code",
            "scope" : " ".join(GOOGLE_WORKSPACE_SCOPES),
            "access_type" : "offline",
            "prompt" : "consent",
            "state" : state,
        }
    )

    print("Opening Google consent for read-only Calendar and Google Tasks access…")
    
    print("If the browser does not open, visit:", authorization_url)
    
    webbrowser.open(authorization_url)
    
    try:
        
        server.handle_request()
    
    finally:
        
        server.server_close()

    if result_state["error"]:
        
        raise RuntimeError(result_state["error"])
    
    if not result_state["code"]:
        
        raise TimeoutError("Timed out waiting for Google Calendar authorization.")

    token_request = Request(
        GOOGLE_OAUTH_TOKEN_URL,
        data = urlencode(
            {
                "client_id" : client_id,
                "client_secret" : client_secret,
                "code" : result_state["code"],
                "redirect_uri" : redirect_uri,
                "grant_type" : "authorization_code",
            }
        ).encode("utf-8"),
        headers = {"Content-Type" : "application/x-www-form-urlencoded"},
        method = "POST",
    )
    
    with urlopen(token_request, timeout = 20) as response:
        
        token_data = json.loads(response.read(64_000).decode("utf-8"))
    
    refresh_token = token_data.get("refresh_token")
    
    if not isinstance(refresh_token, str) or not refresh_token:
        
        raise RuntimeError("Google did not return a refresh token; revoke prior consent and retry.")

    _store_credentials(client_id, client_secret, refresh_token)
    
    print(f"Calendar OAuth credentials saved to {BACKEND_ENV_PATH}")
    
    print("Restart the Galaxy backend to load them. The refresh token was not printed.")


def main() -> None:
    
    parser = argparse.ArgumentParser(
        description = "Authorize read-only Google Calendar and Google Tasks access, then store credentials in the backend .env."
    )
    
    parser.add_argument(
        "credentials",
        type = Path,
        help = "Path to the OAuth client JSON downloaded from Google Cloud Console.",
    )
    
    args = parser.parse_args()
    
    setup_google_calendar_oauth(args.credentials.expanduser().resolve())


if __name__ == "__main__":
    
    main()
