"""Manager view for browsing and updating order payment status."""

import tkinter as tk
from tkinter import messagebox, Canvas, Scrollbar
import requests
from api.api_client import APIClient
from components.styled_button import make_button
from utils.error_handling import show_request_error, extract_error_message


class ManagerOrdersScreen:
    """Scrollable, paginated orders list with toggle-paid actions."""
    CARD_BG = "#2f2f2f"
    CARD_BORDER = "#555"
    TEXT_COLOR = "white"

    def __init__(self, root, on_navigate, page=1, unpaid_only=False):
        """Render the manager orders view and wire pagination/filter controls."""
        self.root = root
        self.on_navigate = on_navigate
        self.page = page
        self.unpaid_only = unpaid_only

        self.frame = tk.Frame(root, bg="#202020")
        self.frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Section: Title
        tk.Label(
            self.frame,
            text=f"All Orders — Page {self.page}",
            font=("Arial", 20, "bold"),
            fg="white",
            bg="#202020"
        ).pack(pady=(5, 15))

        # Section: Top toolbar
        toolbar = tk.Frame(self.frame, bg="#202020")
        toolbar.pack(pady=10)

        self.back_button = make_button(toolbar, "Back", self.go_manager_dashboard)
        self.back_button.pack(side="left", padx=10)

        self.prev_button = make_button(toolbar, "← Previous", lambda: self.change_page(-1))
        self.prev_button.pack(side="left", padx=10)

        pg_lbl = tk.Label(toolbar, text=f"Page {self.page}", fg="white", bg="#202020", font=("Arial", 12))
        pg_lbl.pack(side="left", padx=20)

        self.next_button = make_button(toolbar, "Next →", lambda: self.change_page(1))
        self.next_button.pack(side="left", padx=10)

        filter_label = "Show All Orders" if self.unpaid_only else "Show Unpaid Only"
        self.filter_button = make_button(toolbar, filter_label, self.toggle_filter)
        self.filter_button.pack(side="left", padx=10)

        # Section: Scroll area
        self.canvas = Canvas(self.frame, bg="#202020", highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)

        self.scrollbar = Scrollbar(self.frame, orient="vertical", command=self.canvas.yview)
        self.scrollbar.pack(side="right", fill="y")

        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.inner_frame = tk.Frame(self.canvas, bg="#202020")
        self.canvas_window = self.canvas.create_window(
            (0, 0), window=self.inner_frame, anchor="nw"
        )

        # Note: Keep scroll region in sync with content size.
        def update_scroll_region(event):
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self.inner_frame.bind("<Configure>", update_scroll_region)

        # Note: Match inner frame width to the canvas width.
        def resize_inner(event):
            self.canvas.itemconfig(self.canvas_window, width=event.width)
        self.canvas.bind("<Configure>", resize_inner)

        # Note: Bind/unbind mousewheel when cursor enters/leaves.
        self.canvas.bind("<Enter>", lambda e: self._bind_mousewheel())
        self.canvas.bind("<Leave>", lambda e: self._unbind_mousewheel())

        # Note: Slim scrollbar styling.
        self.scrollbar.configure(width=12)

        self.load_orders()

    # Section: Mousewheel helpers

    def _bind_mousewheel(self):
        """Attach mousewheel events for scrolling."""
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind_all("<Button-4>", self._on_mousewheel)   # Note: Linux scroll up
        self.canvas.bind_all("<Button-5>", self._on_mousewheel)

    def _unbind_mousewheel(self):
        """Detach mousewheel events to avoid leaking bindings."""
        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    def _on_mousewheel(self, event):
        """Scroll the canvas based on wheel input."""
        if event.num == 4:  # Note: Linux scroll up
            self.canvas.yview_scroll(-1, "units")
        elif event.num == 5:  # Note: Linux scroll down
            self.canvas.yview_scroll(1, "units")
        else:
            direction = -1 if event.delta > 0 else 1
            self.canvas.yview_scroll(direction, "units")

    # Section: Navigation

    def go_manager_dashboard(self):
        """Navigate back to the manager dashboard."""
        self.frame.destroy()
        self.on_navigate("manager_dashboard")

    def change_page(self, delta):
        """Recreate the screen with an incremented page number."""
        new_page = self.page + delta
        self.frame.destroy()
        ManagerOrdersScreen(self.root, self.on_navigate, new_page, self.unpaid_only)

    def toggle_filter(self):
        """Switch between all orders vs unpaid-only view."""
        self.unpaid_only = not self.unpaid_only
        self.frame.destroy()
        ManagerOrdersScreen(self.root, self.on_navigate, 1, self.unpaid_only)

    # Section: Load orders

    def load_orders(self):
        """Fetch orders and render cards; keeps pagination controls in sync."""
        for w in self.inner_frame.winfo_children():
            w.destroy()

        try:
            resp = APIClient.get_all_orders(self.page, self.unpaid_only)
            if resp.status_code != 200:
                raise Exception(extract_error_message(resp, "Failed to fetch orders"))
        except requests.exceptions.RequestException as e:
            show_request_error(e, "fetch orders", on_navigate=self.on_navigate, frame=self.frame)
            return
        except Exception:
            messagebox.showerror("Error", "Failed to fetch orders")
            self.go_manager_dashboard()
            return

        data = resp.json()
        orders = data.get("orders", [])
        total_pages = data.get("total_pages", 1)

        self.prev_button.config(state="disabled" if self.page <= 1 else "normal")
        self.next_button.config(state="disabled" if self.page >= total_pages else "normal")

        if not orders:
            tk.Label(
                self.inner_frame, 
                text="No orders found.", 
                fg="white", 
                bg="#202020", 
                font=("Arial", 12)
            ).pack()
            return

        # Section: Render orders
        for order in orders:
            card = tk.Frame(
                self.inner_frame,
                bg=self.CARD_BG,
                highlightbackground=self.CARD_BORDER,
                highlightthickness=1,
                bd=0,
                padx=12,
                pady=10
            )
            card.pack(fill="x", pady=12, padx=20)

            tk.Label(
                card, text=f"Order ID: {order['order_id']}",
                font=("Arial", 14, "bold"), fg="white", bg=self.CARD_BG
            ).pack(anchor="w")

            tk.Label(
                card, text=f"Customer: {order['customer']}",
                fg="white", bg=self.CARD_BG
            ).pack(anchor="w", pady=(2, 0))

            total = float(order["total_amount"])
            tk.Label(
                card, text=f"Total Amount: ${total:.2f}",
                fg="white", bg=self.CARD_BG
            ).pack(anchor="w")

            tk.Label(
                card, text=f"Paid: {order['is_paid']}",
                fg="white", bg=self.CARD_BG
            ).pack(anchor="w")

            make_button(
                card,
                "Toggle Paid",
                lambda oid=order["order_id"], state=not order["is_paid"]: self.toggle_paid(oid, state)
            ).pack(anchor="w", pady=8)

            tk.Label(
                card, text="Items:", font=("Arial", 11, "bold"),
                fg="white", bg=self.CARD_BG
            ).pack(anchor="w")

            for item in order["items"]:
                item_type = "RENT" if item["is_rental"] else "BUY"
                ###
                line = f"  • {item['book_title']} ({item_type}) x{item['quantity']} @ ${item['price']}"
                tk.Label(card, text=line, fg="white", bg=self.CARD_BG).pack(anchor="w")

    def toggle_paid(self, order_id, new_state):
        """Call API to flip paid flag then reload list."""
        try:
            resp = APIClient.set_order_paid(order_id, new_state)
            if resp.status_code == 200:
                self.load_orders()
            else:
                raise Exception(extract_error_message(resp, "Failed to update payment"))
        except requests.exceptions.RequestException as e:
            show_request_error(e, "update payment status", on_navigate=self.on_navigate, frame=self.frame)
        except Exception as e:
            messagebox.showerror("Error", str(e))
