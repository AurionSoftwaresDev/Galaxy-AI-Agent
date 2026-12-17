"""LangChain declarations for read-only IMAP access."""

import json

from langchain_core.tools import StructuredTool

from source.models.toolModels.imapConnectorModels import ListRecentEmailsModel
from source.security.permissionManager import PermissionManager
from source.services.imapConnector import list_recent_emails


def list_recent_emails_with_approval(
    mailbox : str = "INBOX",
    unread_only : bool = True,
    subject_contains : str | None = None,
    limit : int = 10,
) -> str:
    
    try:
        
        permission = PermissionManager(
            data = {
                "tool_name" : "list_recent_emails",
                "title" : "Read email message headers",
                "details" : f"Mailbox={mailbox}; unread_only={unread_only}; limit={limit}. Message bodies will not be opened.",
            }
        ).askPermission()
        
        if permission is not True:
            
            return '{"success": false, "status": "approval_denied"}'
        
        return list_recent_emails(mailbox, unread_only, subject_contains, limit)
    
    except Exception as exception:
        
        return json.dumps(
            {
                "success" : False,
                "status" : "approval_error",
                "error" : type(exception).__name__
            }
        )


listRecentEmailsTool : StructuredTool = StructuredTool.from_function(
    func = list_recent_emails_with_approval,
    name = "list_recent_emails",
    description = "Read recent email headers (sender, subject, date) over TLS from the configured IMAP account. Defaults to unread messages in INBOX. Message bodies are not fetched or marked read. Each access requires approval.",
    args_schema = ListRecentEmailsModel,
)
