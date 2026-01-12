"""Simple labeled entry helper."""

import tkinter as tk

def labeled_entry(parent, label_text, show=None):
    """Return a frame containing a label + entry widget."""
    frame = tk.Frame(parent)

    label = tk.Label(frame, text=label_text)
    label.pack(side="left", padx=5)

    entry = tk.Entry(frame, show=show)
    entry.pack(side="left", padx=5)

    return frame, entry
