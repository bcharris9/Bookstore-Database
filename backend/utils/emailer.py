"""SMTP wrapper utilities for sending plain-text emails and receipts."""

import os
import smtplib
import ssl
from email.message import EmailMessage
from config import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_USE_TLS, SMTP_SENDER_EMAIL


def send_email(to_email: str, subject: str, body: str):
    """
    Send a plain-text email. Returns (success: bool, error: str|None).
    Gracefully no-ops if SMTP configuration is missing.
    """
    if not SMTP_HOST or not SMTP_SENDER_EMAIL:
        return False, "Email disabled: SMTP_HOST or SMTP_SENDER_EMAIL not set"

    msg = EmailMessage()
    msg["From"] = SMTP_SENDER_EMAIL
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    try:
        if SMTP_USE_TLS:
            context = ssl.create_default_context()
            with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as server:
                server.starttls(context=context)
                if SMTP_USER:
                    server.login(SMTP_USER, SMTP_PASSWORD)
                server.send_message(msg)
        else:
            with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=10) as server:
                if SMTP_USER:
                    server.login(SMTP_USER, SMTP_PASSWORD)
                server.send_message(msg)
    except Exception as exc:
        return False, str(exc)

    return True, None


def send_receipt_email(to_email: str, username: str, order_id: int, items, total_amount: float):
    """
    Convenience wrapper to format and send an order receipt.
    items should be a list of dicts: {book_title, quantity, price, is_rental}
    """
    lines = [
        f"Hi {username},",
        "",
        f"Thanks for your order #{order_id}. Here is your receipt:",
        "",
        "Items:"
    ]

    for item in items:
        mode = "Rent" if item.get("is_rental") else "Buy"
        lines.append(
            f"- {item.get('book_title')} ({mode}) x{item.get('quantity')}: ${float(item.get('price', 0)):.2f}"
        )

    lines.extend([
        "",
        f"Total: ${float(total_amount):.2f}",
        "",
        "Thanks for shopping with us!"
    ])

    subject = f"Receipt for Order #{order_id}"
    body = "\n".join(lines)
    return send_email(to_email, subject, body)
