"""Registration UI for customers and managers."""

import tkinter as tk
from tkinter import messagebox
import requests
from api.api_client import APIClient
from components.input_field import labeled_entry
from components.styled_button import make_button
from utils.error_handling import show_request_error, extract_error_message

class RegisterScreen:
    def __init__(self, root, on_navigate, is_manager=False):
        """Build the registration form UI."""
        self.root = root
        self.on_navigate = on_navigate
        self.is_manager = is_manager
        self.back_target = "manager_dashboard" if is_manager else "login"

        self.frame = tk.Frame(root)
        self.frame.pack(fill="both", expand=True, padx=20, pady=20)

        title = "Register Manager" if is_manager else "Register"
        tk.Label(self.frame, text=title, font=("Arial", 18, "bold")).pack(pady=10)

        user_f, self.username_entry = labeled_entry(self.frame, "Username:")
        email_f, self.email_entry = labeled_entry(self.frame, "Email:")
        pass_f, self.password_entry = labeled_entry(self.frame, "Password:", show="*")

        user_f.pack(pady=5)
        email_f.pack(pady=5)
        pass_f.pack(pady=5)

        btn_frame = tk.Frame(self.frame)
        btn_frame.pack(pady=10)

        register_btn = make_button(
            btn_frame,
            "Submit",
            self.register_manager if is_manager else self.register_user
        )
        back_label = "Back to Dashboard" if is_manager else "Back to Login"
        back_btn = make_button(btn_frame, back_label, self.go_back, bg="#555")

        back_btn.pack(side="left", padx=5)
        register_btn.pack(side="left", padx=5)
        
        root.update_idletasks()

    def _register(self, is_manager):
        """Common registration handler for users/managers."""
        username = self.username_entry.get().strip()
        email = self.email_entry.get().strip()
        password = self.password_entry.get().strip()

        if not username or not email or not password:
            messagebox.showerror("Error", "All fields are required.")
            return

        action_label = "register manager" if is_manager else "register"
        try:
            resp = APIClient.register(username, email, password, is_manager=is_manager)
        except requests.exceptions.RequestException as e:
            show_request_error(
                e,
                action_label,
                on_navigate=self.on_navigate if is_manager else None,
                frame=self.frame if is_manager else None
            )
            if not is_manager:
                self.go_back()
            return
        except Exception as e:
            messagebox.showerror("Error", f"Unexpected error: {e}")
            return
        
        if resp.status_code not in (200, 201):
            messagebox.showerror("Error", extract_error_message(resp, "Registration failed"))

        else:
            if is_manager:
                messagebox.showinfo("Success", "Manager registration successful.")
                self.username_entry.delete(0, tk.END)
                self.email_entry.delete(0, tk.END)
                self.password_entry.delete(0, tk.END)
            else:
                messagebox.showinfo("Success", "Registration successful. Please log in.")
                self.go_back()

    def register_user(self):
        """Register a standard customer."""
        self._register(is_manager=False)

    def register_manager(self):
        """Register a manager (requires manager auth token)."""
        self._register(is_manager=True)

    def go_back(self):
        """Return to the appropriate previous screen."""
        self.frame.destroy()
        self.on_navigate(self.back_target)
