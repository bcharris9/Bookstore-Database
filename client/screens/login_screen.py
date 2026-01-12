"""Login UI that authenticates and routes to dashboards."""

import tkinter as tk
from tkinter import messagebox
import requests
import sys
from api.api_client import APIClient
from state.session import Session
from components.input_field import labeled_entry
from components.styled_button import make_button
from utils.error_handling import show_request_error, extract_error_message

class LoginScreen:
    def __init__(self, root, on_navigate):
        """Build the login UI and wire navigation callbacks."""
        self.root = root
        self.on_navigate = on_navigate

        self.frame = tk.Frame(root)
        self.frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Top bar with quit button aligned to the right
        top_bar = tk.Frame(self.frame)
        top_bar.pack(fill="x")
        make_button(top_bar, "Quit", self.quit_app, bg="#883333").pack(side="right")

        tk.Label(self.frame, text="Login", font=("Arial", 18, "bold")).pack(pady=10)

        # Input fields
        user_frame, self.username_entry = labeled_entry(self.frame, "Username:")
        pass_frame, self.password_entry = labeled_entry(self.frame, "Password:", show="*")

        user_frame.pack(pady=5)
        pass_frame.pack(pady=5)

        # Buttons
        btn_frame = tk.Frame(self.frame)
        btn_frame.pack(pady=10)

        login_btn = make_button(btn_frame, "Login", self.login)
        register_btn = make_button(btn_frame, "Register", self.go_register, bg="#555")

        register_btn.pack(side="left", padx=5)
        login_btn.pack(side="left", padx=5)
        

        root.update_idletasks()

    def login(self):
        """Perform API login and navigate based on role."""
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()

        if not username or not password:
            messagebox.showerror("Error", "Please enter username and password.")
            return

        try:
            resp = APIClient.login(username, password)
        except requests.exceptions.RequestException as e:
            show_request_error(e, "log in")
            return
        except Exception as e:
            messagebox.showerror("Error", f"Unexpected error: {e}")
            return

        if resp.status_code != 200:
            messagebox.showerror("Error", extract_error_message(resp, "Login failed"))
            return

        data = resp.json()
        Session.set_session(data["user"], data["access_token"])

        # Navigate based on user role
        self.frame.destroy()
        if data["user"]["is_manager"]:
            self.on_navigate("manager_dashboard")
        else:
            self.on_navigate("customer_dashboard")

    def quit_app(self):
        """Close the UI and terminate the process."""
        self.root.destroy()
        sys.exit(0)

    def go_register(self):
        """Navigate to registration screen."""
        self.frame.destroy()
        self.on_navigate("register")
