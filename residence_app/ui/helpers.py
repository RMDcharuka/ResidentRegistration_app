# -*- coding: utf-8 -*-
"""Reusable Tkinter widgets and drawing helpers (standard library only)."""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from .. import config as C


# -- window placement --------------------------------------------------------
def clamped_size(win, desired_w, desired_h, margin_w=50, margin_h=95):
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    width = min(desired_w, max(640, sw - margin_w))
    height = min(desired_h, max(520, sh - margin_h))
    return int(width), int(height)


def center_on_screen(win, width, height, y_offset=-10):
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    x = max(0, (sw - width) // 2)
    y = max(0, (sh - height) // 2 + y_offset)
    win.geometry("{}x{}+{}+{}".format(width, height, x, y))


def center_over_parent(dialog, parent, width, height):
    """Center a dialog over its parent while keeping it on the screen."""
    sw = dialog.winfo_screenwidth()
    sh = dialog.winfo_screenheight()
    x = (sw - width) // 2
    y = (sh - height) // 2 - 10
    try:
        parent.update_idletasks()
        if parent.winfo_viewable() and parent.winfo_width() > 50:
            px = parent.winfo_rootx()
            py = parent.winfo_rooty()
            pw = parent.winfo_width()
            ph = parent.winfo_height()
            x = px + (pw - width) // 2
            y = py + (ph - height) // 2
    except tk.TclError:
        pass
    x = max(0, min(x, sw - width))
    y = max(0, min(y, max(0, sh - height - 45)))
    dialog.geometry("{}x{}+{}+{}".format(width, height, x, y))


# -- standard controls -------------------------------------------------------
def make_button(parent, text, command, bg, active_bg, fg=C.WHITE,
                font=None, padx=16, pady=9, **kwargs):
    """Create a classic sharp-bordered, high-contrast coloured button."""
    # Fonts are resolved inside the helper (not as default arguments) so the
    # start-up font selection in config.apply_font_family is picked up.
    options = dict(
        text=text, command=command, bg=bg, fg=fg,
        activebackground=active_bg, activeforeground=fg,
        disabledforeground="#EDF2F7", font=font or C.F_BUTTON,
        relief="solid", bd=1,
        highlightthickness=0, cursor="hand2", padx=padx, pady=pady,
        takefocus=True,
    )
    options.update(kwargs)
    button = tk.Button(parent, **options)

    def on_enter(_event):
        if str(button.cget("state")) != "disabled":
            button.configure(bg=active_bg)

    def on_leave(_event):
        if str(button.cget("state")) != "disabled":
            button.configure(bg=bg)

    button.bind("<Enter>", on_enter)
    button.bind("<Leave>", on_leave)
    return button


def make_entry(parent, textvariable, width=20, readonly=False, justify="left",
               font=None, **kwargs):
    options = dict(
        textvariable=textvariable, width=width, font=font or C.F_BODY,
        relief="solid",
        bd=1, highlightthickness=1, highlightbackground=C.FIELD_BORDER,
        highlightcolor=C.PRIMARY, bg=C.WHITE, fg=C.TEXT,
        insertbackground=C.TEXT, justify=justify, disabledbackground=C.DISABLED_BG,
        disabledforeground=C.MUTED, readonlybackground=C.DISABLED_BG if readonly else C.WHITE,
        selectbackground=C.PRIMARY, selectforeground=C.WHITE,
    )
    options.update(kwargs)
    entry = tk.Entry(parent, **options)
    if readonly:
        entry.configure(state="readonly")
    return entry


def make_combobox(parent, textvariable, values, readonly=True, width=20,
                  font=None, **kwargs):
    options = dict(
        textvariable=textvariable, values=tuple(values), width=width,
        font=font or C.F_BODY, style="App.TCombobox", height=14,
        state="readonly" if readonly else "normal",
    )
    options.update(kwargs)
    return ttk.Combobox(parent, **options)


def make_money_field(parent, textvariable, bg=C.WHITE, width=14, font=None):
    """Return ``(frame, entry)`` for an amount with a fixed ``Rs.`` prefix."""
    font = font or C.F_BODY
    frame = tk.Frame(
        parent, bg=C.WHITE, highlightbackground=C.FIELD_BORDER,
        highlightcolor=C.PRIMARY, highlightthickness=1, bd=0,
    )
    prefix = tk.Label(
        frame, text="Rs.", font=C.F_BODY_BOLD, fg=C.TEXT, bg="#EDF2F7",
        padx=8, pady=4,
    )
    prefix.pack(side="left", fill="y")
    entry = tk.Entry(
        frame, textvariable=textvariable, width=width, font=font, relief="flat",
        bd=0, highlightthickness=0, bg=C.WHITE, fg=C.TEXT, insertbackground=C.TEXT,
        selectbackground=C.PRIMARY, selectforeground=C.WHITE, justify="right",
    )
    entry.pack(side="left", fill="x", expand=True, padx=(5, 5), pady=4)

    def on_focus_in(_event):
        frame.configure(highlightbackground=C.PRIMARY, highlightcolor=C.PRIMARY)

    def on_focus_out(_event):
        frame.configure(highlightbackground=C.FIELD_BORDER)

    entry.bind("<FocusIn>", on_focus_in, add="+")
    entry.bind("<FocusOut>", on_focus_out, add="+")
    return frame, entry


def make_field_label(parent, si, en, bg=C.WHITE, si_font=None,
                     en_font=None, si_fg=C.TEXT, en_fg=C.MUTED,
                     wraplength=None, anchor="w"):
    """Return a two-line label: Sinhala (bold) above English (smaller)."""
    si_font = si_font or C.F_SMALL_BOLD
    en_font = en_font or C.F_TINY
    frame = tk.Frame(parent, bg=bg)
    wrap = wraplength or 0
    si_label = tk.Label(
        frame, text=si, font=si_font, fg=si_fg, bg=bg, anchor=anchor,
        justify="left", wraplength=wrap,
    )
    si_label.pack(anchor=anchor, fill="x" if wrap else "none")
    en_label = tk.Label(
        frame, text=en, font=en_font, fg=en_fg, bg=bg, anchor=anchor,
        justify="left", wraplength=wrap,
    )
    en_label.pack(anchor=anchor, fill="x" if wrap else "none")
    frame.si_label = si_label
    frame.en_label = en_label
    return frame


def style_treeview_heading_font(style, size=10):
    """Small helper kept for readability when tuning heading fonts."""
    style.configure("App.Treeview.Heading", font=C.font_spec(size, "bold"))


def wire_combobox_mousewheel(combo):
    """Make the mouse wheel change selection only while the list is open."""
    # Tk on Windows handles the dropdown natively; this hook intentionally
    # does nothing so a closed combobox never changes hospital accidentally.
    return combo


# -- ttk styles ---------------------------------------------------------------
def configure_styles(root):
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        "App.TCombobox",
        fieldbackground=C.WHITE, background=C.WHITE, foreground=C.TEXT,
        arrowcolor=C.HEADER, bordercolor=C.FIELD_BORDER, lightcolor=C.WHITE,
        darkcolor=C.WHITE, padding=(6, 5), relief="solid", borderwidth=1,
        selectbackground=C.WHITE, selectforeground=C.TEXT,
    )
    style.map(
        "App.TCombobox",
        fieldbackground=[("readonly", C.WHITE), ("disabled", C.DISABLED_BG)],
        foreground=[("readonly", C.TEXT), ("disabled", C.SUBTLE)],
        selectbackground=[("readonly", C.WHITE), ("focus", C.WHITE)],
        selectforeground=[("readonly", C.TEXT), ("focus", C.TEXT)],
        background=[("active", "#F7FAFC"), ("readonly", C.WHITE)],
        arrowcolor=[("disabled", C.SUBTLE), ("active", C.PRIMARY)],
    )

    style.configure(
        "Search.Treeview",
        background=C.WHITE, fieldbackground=C.WHITE, foreground=C.TEXT,
        rowheight=34, font=C.F_BODY, borderwidth=0, relief="flat",
    )
    style.map(
        "Search.Treeview",
        background=[("selected", C.PRIMARY)],
        foreground=[("selected", C.WHITE)],
    )
    style.configure(
        "Search.Treeview.Heading",
        background=C.HEADER, foreground=C.WHITE, font=C.F_SMALL_BOLD,
        relief="flat", padding=(6, 9), borderwidth=1,
    )
    style.map(
        "Search.Treeview.Heading",
        background=[("active", C.HEADER_ACTIVE)],
        foreground=[("active", C.WHITE)],
    )

    style.configure(
        "Overview.Treeview",
        background=C.WHITE, fieldbackground=C.WHITE, foreground=C.TEXT,
        rowheight=27, font=C.F_SMALL, borderwidth=0, relief="flat",
    )
    style.map(
        "Overview.Treeview",
        background=[("selected", C.PRIMARY)],
        foreground=[("selected", C.WHITE)],
    )
    style.configure(
        "Overview.Treeview.Heading",
        background=C.HEADER, foreground=C.WHITE, font=C.F_SMALL_BOLD,
        relief="flat", padding=(5, 6), borderwidth=1,
    )
    style.map(
        "Overview.Treeview.Heading",
        background=[("active", C.HEADER_ACTIVE)],
        foreground=[("active", C.WHITE)],
    )

    style.configure(
        "History.Treeview",
        background=C.WHITE, fieldbackground=C.WHITE, foreground=C.TEXT,
        rowheight=31, font=C.F_TINY, borderwidth=0, relief="flat",
    )
    style.map(
        "History.Treeview",
        background=[("selected", C.PRIMARY)],
        foreground=[("selected", C.WHITE)],
    )
    style.configure(
        "History.Treeview.Heading",
        background=C.HEADER, foreground=C.WHITE, font=C.F_TINY_BOLD,
        relief="flat", padding=(4, 7), borderwidth=1,
    )
    style.map(
        "History.Treeview.Heading",
        background=[("active", C.HEADER_ACTIVE)],
        foreground=[("active", C.WHITE)],
    )

    style.configure(
        "Splash.Horizontal.TProgressbar",
        troughcolor="#E2E8F0", background=C.GREEN, lightcolor=C.GREEN_LIGHT,
        darkcolor=C.GREEN, bordercolor=C.BORDER, thickness=22,
    )
    style.configure(
        "App.Vertical.TScrollbar",
        background="#CBD5E0", troughcolor="#EDF2F7", bordercolor="#EDF2F7",
        arrowcolor=C.HEADER, relief="flat",
    )
    style.configure(
        "App.Horizontal.TScrollbar",
        background="#CBD5E0", troughcolor="#EDF2F7", bordercolor="#EDF2F7",
        arrowcolor=C.HEADER, relief="flat",
    )

    # Dropdown list font and colours (classic Tk listbox inside ttk.Combobox).
    root.option_add("*TCombobox*Listbox.font", C.F_BODY)
    root.option_add("*TCombobox*Listbox.background", C.WHITE)
    root.option_add("*TCombobox*Listbox.foreground", C.TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", C.HEADER)
    root.option_add("*TCombobox*Listbox.selectForeground", C.WHITE)
    return style


# -- app icon and drawings ----------------------------------------------------
def make_app_icon(master):
    """Build a small 32x32 icon without external image files."""
    icon = tk.PhotoImage(master=master, width=32, height=32)
    icon.put(C.HEADER, to=(0, 0, 32, 32))
    icon.put(C.GREEN_LIGHT, to=(0, 29, 32, 32))
    # Roof (pixel triangle)
    icon.put(C.ORANGE, to=(15, 4, 17, 6))
    icon.put(C.ORANGE, to=(13, 6, 19, 8))
    icon.put(C.ORANGE, to=(11, 8, 21, 10))
    icon.put(C.ORANGE, to=(9, 10, 23, 12))
    icon.put(C.ORANGE, to=(7, 12, 25, 14))
    # Body
    icon.put(C.WHITE, to=(8, 14, 24, 27))
    # Red cross
    icon.put(C.RED_LIGHT, to=(14, 16, 18, 25))
    icon.put(C.RED_LIGHT, to=(11, 19, 21, 22))
    # Windows / door
    icon.put(C.PRIMARY, to=(10, 16, 12, 18))
    icon.put(C.PRIMARY, to=(20, 16, 22, 18))
    icon.put(C.HEADER, to=(15, 24, 17, 27))
    return icon


def _rounded_scale(value, scale):
    return value * scale


def draw_logo(canvas, size, bg=C.HEADER):
    """Compact house-and-hospital emblem for header bars."""
    canvas.configure(bg=bg, highlightthickness=0, width=size, height=size)
    s = size / 64.0
    canvas.create_oval(2 * s, 2 * s, 62 * s, 62 * s, fill=C.HEADER_DARK,
                       outline=C.GREEN_LIGHT, width=max(1, int(2 * s)))
    # Hospital wing
    canvas.create_rectangle(14 * s, 30 * s, 31 * s, 48 * s, fill="#DCE9F7", outline="")
    canvas.create_rectangle(13 * s, 26 * s, 31 * s, 30 * s, fill="#FFFFFF", outline="")
    # House body
    canvas.create_rectangle(30 * s, 30 * s, 51 * s, 48 * s, fill="#FFFFFF", outline="")
    # House roof
    canvas.create_polygon(28 * s, 33 * s, 40.5 * s, 17 * s, 53 * s, 33 * s,
                          fill=C.ORANGE, outline=C.ORANGE_ACTIVE)
    # Windows
    canvas.create_rectangle(34 * s, 35 * s, 39 * s, 40 * s, fill="#BEE3F8", outline=C.PRIMARY)
    canvas.create_rectangle(43 * s, 35 * s, 48 * s, 40 * s, fill="#BEE3F8", outline=C.PRIMARY)
    # Door
    canvas.create_rectangle(38.5 * s, 41 * s, 43.5 * s, 48 * s, fill=C.HEADER, outline="")
    # Red cross on hospital wing
    canvas.create_rectangle(20.5 * s, 33 * s, 24.5 * s, 45 * s, fill=C.RED_LIGHT, outline="")
    canvas.create_rectangle(16.5 * s, 37 * s, 28.5 * s, 41 * s, fill=C.RED_LIGHT, outline="")
    # Ground accent
    canvas.create_rectangle(10 * s, 49 * s, 55 * s, 51.5 * s, fill=C.GREEN_LIGHT, outline="")


def draw_splash_banner(canvas, width, height, bg=C.HEADER):
    """Draw the house-and-hospital scene used on the splash card."""
    canvas.configure(bg=bg, highlightthickness=0, width=width, height=height)
    w, h = float(width), float(height)
    s = h / 160.0
    ground = h * 0.82

    # Soft decorative circles in the background.
    canvas.create_oval(w * 0.00, -h * 0.55, w * 0.30, h * 0.85,
                       fill="#1B5295", outline="")
    canvas.create_oval(w * 0.76, -h * 0.25, w * 1.06, h * 1.05,
                       fill="#1B5295", outline="")
    canvas.create_oval(w * 0.44, h * 0.02, w * 0.60, h * 0.26,
                       fill="#1D569B", outline="")

    # Ground band and green accent line.
    canvas.create_rectangle(0, ground, w, h, fill=C.HEADER_DARK, outline="")
    canvas.create_rectangle(0, ground - 2 * s, w, ground + 1.5 * s,
                            fill=C.GREEN_LIGHT, outline="")

    # ---- Hospital (left) ----
    cx = w * 0.285
    # Side wings
    canvas.create_rectangle(cx - 92 * s, ground - 58 * s, cx - 34 * s, ground,
                            fill="#DCE9F7", outline="#B8D3EE", width=max(1, int(1 * s)))
    canvas.create_rectangle(cx + 34 * s, ground - 58 * s, cx + 92 * s, ground,
                            fill="#DCE9F7", outline="#B8D3EE", width=max(1, int(1 * s)))
    # Wing windows
    for side in (-1, 1):
        for col in range(2):
            wx = cx + side * (56 + col * 22) * s
            for row in range(2):
                wy = ground - (44 - row * 18) * s
                canvas.create_rectangle(wx - 7 * s, wy - 6 * s, wx + 7 * s, wy + 6 * s,
                                        fill=C.PRIMARY, outline="#63B3ED")
    # Central tower
    canvas.create_rectangle(cx - 36 * s, ground - 98 * s, cx + 36 * s, ground,
                            fill="#FFFFFF", outline="#CBD5E0", width=max(1, int(1 * s)))
    canvas.create_rectangle(cx - 41 * s, ground - 104 * s, cx + 41 * s, ground - 96 * s,
                            fill="#EDF2F7", outline="#CBD5E0")
    # Red cross
    canvas.create_rectangle(cx - 7 * s, ground - 90 * s, cx + 7 * s, ground - 58 * s,
                            fill=C.RED_LIGHT, outline="")
    canvas.create_rectangle(cx - 19 * s, ground - 81 * s, cx + 19 * s, ground - 67 * s,
                            fill=C.RED_LIGHT, outline="")
    # Entrance
    canvas.create_rectangle(cx - 14 * s, ground - 32 * s, cx + 14 * s, ground,
                            fill=C.HEADER, outline="")
    canvas.create_rectangle(cx - 14 * s, ground - 32 * s, cx + 14 * s, ground - 29 * s,
                            fill=C.GREEN_LIGHT, outline="")

    # ---- House (right) ----
    hx = w * 0.715
    body_top = ground - 66 * s
    # Chimney (behind roof)
    canvas.create_rectangle(hx + 34 * s, ground - 118 * s, hx + 52 * s, ground - 82 * s,
                            fill="#B86B12", outline="")
    # Body
    canvas.create_rectangle(hx - 64 * s, body_top, hx + 64 * s, ground,
                            fill="#FFF8E7", outline="#E2D3B5", width=max(1, int(1 * s)))
    # Roof
    canvas.create_polygon(hx - 82 * s, body_top + 4 * s, hx, ground - 124 * s,
                          hx + 82 * s, body_top + 4 * s, fill=C.ORANGE,
                          outline=C.ORANGE_ACTIVE, width=max(1, int(1 * s)))
    # Attic window
    canvas.create_oval(hx - 9 * s, ground - 88 * s, hx + 9 * s, ground - 70 * s,
                       fill=C.HEADER, outline=C.WHITE, width=max(1, int(1 * s)))
    # Windows
    for wx in (hx - 47 * s, hx + 32 * s):
        canvas.create_rectangle(wx, ground - 50 * s, wx + 16 * s, ground - 34 * s,
                                fill="#BEE3F8", outline=C.PRIMARY, width=max(1, int(1.5 * s)))
        canvas.create_line(wx + 8 * s, ground - 50 * s, wx + 8 * s, ground - 34 * s,
                           fill=C.WHITE, width=max(1, int(1 * s)))
        canvas.create_line(wx, ground - 42 * s, wx + 16 * s, ground - 42 * s,
                           fill=C.WHITE, width=max(1, int(1 * s)))
    # Door
    canvas.create_rectangle(hx - 15 * s, ground - 42 * s, hx + 15 * s, ground,
                            fill=C.PRIMARY, outline=C.HEADER, width=max(1, int(1 * s)))
    canvas.create_oval(hx + 7 * s, ground - 23 * s, hx + 11 * s, ground - 19 * s,
                       fill=C.GREEN_LIGHT, outline="")
    # Bush
    canvas.create_oval(hx + 68 * s, ground - 22 * s, hx + 98 * s, ground + 4 * s,
                       fill=C.GREEN, outline="")
    canvas.create_oval(hx + 85 * s, ground - 14 * s, hx + 108 * s, ground + 4 * s,
                       fill=C.GREEN_LIGHT, outline="")

    # ---- Tree and pathway details between the buildings ----
    tx = w * 0.50
    canvas.create_rectangle(tx - 4 * s, ground - 34 * s, tx + 4 * s, ground,
                            fill="#8A5A2B", outline="")
    canvas.create_oval(tx - 26 * s, ground - 76 * s, tx + 26 * s, ground - 28 * s,
                       fill=C.GREEN, outline="")
    canvas.create_oval(tx - 35 * s, ground - 58 * s, tx - 3 * s, ground - 26 * s,
                       fill=C.GREEN_LIGHT, outline="")
    canvas.create_oval(tx - 4 * s, ground - 68 * s, tx + 33 * s, ground - 31 * s,
                       fill="#48BB78", outline="")
    # Small flowers / stones at base
    for fx, color in ((w * 0.39, C.YELLOW), (w * 0.61, C.YELLOW), (w * 0.42, "#FFFFFF")):
        canvas.create_oval(fx - 2.5 * s, ground - 8 * s, fx + 2.5 * s, ground - 3 * s,
                           fill=color, outline="")
