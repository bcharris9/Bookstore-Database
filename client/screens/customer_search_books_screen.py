"""Customer book browsing/search UI with pagination and add-to-cart."""

import tkinter as tk
from tkinter import messagebox, Canvas, Scrollbar
import requests
from api.api_client import APIClient
from components.styled_button import make_button
from components.input_field import labeled_entry
from utils.error_handling import show_request_error, extract_error_message


class CustomerSearchBooksScreen:
    """Supports browsing, searching, and adding books to the cart."""
    CARD_BG = "#2f2f2f"
    CARD_BORDER = "#555"
    TEXT_COLOR = "white"

    def __init__(self, root, on_navigate, page=1, search_query=None):
        """Render the browse/search screen and wire interactions."""
        self.root = root
        self.on_navigate = on_navigate
        self.page = page
        self.search_query = search_query  # Note: None indicates browse mode.

        # Section: Main container
        self.frame = tk.Frame(root, bg="#202020")
        self.frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Section: Title
        tk.Label(
            self.frame,
            text="Browse Books",
            font=("Arial", 26, "bold"),
            fg="white",
            bg="#202020"
        ).pack(pady=(10, 20))

        # Section: Search bar
        search_row = tk.Frame(self.frame, bg="#202020")
        search_row.pack(pady=(0, 10))

        search_frame, self.search_entry = labeled_entry(search_row, "Search:")
        search_frame.pack(side="left", padx=8)

        # Note: Restore search text automatically.
        if self.search_query:
            self.search_entry.insert(0, self.search_query)


        make_button(search_row, "Search", self.start_search).pack(side="left", padx=10)
        make_button(search_row, "Clear Search", self.clear_search, bg="#555").pack(side="left", padx=10)

        # Section: Top actions
        actions = tk.Frame(self.frame, bg="#202020")
        actions.pack(pady=10)
        
        

        # Section: Pagination
        pagination = tk.Frame(self.frame, bg="#202020")
        pagination.pack(pady=(15, 15))

        self.back_button = make_button(pagination, "Back", lambda: self.go_to("customer_dashboard"), bg="#555")
        self.back_button.pack(side="left", padx=10)

        self.prev_button = make_button(pagination, "← Prev", lambda: self.change_page(-1))
        self.prev_button.pack(side="left", padx=10)

        self.page_label = tk.Label(
            pagination,
            text=f"Page {self.page}",
            fg="white",
            bg="#202020",
            font=("Arial", 13, "bold")
        )
        self.page_label.pack(side="left", padx=20)

        self.next_button = make_button(pagination, "Next →", lambda: self.change_page(1))
        self.next_button.pack(side="left", padx=10)

        # Section: Cart shortcut
        self.cart_button = make_button(
            pagination,
            "Cart 🛒",
            lambda: self.go_to("customer_cart"),
        )
        self.cart_button.pack(side="left", padx=10)


        # Section: Scroll area
        self.canvas = Canvas(self.frame, bg="#202020", highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)

        self.scrollbar = Scrollbar(self.frame, orient="vertical", command=self.canvas.yview)
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.inner_frame = tk.Frame(self.canvas, bg="#202020")
        self.canvas_window = self.canvas.create_window((0, 0), window=self.inner_frame, anchor="nw")

        self.inner_frame.bind("<Configure>",
                              lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>",
                         lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width))

        # Note: Bind/unbind mousewheel on enter/leave for consistent scrolling.
        self.canvas.bind("<Enter>", lambda e: self._bind_mousewheel())
        self.canvas.bind("<Leave>", lambda e: self._unbind_mousewheel())
        self.canvas.bind("<Destroy>", lambda e: self._unbind_mousewheel())

        # Section: Initial load
        self.load_books()

    # Section: Mousewheel
    def _bind_mousewheel(self):
        """Attach mousewheel bindings for scrolling."""
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind_all("<Button-4>", self._on_mousewheel)   # Note: Linux scroll up
        self.canvas.bind_all("<Button-5>", self._on_mousewheel)   # Note: Linux scroll down

    def _unbind_mousewheel(self):
        """Detach mousewheel bindings to avoid leaks."""
        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    def _on_mousewheel(self, event):
        """Scroll the canvas based on wheel input."""
        if event.num == 4:
            self.canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self.canvas.yview_scroll(1, "units")
        else:
            # Note: Normalize Windows/macOS delta values for smooth scroll.
            delta = int(-1 * (event.delta / 120)) if event.delta else 0
            if delta == 0:
                delta = -1 if event.delta > 0 else 1
            self.canvas.yview_scroll(delta, "units")

    # Section: Navigation
    def go_to(self, screen):
        """Navigate to another screen."""
        self.frame.destroy()
        self.on_navigate(screen)

    def change_page(self, delta):
        """Recreate screen with an updated page number."""
        new_page = self.page + delta
        self.frame.destroy()
        CustomerSearchBooksScreen(
            self.root, self.on_navigate,
            page=new_page, search_query=self.search_query
        )

    # Section: Search
    def start_search(self):
        """Apply a keyword search; reload from page 1."""
        query = self.search_entry.get().strip()
        if not query:
            messagebox.showerror("Error", "Enter a search term.")
            return

        self.frame.destroy()
        CustomerSearchBooksScreen(self.root, self.on_navigate, page=1, search_query=query)

    def clear_search(self):
        """Reset search query back to browse mode."""
        self.search_query = None
        self.search_entry.delete(0, tk.END)
        self.frame.destroy()
        CustomerSearchBooksScreen(self.root, self.on_navigate, page=1)

    # Section: Load books
    def load_books(self):
        """Fetch and render a page of books (search or browse mode)."""
        for w in self.inner_frame.winfo_children():
            w.destroy()

        try:
            resp = APIClient.get_books(page=self.page, keyword=self.search_query)
        except requests.exceptions.RequestException as e:
            show_request_error(e, "load books", on_navigate=self.on_navigate, frame=self.frame)
            return
        except Exception as e:
            messagebox.showerror("Error", f"Unexpected error: {e}")
            return

        if resp.status_code != 200:
            messagebox.showerror("Error", extract_error_message(resp, "Error loading books"))
            self.go_to("customer_dashboard")
            return

        data = resp.json()
        books = data.get("books", [])
        total_pages = data.get("total_pages", 1)

        # Pagination logic
        self.page_label.config(text=f"Page {self.page}")
        self.prev_button.config(state="disabled" if self.page <= 1 else "normal")
        self.next_button.config(state="disabled" if self.page >= total_pages else "normal")

        if not books:
            tk.Label(
                self.inner_frame,
                text="No books found.",
                fg="white",
                bg="#202020",
                font=("Arial", 14)
            ).pack(pady=20)
            return

        # Section: Book cards
        for book in books:

            # Outer container to center cards
            card_outer = tk.Frame(self.inner_frame, bg="#202020")
            card_outer.pack(fill="x", pady=12)

            # Card (max-width centered look)
            card = tk.Frame(
                card_outer,
                bg=self.CARD_BG,
                highlightbackground=self.CARD_BORDER,
                highlightthickness=1,
                padx=18,
                pady=16
            )
            card.pack(fill="x", padx=60)

            # Title
            tk.Label(
                card,
                text=book["book_title"],
                font=("Arial", 16, "bold"),
                fg="white",
                bg=self.CARD_BG
            ).pack(anchor="w")

            # Author
            tk.Label(
                card,
                text=f"Author: {book['author']}",
                fg="#cccccc",
                bg=self.CARD_BG,
                font=("Arial", 12)
            ).pack(anchor="w", pady=(2, 10))

            # Pricing row
            tk.Label(
                card,
                text=f"Buy: ${book['price_buy']}     Rent: ${book['price_rent']}",
                fg="white",
                bg=self.CARD_BG,
                font=("Arial", 12)
            ).pack(anchor="w", pady=(0, 15))

            # Button row
            btn_row = tk.Frame(card, bg=self.CARD_BG)
            btn_row.pack(anchor="w", pady=5)

            make_button(btn_row, "Buy",
                        lambda b=book: self.buy_or_rent(b, False)).pack(side="left", padx=5)

            make_button(btn_row, "Rent",
                        lambda b=book: self.buy_or_rent(b, True)).pack(side="left", padx=5)

    # Section: Actions
    def buy_or_rent(self, book, is_rental):
        """Prompt for quantity then add the selection to cart."""
        qty_win = tk.Toplevel(self.root)
        qty_win.title("Quantity")
        qty_win.configure(bg="#202020")
        qty_win.grab_set()

        tk.Label(
            qty_win, text=f"How many copies of '{book['book_title']}'?",
            bg="#202020", fg="white", font=("Arial", 12)
        ).pack(pady=10)

        qty_var = tk.IntVar(value=1)
        qty_input = tk.Entry(qty_win, textvariable=qty_var, width=5)
        qty_input.pack(pady=5)

        def confirm():
            try:
                qty = int(qty_var.get())
            except (tk.TclError, ValueError):
                messagebox.showerror("Error", "Enter a whole number for quantity.")
                return

            if qty <= 0:
                messagebox.showerror("Error", "Quantity must be at least 1.")
                return

            if qty > book["quantity_available"]:
                messagebox.showerror(
                    "Too Many",
                    f"Only {book['quantity_available']} copies available."

                )
                qty = book["quantity_available"]
                if qty == 0:
                    qty_win.destroy()
                    return

            qty_win.destroy()
            
            try:
                resp = APIClient.cart_add(
                    book_id=book["book_id"],
                    quantity=qty,
                    is_rental=is_rental
                )
            except requests.exceptions.RequestException as e:
                show_request_error(e, "add to cart", on_navigate=self.on_navigate, frame=self.frame)
                return
            except Exception as e:
                messagebox.showerror("Error", f"Unexpected error: {e}")
                return

            if resp.status_code != 200:
                messagebox.showerror("Error", extract_error_message(resp, "Could not add to cart"))
            else:
                mode = "rental" if is_rental else "purchase"
                messagebox.showinfo("Added", f"{qty} × '{book['book_title']}' added to cart ({mode}).")

        make_button(qty_win, "Add to Cart", confirm).pack(pady=10)
