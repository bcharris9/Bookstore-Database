"""Shared helpers for displaying network/connection errors in the UI."""

import requests
from tkinter import messagebox
from state.session import Session


def _navigate_home(on_navigate, frame=None):
    """Send the user back to the appropriate dashboard (or login if unknown)."""
    if frame is not None:
        frame.destroy()
    user = Session.get_user()
    if user and isinstance(user, dict):
        dest = "manager_dashboard" if user.get("is_manager") else "customer_dashboard"
    else:
        dest = "login"
    on_navigate(dest)


def show_request_error(exc, action="perform this action", on_navigate=None, frame=None):
    """Display a friendly error dialog based on the requests exception type."""
    if isinstance(exc, requests.exceptions.ConnectionError):
        msg = "Cannot reach the backend. Please make sure the server is running."
    elif isinstance(exc, requests.exceptions.Timeout):
        msg = "Request timed out. Please check your connection or restart the server."
    else:
        msg = f"Network error while trying to {action}: {exc}"

    messagebox.showerror("Error", msg)

    # Optionally route the user back to their dashboard/login to keep the UI stable.
    if on_navigate is not None:
        _navigate_home(on_navigate, frame)


def extract_error_message(resp, default_message):
    """Best-effort to extract a human message from an HTTP response."""
    try:
        payload = resp.json()
        if isinstance(payload, dict):
            return payload.get("error") or payload.get("message") or default_message
    except ValueError:
        pass

    body = (resp.text or "").strip()
    if body:
        return body
    return f"{default_message} (status {resp.status_code})"
