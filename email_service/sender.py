
# email_service/sender.py

import os

import resend
from dotenv import load_dotenv


load_dotenv()


def get_email_configuration():
    """Read and validate email configuration."""
    api_key = os.getenv("RESEND_API_KEY")
    sender = os.getenv("EMAIL_FROM")
    recipients_raw = os.getenv("EMAIL_TO", "")

    recipients = [
        address.strip()
        for address in recipients_raw.split(",")
        if address.strip()
    ]

    missing = []

    if not api_key:
        missing.append("RESEND_API_KEY")

    if not sender:
        missing.append("EMAIL_FROM")

    if not recipients:
        missing.append("EMAIL_TO")

    if missing:
        raise RuntimeError(
            "Missing email configuration: "
            + ", ".join(missing)
        )

    return api_key, sender, recipients


def send_email(html_content, subject=None):
    """Send the HTML newsletter using Resend."""
    if not html_content or not str(html_content).strip():
        raise ValueError("Cannot send an empty email.")

    api_key, sender, recipients = get_email_configuration()

    resend.api_key = api_key

    email_data = {
        "from": sender,
        "to": recipients,
        "subject": subject or "SportsDesk AI | Daily Sports Briefing",
        "html": html_content,
    }

    try:
        response = resend.Emails.send(email_data)
    except Exception as error:
        raise RuntimeError(
            f"Resend could not send the newsletter: {error}"
        ) from error

    print("Newsletter successfully submitted to Resend.")

    return response
