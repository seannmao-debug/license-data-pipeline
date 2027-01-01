"""Build email with a guard that keeps test runs away from real people."""
from email.message import EmailMessage


def build(subject, body, recipient, *, test_recipient, live=False):
    """Unless live is True, redirect to test_recipient and tag the subject."""
    msg = EmailMessage()
    msg["To"] = recipient if live is True else test_recipient
    msg["Subject"] = subject if live is True else f"[TEST] {subject}"
    msg.set_content(body)
    return msg
