import json
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import getaddresses

from source.config.configs import (
    getSMTPPORT,
    getSMTPSenderEmail,
    getSMTPSenderPassword,
    getSMTPServerHost,
)
from source.security.permissionManager import PermissionManager
from source.utils.logger import logger


def sendEmail(to : str, subject : str, html : str, dry_run : bool = False) -> str:

    logger.info("AI Agent Called send_email Tool...")

    if dry_run:
        
        return json.dumps(
            obj = {
                "success" : True,
                "status" : "preview",
                "sent" : False,
                "to" : to,
                "subject" : subject,
                "html" : html,
            },
            indent = 2,
        )

    permission = PermissionManager(
        data = {
            "tool_name" : "send_email",
            "title" : f"Galaxy AI wants to send an email to {to}",
            "details" : f"Subject: {subject}\n\n{html[:4_000]}",
        }
    ).askPermission()
    
    if permission is not True:
        
        return json.dumps(permission, indent = 2)

    FROM_EMAIL : str = str(getSMTPSenderEmail())

    SMTP_PORT : str = str(getSMTPPORT())
    
    SMTP_SERVER_HOST : str = str(getSMTPServerHost())
    
    SMTP_SENDER_PASSWORD : str = str(getSMTPSenderPassword())

    logger.info(f'Galaxy AI Agent Sending Email To: "{to}"')

    try:

        mail = EmailMessage()

        mail["Subject"] = subject
        
        mail["To"] = to
        
        mail["From"] = FROM_EMAIL

        mail.set_content("This Email Contains HTML Content...")

        mail.add_alternative(html, subtype = "html")

        logger.info("Connecting To SMTP Server For Sending Email...")

        smtp_port = int(SMTP_PORT)
        
        smtp_class = smtplib.SMTP_SSL if smtp_port == 465 else smtplib.SMTP
        
        with smtp_class(
            host = SMTP_SERVER_HOST,
            port = smtp_port,
            timeout = 15,
            **({
                "context" : ssl.create_default_context()
            } if smtp_port == 465 else {}),
        ) as server:
            
            server.ehlo()
            
            if smtp_port != 465:
                
                server.starttls(context = ssl.create_default_context())
                
                server.ehlo()
            
            logger.info("AI Agent Logging In To User Account To Send Email...")
            
            server.login(user = FROM_EMAIL, password = SMTP_SENDER_PASSWORD)
            
            refused_recipients = server.send_message(mail) or {}

        if refused_recipients:
            all_recipients = {
                address.casefold()
                for _, address in getaddresses([to])
                if address
            }
            rejected = {address.casefold() for address in refused_recipients}
            accepted_any = bool(all_recipients - rejected)
            return json.dumps(
                {
                    "success": False,
                    "status": "partial_recipient_rejection" if accepted_any else "recipient_rejected",
                    "sent": accepted_any,
                    "to": to,
                    "subject": subject,
                    "rejected_recipients": sorted(refused_recipients),
                },
                indent=2,
            )

        logger.info(f'Galaxy AI Agent Sended Email Successfully To: "{to}"')

        return json.dumps(
            {
                "success": True,
                "status": "sent",
                "sent": True,
                "subject": subject,
                "from": FROM_EMAIL,
                "to": to,
            },
            indent=2,
        )
    
    except Exception as exception:

        logger.exception(
            f"AI Agent Failed To Send Email: To : \" { to } \" Exception: { exception } "
        )

        return json.dumps(
            {
                "success": False,
                "status": "failed",
                "sent": False,
                "subject": subject,
                "from": FROM_EMAIL,
                "to": to,
                "error": type(exception).__name__,
            },
            indent=2,
        )
