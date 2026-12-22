# -*- coding: utf-8 -*-
"""Borderless splash screen shown while the database is prepared."""

import tkinter as tk
from tkinter import ttk

from .. import config as C
from .helpers import center_on_screen, draw_splash_banner


LOADING_TEXT = "පද්ධතිය පූරණය වෙමින් පවතී...\nLoading database..."


class SplashScreen(tk.Toplevel):
    """A borderless, centred Windows 7 style loading card."""

    def __init__(self, app):
        super(SplashScreen, self).__init__(app.root)
        self.app = app
        self.overrideredirect(True)
        self.configure(bg=C.HEADER)
        self._finished = False
        self.progress_var = tk.IntVar(master=self, value=0)
        self.status_var = tk.StringVar(master=self, value="ආරම්භ කරමින්... / Starting...")
        self._build()
        width, height = C.SPLASH_SIZE
        center_on_screen(self, width, height, y_offset=-15)
        self.lift()
        try:
            self.attributes("-topmost", True)
        except tk.TclError:
            pass
        self.after(100, self._grab_focus)

        # (percent, detail text, callback or None, delay before next step in ms)
        self._steps = [
            (10, "දත්ත ගබඩාව සම්බන්ධ කරමින්... / Connecting to database...",
             None, 260),
            (32, "වගු සහ ආදර්ශ දත්ත සූදානම් කරමින්... / Preparing tables & sample data...",
             self.app.initialize_database, 300),
            (60, "රෝහල් සහ නිල නිවාස ලැයිස්තුව පූරණය කරමින්... / Loading hospitals & residences...",
             None, 230),
            (84, "අතුරුමුහුණත සකසමින්... / Preparing interface...",
             None, 210),
            (100, "සූදානම්! / Ready!", None, 300),
        ]
        self._step_index = 0

    def _grab_focus(self):
        if not self._finished:
            try:
                self.focus_force()
            except tk.TclError:
                pass

    def _build(self):
        card = tk.Frame(self, bg=C.WHITE)
        card.pack(fill="both", expand=True, padx=5, pady=5)

        self.banner = tk.Canvas(card, height=160, bg=C.HEADER, highlightthickness=0)
        self.banner.pack(fill="x")
        draw_splash_banner(self.banner, C.SPLASH_SIZE[0] - 10, 160)

        tk.Label(
            card, text=C.APP_NAME_SI, font=C.F_SPLASH_TITLE, fg=C.HEADER,
            bg=C.WHITE, anchor="center",
        ).pack(fill="x", padx=18, pady=(13, 1))

        tk.Label(
            card, text=C.APP_NAME_EN, font=C.F_SPLASH_SUB, fg=C.TEXT,
            bg=C.WHITE, anchor="center",
        ).pack(fill="x", padx=18)

        # Small colour accent separating the titles from the progress area.
        accent_row = tk.Frame(card, bg=C.WHITE)
        accent_row.pack(pady=(8, 6))
        tk.Frame(accent_row, bg=C.ORANGE, height=4, width=42).pack(side="left", padx=2)
        tk.Frame(accent_row, bg=C.GREEN, height=4, width=42).pack(side="left", padx=2)
        tk.Frame(accent_row, bg=C.PRIMARY, height=4, width=42).pack(side="left", padx=2)

        tk.Label(
            card, text=LOADING_TEXT, font=C.F_BODY_BOLD, fg=C.TEXT,
            bg=C.WHITE, anchor="center", justify="center",
        ).pack(fill="x", padx=18, pady=(0, 5))

        self.progress = ttk.Progressbar(
            card, style="Splash.Horizontal.TProgressbar", mode="determinate",
            maximum=100, variable=self.progress_var, length=520,
        )
        self.progress.pack(fill="x", padx=44, pady=(1, 5))

        tk.Label(
            card, textvariable=self.status_var, font=C.F_TINY, fg=C.MUTED,
            bg=C.WHITE, anchor="center", justify="center", wraplength=580,
        ).pack(fill="x", padx=28)

        tk.Label(
            card, text="Version {} | Windows 7 Edition".format(C.VERSION),
            font=C.F_TINY, fg=C.SUBTLE, bg=C.WHITE, anchor="center",
        ).pack(side="bottom", fill="x", pady=(4, 9))

    def start(self):
        """Begin the timed loading sequence."""
        self.after(180, self._run_next_step)

    def _set_progress(self, percent, detail):
        self.progress_var.set(int(percent))
        self.status_var.set(detail)
        try:
            self.update_idletasks()
        except tk.TclError:
            pass

    def _run_next_step(self):
        if self._finished or not self.winfo_exists():
            return
        if self._step_index >= len(self._steps):
            self._finish()
            return
        percent, detail, action, delay = self._steps[self._step_index]
        self._step_index += 1
        self._set_progress(percent, detail)
        if action is not None:
            try:
                action()
            except Exception as exc:  # startup errors are shown to the user
                self._fail(exc)
                return
        self.after(delay, self._run_next_step)

    def _finish(self):
        if self._finished:
            return
        self._finished = True
        try:
            self.attributes("-topmost", False)
        except tk.TclError:
            pass
        self.destroy()
        self.app.finish_splash()

    def _fail(self, exc):
        if self._finished:
            return
        self._finished = True
        self.status_var.set("ආරම්භ කිරීමේ දෝෂයක් / Startup error")
        try:
            self.attributes("-topmost", False)
        except tk.TclError:
            pass
        self.destroy()
        self.app.fail_startup(exc)
