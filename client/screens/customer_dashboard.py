"""Landing page for customers with navigation to key flows."""

import tkinter as tk
from components.styled_button import make_button

class CustomerDashboardScreen:
    def __init__(self, root, on_navigate):
        """Render the customer dashboard shortcuts."""
        self.root = root
        self.on_navigate = on_navigate

        # Main frame
        self.frame = tk.Frame(root, bg="#202020")
        self.frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Title
        tk.Label(
            self.frame,
            text="Customer Dashboard",
            font=("Arial", 22, "bold"),
            fg="white",
            bg="#202020"
        ).pack(pady=20)

        # Buttons container
        btn_container = tk.Frame(self.frame, bg="#202020")
        btn_container.pack(pady=20)

        # Search Books
        search_btn = make_button(
            btn_container,
            "Search for Books",
            lambda: self.go_to("customer_search_books")
        )
        search_btn.pack(pady=10, ipadx=30, ipady=8)

        # View Orders
        view_orders_btn = make_button(
            btn_container,
            "View My Orders",
            lambda: self.go_to("customer_view_orders")
        )
        view_orders_btn.pack(pady=10, ipadx=30, ipady=8)

        # View Cart
        '''view_orders_btn = make_button(
            btn_container,
            "View Cart",
            lambda: self.go_to("customer_cart")
        )
        view_orders_btn.pack(pady=10, ipadx=30, ipady=8)'''

        # Logout
        logout_btn = make_button(
            btn_container,
            "Logout",
            lambda: self.logout(),
        )
        logout_btn.pack(pady=10, ipadx=30, ipady=8)


    def go_to(self, screen_name):
        """Navigate to the requested customer screen."""
        self.frame.destroy()
        self.on_navigate(screen_name)

    def logout(self):
        """Clear session and return to login."""
        from state.session import Session
        Session.clear()
        self.frame.destroy()
        self.on_navigate("login")
