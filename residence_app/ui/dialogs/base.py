# -*- coding: utf-8 -*-
"""Shared modal dialog base class and header builder."""

import tkinter as tk

from ... import config as C
from ..helpers import center_over_parent, clamped_size, draw_logo


class BaseDialog(tk.Toplevel):
    """A modal, centred Toplevel with Escape-to-cancel support."""

    def __init__(self, app, title, desired_size, resizable=False, min_size=None):
        super(BaseDialog, self).__init__(app.root)
        self.app = app
        self.withdraw()
        self.title(title)
        self.configure(bg=C.BG)
        self.transient(app.root)
        self.desired_size = desired_size
        self._dialog_size = clamped_size(self, desired_size[0], desired_size[1])
        if resizable:
            self.resizable(True, True)
            base_w, base_h = min_size or (900, 560)
            self.minsize(min(base_w, self._dialog_size[0]),
                         min(base_h, self._dialog_size[1]))
        else:
            self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", self._on_escape)

    def _on_escape(self, _event=None):
        self.close()

    def initial_focus(self):
        """Subclasses may return a widget to focus after the dialog appears."""
        return None

    def show_dialog(self):
        width, height = self._dialog_size
        center_over_parent(self, self.app.root, width, height)
        try:
            self.deiconify()
            self.lift()
        except tk.TclError:
            return
        self.update_idletasks()
        try:
            self.grab_set()
        except tk.TclError:
            pass
        self.after(50, self._safe_focus)

    def _safe_focus(self):
        if not self.winfo_exists():
            return
        try:
            self.focus_force()
        except tk.TclError:
            pass
        widget = self.initial_focus()
        if widget is not None:
            try:
                widget.focus_set()
            except tk.TclError:
                pass

    def close(self):
        try:
            self.grab_release()
        except tk.TclError:
            pass
        try:
            self.destroy()
        except tk.TclError:
            pass
        self.app.dialog_closed(self)


def build_dialog_header(parent, title_si, title_en=None, height=84):
    """Dark blue modal header with the small house/hospital emblem."""
    header = tk.Frame(parent, bg=C.HEADER, height=height)
    header.pack(fill="x")
    header.pack_propagate(False)

    logo = tk.Canvas(header, width=42, height=42, bg=C.HEADER, highlightthickness=0)
    logo.pack(side="left", padx=(16, 10), pady=max(4, (height - 42) // 2))
    draw_logo(logo, 42, bg=C.HEADER)

    titles = tk.Frame(header, bg=C.HEADER)
    titles.pack(side="left", fill="y", pady=(7 if title_en else 0))
    if title_en:
        tk.Label(
            titles, text=title_si, font=C.font_spec(16, "bold"), fg=C.WHITE,
            bg=C.HEADER, anchor="w",
        ).pack(anchor="w")
        tk.Label(
            titles, text=title_en, font=C.F_TINY_BOLD, fg="#DCE9F7",
            bg=C.HEADER, anchor="w",
        ).pack(anchor="w")
    else:
        tk.Label(
            titles, text=title_si, font=C.font_spec(16, "bold"), fg=C.WHITE,
            bg=C.HEADER, anchor="w",
        ).pack(anchor="w", pady=(0, 0))
        titles.pack_configure(pady=0)
    tk.Frame(parent, bg=C.GREEN_LIGHT, height=4).pack(fill="x")
    return header
