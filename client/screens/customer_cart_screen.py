"""Cart review/checkout screen for customers."""

import tkinter as tk
from tkinter import messagebox, Canvas, Scrollbar
import requests
from api.api_client import APIClient
from components.styled_button import make_button
from utils.error_handling import show_request_error, extract_error_message


class CustomerCartScreen:
    """Lists cart items with remove + checkout actions."""
    CARD_BG = "#2f2f2f"
    CARD_BORDER = "#555"

    def __init__(self, root, on_navigate):
        """Render the cart screen and wire navigation/actions."""
        self.root = root
        self.on_navigate = on_navigate

        # Section: Main container
        self.frame = tk.Frame(root, bg="#202020")
        self.frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Section: Title
        tk.Label(
            self.frame,
            text="My Cart",
            font=("Arial", 24, "bold"),
            fg="white",
            bg="#202020"
        ).pack(pady=15)

        # Section: Back button
        make_button(
            self.frame, "← Back to Browse",
            lambda: self.go("customer_search_books"),
            bg="#555"
        ).pack(pady=(0, 10))

        # Section: Checkout button
        make_button(
            self.frame,
            "Checkout",
            self.checkout,
        ).pack(pady=(0, 20))

        # Section: Total label
        self.total_label = tk.Label(
            self.frame,
            text="Total: $0.00",
            font=("Arial", 16, "bold"),
            fg="white",
            bg="#202020"
        )
        self.total_label.pack(pady=(0, 20))

        # Section: Scrollable area
        self.canvas = Canvas(self.frame, bg="#202020", highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)

        self.scrollbar = Scrollbar(self.frame, orient="vertical", command=self.canvas.yview)
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.inner_frame = tk.Frame(self.canvas, bg="#202020")
        self.canvas_window = self.canvas.create_window((0, 0), window=self.inner_frame, anchor="nw")
        self._bind_inner_frame()
        # Initialize width immediately to avoid left-to-right jump
        self.canvas.update_idletasks()
        self.canvas.itemconfig(self.canvas_window, width=self.canvas.winfo_width())
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width))

        # Enable scrolling anywhere inside the window
        self.canvas.bind("<Enter>", lambda e: self._bind_mousewheel())
        self.canvas.bind("<Leave>", lambda e: self._unbind_mousewheel())

        # Load cart immediately
        self.load_cart()

    # Section: Navigation
    def go(self, screen):
        """Navigate to a different screen."""
        self.frame.destroy()
        self.on_navigate(screen)

    # Section: Scrolling
    def _on_mousewheel(self, event):
        """Scroll the canvas based on wheel input."""
        if event.num == 4:
            self.canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self.canvas.yview_scroll(1, "units")
        else:
            direction = -1 if event.delta > 0 else 1
            self.canvas.yview_scroll(direction, "units")

    def _bind_mousewheel(self):
        """Bind mousewheel to the whole window for smoother scrolling."""
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind_all("<Button-4>", self._on_mousewheel)
        self.canvas.bind_all("<Button-5>", self._on_mousewheel)

    def _unbind_mousewheel(self):
        """Unbind mousewheel events when leaving the canvas."""
        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    # Section: Load cart items
    def load_cart(self):
        """Fetch cart items and rebuild the card list."""
        items = self._fetch_cart_items()
        if items is not None:
            self._render_items(items)

    # Section: Remove item from cart
    def remove_item(self, item_id):
        """Call API to remove a cart item then reload list."""
        try:
            resp = APIClient.cart_remove(item_id)
        except requests.exceptions.RequestException as e:
            show_request_error(e, "remove item", on_navigate=self.on_navigate, frame=self.frame)
            return
        except Exception as e:
            messagebox.showerror("Error", f"Unexpected error: {e}")
            return

        if resp.status_code != 200:
            messagebox.showerror("Error", extract_error_message(resp, "Could not remove item"))
        else:
            self.load_cart()

    # Section: Checkout
    def checkout(self):
        """Confirm with user then submit checkout to backend."""
        if not messagebox.askyesno("Confirm", "Proceed to checkout?"):
            return

        try:
            resp = APIClient.cart_checkout()
        except requests.exceptions.RequestException as e:
            show_request_error(e, "checkout", on_navigate=self.on_navigate, frame=self.frame)
            return
        except Exception as e:
            messagebox.showerror("Error", f"Unexpected error: {e}")
            return

        if resp.status_code != 200:
            messagebox.showerror("Error", extract_error_message(resp, "Checkout failed"))
        else:
            # Surface email receipt status if provided
            try:
                data = resp.json()
            except Exception:
                data = {}

            email_status = data.get("receipt_email")
            status_text = ""
            if email_status:
                status_text = f"\nEmail receipt: {email_status}"

            messagebox.showinfo("Success", f"Your order has been placed!{status_text}")
            self.load_cart()  # refresh to empty cart

    def _show_inner_message(self, text):
        """Display a single message in the scroll area (e.g., loading/empty)."""
        for w in self.inner_frame.winfo_children():
            w.destroy()
        tk.Label(
            self.inner_frame,
            text=text,
            fg="white",
            bg="#202020",
            font=("Arial", 14)
        ).pack(pady=20)

    def _bind_inner_frame(self):
        """Keep scrollregion in sync with inner frame size."""
        self.inner_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

    def _fetch_cart_items(self):
        """Fetch cart items and return a list; handle errors inline."""
        try:
            resp = APIClient.cart_view()
        except requests.exceptions.RequestException as e:
            show_request_error(e, "load cart", on_navigate=self.on_navigate, frame=self.frame)
            return None
        except Exception as e:
            messagebox.showerror("Error", f"Unexpected error: {e}")
            return None

        if resp.status_code != 200:
            messagebox.showerror("Error", extract_error_message(resp, "Could not load cart"))
            return None

        return resp.json().get("items", [])

    def _render_items(self, items):
        """Render cart items into the inner frame without reflow jitter."""
        for w in self.inner_frame.winfo_children():
            w.destroy()

        # Ensure the window width stays consistent before adding new content
        self.canvas.update_idletasks()
        self.canvas.itemconfig(self.canvas_window, width=self.canvas.winfo_width())

        if not items:
            self._show_inner_message("Your cart is empty.")
            self.total_label.config(text="Total: $0.00")
            return

        total = 0
        for item in items:
            price = float(item["price_rent"] if item["is_rental"] else item["price_buy"])
            qty = int(item["quantity"])
            subtotal = price * qty
            total += subtotal

            outer = tk.Frame(self.inner_frame, bg="#202020")
            outer.pack(fill="x", pady=10)

            card = tk.Frame(
                outer, bg=self.CARD_BG,
                highlightbackground=self.CARD_BORDER,
                highlightthickness=1,
                padx=15, pady=15
            )
            card.pack(fill="x", padx=60)

            tk.Label(
                card, text=f"{item['book_title']} {'(Rental)' if item['is_rental'] else '(Purchase)'}",
                fg="white", bg=self.CARD_BG,
                font=("Arial", 15, "bold")
            ).pack(anchor="w")

            tk.Label(
                card, text=f"Quantity: {qty}",
                fg="#cccccc", bg=self.CARD_BG
            ).pack(anchor="w")

            tk.Label(
                card,
                text=f"{'Rent' if item['is_rental'] else 'Buy'} Price: ${price:.2f}",
                fg="white", bg=self.CARD_BG
            ).pack(anchor="w")

            tk.Label(
                card,
                text=f"Subtotal: ${subtotal:.2f}",
                fg="white", bg=self.CARD_BG
            ).pack(anchor="w", pady=(2, 10))

            make_button(
                card, "Remove",
                lambda id=item["cart_item_id"]: self.remove_item(id),
                bg="#883333"
            ).pack(anchor="e")

        self.total_label.config(text=f"Total: ${total:.2f}")
