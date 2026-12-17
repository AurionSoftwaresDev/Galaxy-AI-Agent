import os

IMAP_SERVER_HOST : str = os.getenv(
    key = "IMAP_SERVER_HOST",
    default = "",
).strip()

IMAP_SERVER_PORT_RAW : str = os.getenv(
    key = "IMAP_SERVER_PORT",
    default = "993",
).strip()

IMAP_USERNAME : str = os.getenv(
    key = "IMAP_USERNAME",
    default = "",
).strip()

IMAP_PASSWORD : str = os.getenv(
    key = "IMAP_PASSWORD",
    default = "",
)
IMAP_TIMEOUT_SECONDS : int = 15
IMAP_MAX_RESULTS : int = 25
IMAP_MAX_HEADER_CHARS : int = 500
