"""Simple request-body validators."""

def validate_registration(data):
    """Ensure required registration fields are present."""
    required = ["username", "email", "password"]
    missing = [f for f in required if not data.get(f)]
    if missing:
        return False, f"Missing fields: {', '.join(missing)}"
    return True, ""

def validate_login(data):
    """Ensure required login fields are present."""
    required = ["username", "password"]
    missing = [f for f in required if not data.get(f)]
    if missing:
        return False, f"Missing fields: {', '.join(missing)}"
    return True, ""
