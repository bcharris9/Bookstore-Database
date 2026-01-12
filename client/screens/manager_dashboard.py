"""Manager landing page for navigating to admin flows."""

import tkinter as tk
from components.styled_button import make_button
from state.session import Session

class ManagerDashboardScreen:
    def __init__(self, root, on_navigate):
        """Render the manager dashboard with admin shortcuts."""
        self.root = root
        self.on_navigate = on_navigate
        
        self.frame = tk.Frame(root)
        self.frame.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(self.frame, text="Manager Dashboard", font=("Arial", 18, "bold")).pack(pady=10)

        make_button(self.frame, "Register Manager", lambda: self.navigate("manager_register")).pack(pady=5)
        make_button(self.frame, "View Orders", lambda: self.navigate("manager_orders")).pack(pady=5)
        make_button(self.frame, "Manage Books", lambda: self.navigate("manager_books")).pack(pady=5)

        make_button(self.frame, "Logout", self.logout, bg="#b00").pack(pady=20)

        root.update_idletasks()

    def navigate(self, screen_name):
        """Navigate to the requested manager screen."""
        self.frame.destroy()
        self.on_navigate(screen_name)

    def logout(self):
        """Clear session and return to login."""
        from state.session import Session
        Session.clear()
        self.frame.destroy()
        self.on_navigate("login")
