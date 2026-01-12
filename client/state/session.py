"""In-memory session storage for token + user info."""

class Session:
    user = None
    token = None

    @staticmethod
    def set_session(user, token):
        """Persist authenticated user and JWT token."""
        Session.user = user
        Session.token = token

    @staticmethod
    def get_token():
        """Return the current JWT token, if any."""
        return Session.token

    @staticmethod
    def get_user():
        """Return the current user payload, if any."""
        return Session.user

    @staticmethod
    def clear():
        """Reset stored session data."""
        Session.user = None
        Session.token = None
