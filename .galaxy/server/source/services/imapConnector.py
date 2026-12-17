"""Read-only IMAP metadata connector. Message bodies are never fetched."""

import imaplib
import json
import re
from email.header import decode_header, make_header
from email.parser import BytesHeaderParser
from email.policy import default

from source.config.toolConfigurations.imapConnectorConfig import (
    IMAP_MAX_HEADER_CHARS,
    IMAP_MAX_RESULTS,
    IMAP_PASSWORD,
    IMAP_SERVER_HOST,
    IMAP_SERVER_PORT_RAW,
    IMAP_TIMEOUT_SECONDS,
    IMAP_USERNAME,
)
from source.utils.logger import logger


def _json(success : bool, status : str, **payload) -> str:
    
    return json.dumps(
        {
            "success" : success,
            "status" : status,
            **payload
        },
        ensure_ascii = False,
        indent = 2
    )


def _decode_header(value : str | None) -> str:
    
    if not value:
        
        return ""
    
    try:
        
        return str(make_header(decode_header(value)))[:IMAP_MAX_HEADER_CHARS]
    
    except Exception:
        
        return value[:IMAP_MAX_HEADER_CHARS]


def list_recent_emails(
    mailbox : str = "INBOX",
    unread_only : bool = True,
    subject_contains : str | None = None,
    limit : int = 10,
) -> str:
    
    if not IMAP_SERVER_HOST or not IMAP_USERNAME or not IMAP_PASSWORD:
        
        return _json(
            False,
            "not_configured",
            required_environment = ["IMAP_SERVER_HOST",
                                  "IMAP_USERNAME",
                                  "IMAP_PASSWORD"]
        )
    
    if not re.fullmatch(r"[A-Za-z0-9._/-]{1,100}", mailbox):
        
        return _json(
            False,
            "invalid_mailbox",
            error = "Mailbox may contain only letters, digits, '.', '_', '/', and '-'."
        )

    limit = max(1, min(int(limit), IMAP_MAX_RESULTS))
    
    try:
        
        port = int(IMAP_SERVER_PORT_RAW)
        
        if not 1 <= port <= 65_535:
            
            raise ValueError
    
    except ValueError:
        
        return _json(
            success = False,
            status = "invalid_configuration",
            error = "IMAP_SERVER_PORT must be between 1 and 65535."
        )
    
    client = None
    
    try:
        
        client = imaplib.IMAP4_SSL(
            host = IMAP_SERVER_HOST,
            port = port,
            timeout = IMAP_TIMEOUT_SECONDS,
        )
        
        client.login(user = IMAP_USERNAME, password = IMAP_PASSWORD)
        
        status, _ = client.select(mailbox, readonly = True)
        
        if status != "OK":
            
            return _json(
                success = False, 
                status = "mailbox_unavailable", 
                mailbox = mailbox
            )

        criterion = "UNSEEN" if unread_only else "ALL"
        
        status, search_data = client.uid("search", None, criterion)
        
        if status != "OK":
            
            return _json(
                success = False, 
                status = "search_failed", 
                mailbox = mailbox
            )

        identifiers = (search_data[0] or b"").split()[-limit:]
        
        messages = []
        
        parser = BytesHeaderParser(policy = default)
        
        for identifier in reversed(identifiers):
            
            fetch_status, parts = client.uid(
                "fetch",
                identifier,
                "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])",
            )
            
            if fetch_status != "OK":
                
                continue
            
            header_bytes = next(
                (
                    part[1]
                    for part in parts if isinstance(part, tuple) and isinstance(part[1], bytes)
                ),
                b"",
            )
            
            headers = parser.parsebytes(text = header_bytes)
            
            subject = _decode_header(value = headers.get(name = "Subject"))
            
            if subject_contains and subject_contains.casefold() not in subject.casefold():
                
                continue
            
            messages.append(
                {
                    "uid" : identifier.decode(
                        encoding = "ascii",
                        errors = "ignore"
                    ),
                    "from" : _decode_header(value = headers.get(name = "From")),
                    "subject" : subject,
                    "date" : _decode_header(value = headers.get(name = "Date")),
                }
            )

        return _json(
            success = True,
            status = "listed",
            mailbox = mailbox,
            unread_only = unread_only,
            count = len(messages),
            messages = messages
        )
    
    except (imaplib.IMAP4.error, OSError, TimeoutError):
        
        logger.warning("Read-only IMAP metadata request failed")
        
        return _json(
            False,
            "connection_error",
            error = "Could not connect or authenticate to the configured IMAP server."
        )
    
    except Exception as exception:
        
        logger.exception("Unexpected read-only IMAP metadata error")
        
        return _json(False, "unexpected_error", error = type(exception).__name__)
    finally:
        
        if client is not None:
            
            try:
                
                client.logout()
            
            except Exception:
                
                pass
