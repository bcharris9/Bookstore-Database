"""Manager interface for CRUD on books using a Treeview table."""

import tkinter as tk
from tkinter import messagebox, ttk
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import requests
from api.api_client import APIClient
from components.styled_button import make_button
from utils.error_handling import show_request_error
from utils.error_handling import extract_error_message


class ManagerBooksScreen:
    """Supports adding, editing, deleting, searching, and paging books inline."""
    def __init__(self, root, on_navigate, page=1, search_query=None):
        """Render the manager books table and related controls."""
        self.root = root
        self.on_navigate = on_navigate
        self.editing = False
        self.page = page
        self.search_query = search_query
        self.total_pages = 1

        self.frame = tk.Frame(root)
        self.frame.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(
            self.frame,
            text="Manage Books",
            font=("Arial", 18, "bold")
        ).pack(pady=10)

        # Section: Add book
        self.add_frame = tk.Frame(self.frame)
        self.add_frame.pack(pady=5)

        tk.Label(self.add_frame, text="Title").grid(row=0, column=0)
        # Note: Inputs for creating a new book.
        self.fields = {
            "title": tk.Entry(self.add_frame, width=14),
            "author": tk.Entry(self.add_frame, width=14),
            "price_buy": tk.Entry(self.add_frame, width=8),
            "price_rent": tk.Entry(self.add_frame, width=8),
            "quantity_available": tk.Entry(self.add_frame, width=6)
        }

        tk.Label(self.add_frame, text="Author").grid(row=0, column=2)
        tk.Label(self.add_frame, text="Buy Price").grid(row=0, column=4)
        tk.Label(self.add_frame, text="Rent Price").grid(row=0, column=6)
        tk.Label(self.add_frame, text="Qty").grid(row=0, column=8)

        self.fields["title"].grid(row=0, column=1)
        self.fields["author"].grid(row=0, column=3)
        self.fields["price_buy"].grid(row=0, column=5)
        self.fields["price_rent"].grid(row=0, column=7)
        self.fields["quantity_available"].grid(row=0, column=9)

        make_button(self.add_frame, "Add", self.add_book).grid(row=0, column=10, padx=10)

        self.error_label = tk.Label(self.frame, text="", fg="red")
        self.error_label.pack()

        # Section: Search and pagination controls
        controls = tk.Frame(self.frame)
        controls.pack(fill="x", pady=(5, 10))

        search_row = tk.Frame(controls)
        search_row.pack(anchor="center")

        tk.Label(search_row, text="Search").pack(side="left", padx=(0, 6))
        self.search_entry = tk.Entry(search_row, width=22)
        self.search_entry.pack(side="left")
        if self.search_query:
            self.search_entry.insert(0, self.search_query)

        self.search_button = make_button(search_row, "Search", self.start_search)
        self.search_button.pack(side="left", padx=6)
        self.clear_button = make_button(search_row, "Clear", self.clear_search)
        self.clear_button.pack(side="left", padx=6)
        
        # Section: Treeview table
        table_container = tk.Frame(self.frame)
        table_container.pack(fill="both", expand=True)

        table_container.grid_rowconfigure(0, weight=1)
        table_container.grid_columnconfigure(0, weight=1)

        scrollbar_y = ttk.Scrollbar(table_container, orient="vertical")
        scrollbar_x = ttk.Scrollbar(table_container, orient="horizontal")

        self.tree = ttk.Treeview(
            table_container,
            columns=("id", "title", "author", "price_buy",
                     "price_rent", "quantity", "delete"),
            show="headings",
            yscrollcommand=scrollbar_y.set,
            xscrollcommand=scrollbar_x.set
        )

        scrollbar_y.config(command=self.tree.yview)
        scrollbar_x.config(command=self.tree.xview)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")
        scrollbar_x.grid(row=1, column=0, sticky="ew")

        headers = {
            "id": "ID",
            "title": "Title",
            "author": "Author",
            "price_buy": "Buy Price",
            "price_rent": "Rent Price",
            "quantity": "Quantity",
            "delete": "Delete"
        }

        for col in ("id", "title", "author", "price_buy",
                    "price_rent", "quantity", "delete"):
            self.tree.heading(col, text=headers.get(col, col))
            self.tree.column(col, width=120, minwidth=80, stretch=True, anchor="center")

        # Section: Event bindings
        self.tree.bind("<Double-1>", self.edit_cell)
        self.tree.bind("<Button-1>", self.handle_delete_click)

        # Section: Pagination row
        pagination = tk.Frame(self.frame)
        pagination.pack(fill="x", pady=10)

        pagination_inner = tk.Frame(pagination)
        pagination_inner.pack(anchor="center")

        self.prev_button = make_button(pagination_inner, "← Prev", lambda: self.change_page(-1))
        self.prev_button.pack(side="left")

        self.page_label = tk.Label(pagination_inner, text="Page 1")
        self.page_label.pack(side="left", padx=12)

        self.next_button = make_button(pagination_inner, "Next →", lambda: self.change_page(1))
        self.next_button.pack(side="left")

        make_button(self.frame, "Back", lambda: self.go_manager_dashboard()).pack(pady=10)

        self.load_books()

        root.update_idletasks()

    # Section: Navigation
    def go_manager_dashboard(self):
        """Navigate back to the manager dashboard."""
        self.frame.destroy()
        self.on_navigate("manager_dashboard")

    # Section: Load books
    def load_books(self):
        """Reload the table contents from the API."""
        self.tree.delete(*self.tree.get_children())

        try:
            resp = APIClient.get_books(keyword=self.search_query, page=self.page, per_page=100)

            if resp.status_code != 200:
                messagebox.showerror("Error", extract_error_message(resp, "Error loading books"))
                self.go_manager_dashboard()
                return

            payload = resp.json()
            self.total_pages = max(1, int(payload.get("total_pages", 1)))
            self.page_label.config(text=f"Page {self.page} / {self.total_pages}")
            self.prev_button.config(state="disabled" if self.page <= 1 else "normal")
            self.next_button.config(state="disabled" if self.page >= self.total_pages else "normal")

            for b in payload.get("books", []):
                title_value = b.get("title") or b.get("book_title")
                self.tree.insert(
                    "",
                    "end",
                    values=(
                        b["book_id"],
                        title_value,
                        b["author"],
                        b["price_buy"],
                        b["price_rent"],
                        b["quantity_available"],
                        "🗑 Delete"
                    )
                )

        except requests.exceptions.RequestException as e:
            show_request_error(e, "load books", on_navigate=self.on_navigate, frame=self.frame)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _coerce_field_value(self, field, raw_value):
        """
        Validate and coerce a field value for both add/edit flows.
        Returns the parsed value or raises ValueError with a user-friendly message.
        """
        # Normalize aliases between create/update payloads and DB columns.
        canonical = {
            "title": "book_title",
            "quantity": "quantity_available"
        }.get(field, field)

        text = str(raw_value).strip() if raw_value is not None else ""

        if canonical == "book_title":
            if not text:
                raise ValueError("Title cannot be empty.")
            if len(text) > 255:
                raise ValueError("Title must be 255 characters or less.")
            return text

        if canonical == "author":
            if not text:
                raise ValueError("Author cannot be empty.")
            if len(text) > 255:
                raise ValueError("Author must be 255 characters or less.")
            return text

        if canonical in ("price_buy", "price_rent"):
            if text == "":
                raise ValueError("Price is required.")
            try:
                dec_value = Decimal(text)
            except (InvalidOperation, ValueError):
                raise ValueError("Price must be a number.")
            # Constrain to DECIMAL(10,2) (max 8 digits + 2 decimal places).
            dec_value = dec_value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if dec_value < 0:
                raise ValueError("Price cannot be negative.")
            if dec_value > Decimal("99999999.99"):
                raise ValueError("Price is too large.")
            return float(dec_value)

        if canonical == "quantity_available":
            if text == "":
                raise ValueError("Quantity is required.")
            try:
                value = int(text)
            except ValueError:
                raise ValueError("Quantity must be a whole number.")
            if value < 0:
                raise ValueError("Quantity cannot be negative.")
            # INT column upper-bound check (MySQL INT).
            if value > 2147483647:
                raise ValueError("Quantity is too large.")
            return value

        return text

    # Section: Add book
    def add_book(self):
        """Read form inputs, post to API, and refresh the list."""
        try:
            title = self._coerce_field_value("title", self.fields["title"].get())
            author = self._coerce_field_value("author", self.fields["author"].get())
            price_buy = self._coerce_field_value("price_buy", self.fields["price_buy"].get())
            price_rent = self._coerce_field_value("price_rent", self.fields["price_rent"].get())
            quantity = self._coerce_field_value("quantity", self.fields["quantity_available"].get())
        except ValueError as e:
            self.error_label.config(text=str(e), fg="red")
            return

        data = {
            "title": title,
            "author": author,
            "price_buy": price_buy,
            "price_rent": price_rent,
            "quantity": quantity
        }

        try:
            resp = APIClient.create_book(data)
            if resp.status_code == 201:
                self.error_label.config(text="Book added!", fg="green")
                for f in self.fields.values():
                    f.delete(0, tk.END)
                self.load_books()
            else:
                raise Exception(extract_error_message(resp, "Failed to add book"))
        except requests.exceptions.RequestException as e:
            show_request_error(e, "add book", on_navigate=self.on_navigate, frame=self.frame)
        except Exception as e:
            self.error_label.config(text=str(e), fg="red")

    # Section: Search and pagination
    def start_search(self):
        """Apply search text and reset to page 1."""
        query = self.search_entry.get().strip()
        self.search_query = query or None
        self.page = 1
        self.load_books()

    def clear_search(self):
        """Clear search filters and reload first page."""
        self.search_query = None
        self.search_entry.delete(0, tk.END)
        self.page = 1
        self.load_books()

    def change_page(self, delta):
        """Move between pages while preserving search filter."""
        new_page = self.page + delta
        if new_page < 1:
            return
        self.page = new_page
        self.load_books()

    # Section: Edit cell
    def edit_cell(self, event):
        """Inline-edit a single cell (except delete column)."""
        self.editing = True

        row = self.tree.identify_row(event.y)
        col = self.tree.identify_column(event.x)

        if not row or not col:
            self.editing = False
            return

        col_idx = int(col.replace("#", "")) - 1
        col_key = self.tree["columns"][col_idx]

        # Note: Skip edit handling for the delete or id columns.
        if col_key in ("delete", "id"):
            self.editing = False
            return

        old_value = self.tree.item(row, "values")[col_idx]

        x, y, w, h = self.tree.bbox(row, col)
        entry = tk.Entry(self.tree)
        entry.place(x=x, y=y, width=w, height=h)
        entry.insert(0, old_value)
        entry.focus()

        def save(event):
            new_value = entry.get()
            entry.destroy()
            self.editing = False

            book_id = self.tree.item(row, "values")[0]
            self.update_book(book_id, col_key, new_value)

        entry.bind("<Return>", save)
        entry.bind("<FocusOut>", lambda e: (entry.destroy(), setattr(self, 'editing', False)))

    # Section: Update book
    def update_book(self, book_id, field, value):
        """Persist a field change to the API."""
        try:
            clean_value = self._coerce_field_value(field, value)
        except ValueError as e:
            messagebox.showerror("Invalid input", str(e))
            return

        canonical_field = {
            "title": "book_title",
            "quantity": "quantity_available"
        }.get(field, field)

        try:
            resp = APIClient.update_book(book_id, canonical_field, clean_value)
            if resp.status_code != 200:
                raise Exception(extract_error_message(resp, "Update failed"))
            self.load_books()
        except requests.exceptions.RequestException as e:
            show_request_error(e, "update book", on_navigate=self.on_navigate, frame=self.frame)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # Section: Delete column handler
    def handle_delete_click(self, event):
        """Handle clicks on the delete column and confirm removal."""
        if self.editing:
            return  # Note: Avoid deletes while editing.

        col = self.tree.identify_column(event.x)
        if col != "#7":  # Note: "#7" corresponds to the delete column.
            return

        row = self.tree.identify_row(event.y)
        if not row:
            return

        values = self.tree.item(row, "values")
        book_id = values[0]
        title = values[1]

        if messagebox.askyesno("Confirm Delete", f"Delete '{title}'?"):
            self.delete_book(book_id)

    def delete_book(self, book_id):
        """Call delete endpoint and reload table."""
        try:
            resp = APIClient.delete_book(book_id)
            if resp.status_code == 200:
                self.load_books()
            else:
                raise Exception(extract_error_message(resp, "Failed to delete"))
        except requests.exceptions.RequestException as e:
            show_request_error(e, "delete book", on_navigate=self.on_navigate, frame=self.frame)
        except Exception as e:
            messagebox.showerror("Error", str(e))
