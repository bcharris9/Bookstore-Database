"""Customer order history list."""

import tkinter as tk
from tkinter import messagebox, Canvas, Scrollbar
import requests
from api.api_client import APIClient
from components.styled_button import make_button
from utils.error_handling import show_request_error, extract_error_message

class CustomerViewOrdersScreen:
    """Scrollable display of the current user's past orders."""
    CARD_BG = "#2f2f2f"
    CARD_BORDER = "#555"

    def __init__(self, root, on_navigate):
        """Render the order history screen and wire navigation."""
        self.root = root
        self.on_navigate = on_navigate

        # Section: Main frame
        self.frame = tk.Frame(root, bg="#202020")
        self.frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Section: Title
        tk.Label(
            self.frame,
            text="My Orders",
            font=("Arial", 26, "bold"),
            fg="white",
            bg="#202020"
        ).pack(pady=20)

        # Section: Back button
        make_button(
            self.frame,
            "← Back",
            lambda: self.go_to("customer_dashboard"),
            bg="#555"
        ).pack(pady=(0, 15))

        # Section: Scroll area
        self.canvas = Canvas(self.frame, bg="#202020", highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)

        self.scrollbar = Scrollbar(self.frame, orient="vertical", command=self.canvas.yview)
        self.scrollbar.pack(side="right", fill="y")

        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.inner = tk.Frame(self.canvas, bg="#202020")
        self.canvas_window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")

        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width))

        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # Load orders
        self.load_orders()

    def _on_mousewheel(self, event):
        """Scroll the canvas based on wheel input."""
        direction = -1 if event.delta > 0 else 1
        self.canvas.yview_scroll(direction, "units")

    def go_to(self, screen):
        """Navigate to another screen."""
        self.frame.destroy()
        self.on_navigate(screen)

    def load_orders(self):
        """Pull orders from API and render cards."""
        # Clear old content
        for w in self.inner.winfo_children():
            w.destroy()

        # Fetch orders
        try:
            resp = APIClient.get_my_orders()
        except requests.exceptions.RequestException as e:
            show_request_error(e, "load orders", on_navigate=self.on_navigate, frame=self.frame)
            return
        except Exception as e:
            messagebox.showerror("Error", f"Unexpected error: {e}")
            return

        if resp.status_code != 200:
            messagebox.showerror("Error", extract_error_message(resp, "Could not retrieve orders"))
            self.go_to("customer_dashboard")
            return

        orders = resp.json().get("orders", [])

        if not orders:
            tk.Label(
                self.inner,
                text="You have no orders.",
                fg="white",
                bg="#202020",
                font=("Arial", 14)
            ).pack(pady=40)
            return

        for order in orders:
            card_outer = tk.Frame(self.inner, bg="#202020")
            card_outer.pack(fill="x", pady=12)

            card = tk.Frame(
                card_outer,
                bg=self.CARD_BG,
                highlightbackground=self.CARD_BORDER,
                highlightthickness=1,
                padx=18,
                pady=14
            )
            card.pack(fill="x", padx=60)

            # Header
            tk.Label(
                card,
                text=f"Order #{order['order_id']} — {order['order_date']}",
                font=("Arial", 15, "bold"),
                fg="white",
                bg=self.CARD_BG
            ).pack(anchor="w")

            tk.Label(
                card,
                text=f"Total: ${order['total_amount']:.2f}",
                fg="#cccccc",
                bg=self.CARD_BG,
                font=("Arial", 12)
            ).pack(anchor="w", pady=(2, 10))

            # Items
            for item in order["items"]:
                text = f"• {item['book_title']}  ×{item['quantity']}  ({'Rental' if item['is_rental'] else 'Purchased'})"
                tk.Label(
                    card, text=text,
                    fg="white", bg=self.CARD_BG
                ).pack(anchor="w")
