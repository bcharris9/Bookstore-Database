"""Factory helpers for commonly styled Tkinter buttons."""

import tkinter as tk

def make_button(parent, text, command, bg="black", fg="black"):
    """Create a Button with consistent padding and colors."""
    return tk.Button(parent, text=text, command=command, bg=bg, fg=fg, padx=10, pady=5)
