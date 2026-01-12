"""Tkinter entrypoint that swaps between all app screens."""

import tkinter as tk
from screens.login_screen import LoginScreen
from screens.register_screen import RegisterScreen
from screens.customer_dashboard import CustomerDashboardScreen
from screens.manager_dashboard import ManagerDashboardScreen
from screens.manager_orders_screen import ManagerOrdersScreen
from screens.manager_books_screen import ManagerBooksScreen
from screens.customer_search_books_screen import CustomerSearchBooksScreen
from screens.customer_view_orders_screen import CustomerViewOrdersScreen
from screens.customer_cart_screen import CustomerCartScreen

class App:
    def __init__(self, root):
        """Initialize the root window and show the login screen."""
        self.root = root
        self.current_screen = None
        self.root.title("Blake's Book Store")
        self.root.attributes('-fullscreen', True)
        self.root.bind("<Escape>", self.exit_fullscreen)
        self.show_screen("login")

    def exit_fullscreen(self, event=None):
        """Exit fullscreen mode (bound to Escape)."""
        self.root.attributes('-fullscreen', False)
        self.root.geometry("900x600")

    def clear_screen(self):
        """Destroy the current screen frame if one is mounted."""
        if self.current_screen is not None:
            self.current_screen.frame.destroy()

    def show_screen(self, name):
        """Destroy the current screen and mount a new one by route name."""
        self.clear_screen()

        if name == "login":
            self.current_screen = LoginScreen(self.root, self.show_screen)
        elif name == "register":
            self.current_screen = RegisterScreen(self.root, self.show_screen)
        elif name == "customer_dashboard":
            self.current_screen = CustomerDashboardScreen(self.root, self.show_screen)
        elif name == "manager_dashboard":
            self.current_screen = ManagerDashboardScreen(self.root, self.show_screen)
        elif name == "manager_orders":
            self.current_screen = ManagerOrdersScreen(self.root, self.show_screen)
        elif name == "manager_books":
            self.current_screen = ManagerBooksScreen(self.root, self.show_screen)
        elif name == "manager_register":
            self.current_screen = RegisterScreen(self.root, self.show_screen, is_manager=True)
        elif name == "customer_search_books":
            self.current_screen = CustomerSearchBooksScreen(self.root, self.show_screen)
        elif name == "customer_view_orders":
            self.current_screen = CustomerViewOrdersScreen(self.root, self.show_screen)
        elif name == "customer_cart":
            self.current_screen = CustomerCartScreen(self.root, self.show_screen)
        



def main():
    """Create the Tk root window and start the UI loop."""
    root = tk.Tk()
    root.geometry("900x600")
    App(root)
    root.mainloop()

if __name__ == "__main__":
    main()
