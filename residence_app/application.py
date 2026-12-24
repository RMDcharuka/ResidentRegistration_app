# -*- coding: utf-8 -*-
"""Application controller: screens, menus, dialogs and live refresh wiring."""

import logging
import sqlite3
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox

from . import config as C
from . import reports as reports_module
from .database import Database, ValidationError
from .ui.dialogs.add_residence import AddResidenceDialog
from .ui.dialogs.edit_residence import EditResidenceDialog
from .ui.dialogs.officer_form import OfficerFormDialog
from .ui.screens import MainMenuScreen, SearchScreen
from .ui.splash import SplashScreen
from .ui.helpers import (
    center_on_screen,
    clamped_size,
    configure_styles,
    make_app_icon,
)


class ResidenceApp(object):
    """Owns the root window, database handle and navigation between screens."""

    def __init__(self, root, db_path, reports_dir, logger=None):
        self.root = root
        self.db_path = db_path
        self.reports_dir = reports_dir
        self.logger = logger or logging.getLogger("residence_app")
        self.db = None
        self.splash = None
        self.main_frame = None
        self.search_screen = None
        self.active_dialog = None
        self.last_hospital = None
        self._closing = False
        self._started = False

        self.root.withdraw()
        # Pick Iskoola Pota whenever it is installed (always on Windows; on
        # other systems when the user installed it), otherwise the best
        # available Sinhala fallback.  This must run before any style, menu
        # or widget is created so every font picks up the choice.
        try:
            family = C.apply_font_family(available=tkfont.families(self.root))
        except Exception:
            family = C.FONT_FAMILY
        self.logger.info("UI font family: %s", family)

        self.root.configure(bg=C.BG)
        self.root.title("{} | {}".format(C.APP_NAME_SI, C.APP_NAME_EN))
        self.root.protocol("WM_DELETE_WINDOW", self.confirm_exit)

        configure_styles(self.root)
        try:
            self._icon = make_app_icon(self.root)
            self.root.iconphoto(True, self._icon)
        except tk.TclError:
            self._icon = None

        width, height = clamped_size(self.root, C.MAIN_SIZE[0], C.MAIN_SIZE[1])
        center_on_screen(self.root, width, height, y_offset=-10)
        self.root.minsize(min(960, width), min(610, height))

        self._build_menubar()
        self._bind_shortcuts()

    # -- startup -------------------------------------------------------------
    def start(self):
        """Show the borderless splash and begin the timed loading sequence."""
        if self._started:
            return
        self._started = True
        self.splash = SplashScreen(self)
        self.splash.start()

    def initialize_database(self):
        """Open the SQLite database and create/seed it on first run."""
        if self.db is None:
            self.db = Database(self.db_path)
            self.logger.info("Database ready at %s", self.db.path)

    def finish_splash(self):
        self.splash = None
        if self._closing:
            return
        self.show_main_menu()
        try:
            self.root.deiconify()
            self.root.lift()
            self.root.update_idletasks()
        except tk.TclError:
            pass

    def fail_startup(self, exc):
        self.logger.exception("Startup failed", exc_info=exc)
        messagebox.showerror(
            "ආරම්භ කිරීමේ දෝෂය / Startup Error",
            "පද්ධතිය ආරම්භ කිරීමේදී දෝෂයක් සිදුවිය.\n"
            "The application could not start.\n\n"
            "දත්ත ගබඩාව: {}\n{}\n\n"
            "ආදර්ශ දත්ත ගබඩාව සාදා ගැනීමට ෆෝල්ඩරයට ලිවීමේ අවසර තිබිය යුතුය.\n"
            "The folder must be writable to create the database.\n\n"
            "විස්තර: {}\nDetails: {}\n\n"
            "විස්තර residence_app.log ගොනුවේ සටහන් කර ඇත.\n"
            "Details were written to residence_app.log.".format(
                self.db_path, C.APP_NAME_SI, type(exc).__name__, exc,
            ),
            parent=self.root,
        )
        self.close_application()

    def close_application(self):
        if self._closing:
            return
        self._closing = True
        try:
            if self.splash is not None and self.splash.winfo_exists():
                self.splash.destroy()
        except tk.TclError:
            pass
        if self.db is not None:
            self.db.close()
            self.db = None
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    # -- menu bar / shortcuts ------------------------------------------------
    def _build_menubar(self):
        menu_opts = dict(
            tearoff=0, font=C.F_MENU, bg=C.WHITE, fg=C.TEXT,
            activebackground=C.LIGHT_BLUE_BG, activeforeground=C.TEXT,
            disabledforeground=C.SUBTLE,
        )
        menubar = tk.Menu(self.root, tearoff=0, font=C.F_MENU, bg=C.WHITE, fg=C.TEXT,
                          activebackground=C.LIGHT_BLUE_BG, activeforeground=C.TEXT)

        file_menu = tk.Menu(menubar, **menu_opts)
        file_menu.add_command(
            label="සොයන්න සහ තත්ත්වය / Search & Status",
            command=self._menu_search, accelerator="Ctrl+F",
        )
        file_menu.add_command(
            label="නව නිවාස දත්ත / Add New Residence",
            command=self._menu_add_residence, accelerator="Ctrl+N",
        )
        file_menu.add_command(
            label="නිලධාරීන් ඇතුළත් කිරීම / Add User / Officer",
            command=self._menu_add_officer, accelerator="Ctrl+O",
        )
        file_menu.add_command(
            label="සියලු නිල නිවාස මුද්‍රණය / Print All Residences",
            command=lambda: self.print_all_residences(parent=self.root),
        )
        file_menu.add_separator()
        file_menu.add_command(
            label="පිටවීම / Exit", command=self.confirm_exit,
        )
        menubar.add_cascade(label="ගොනුව / File", menu=file_menu)

        tools_menu = tk.Menu(menubar, **menu_opts)
        tools_menu.add_command(
            label="සාරාංශය යාවත්කාලීන කරන්න / Refresh Summary",
            command=self._menu_refresh, accelerator="Ctrl+R",
        )
        tools_menu.add_command(
            label="දත්ත ගබඩා ස්ථානය / Database Location",
            command=self.show_database_location,
        )
        menubar.add_cascade(label="මෙවලම් / Tools", menu=tools_menu)

        help_menu = tk.Menu(menubar, **menu_opts)
        help_menu.add_command(
            label="භාවිත මාර්ගෝපදේශය / User Guide", command=self.show_user_guide,
        )
        help_menu.add_command(
            label="පද්ධතිය පිළිබඳව / About", command=self.show_about,
        )
        menubar.add_cascade(label="උපකාර / Help", menu=help_menu)

        self.menubar = menubar
        self.root.configure(menu=menubar)

    def _bind_shortcuts(self):
        self.root.bind("<Control-f>", self._on_ctrl_f)
        self.root.bind("<Control-n>", self._on_ctrl_n)
        self.root.bind("<Control-o>", self._on_ctrl_o)
        self.root.bind("<Control-r>", self._on_ctrl_r)

    def _on_ctrl_f(self, _event=None):
        self._menu_search()
        return "break"

    def _on_ctrl_n(self, _event=None):
        self._menu_add_residence()
        return "break"

    def _on_ctrl_o(self, _event=None):
        self._menu_add_officer()
        return "break"

    def _on_ctrl_r(self, _event=None):
        self._menu_refresh()
        return "break"

    def _menu_search(self):
        if self._dialog_open():
            return
        self.show_search(self._current_hospital())

    def _menu_add_residence(self):
        if self._dialog_open():
            return
        self.open_add_residence(
            initial_hospital=self._current_hospital(), on_saved=self._menu_after_save,
        )

    def _menu_add_officer(self):
        if self._dialog_open():
            return
        self.open_officer_form(
            initial_hospital=self._current_hospital(), on_saved=self._menu_after_save,
        )

    def _menu_refresh(self):
        if self.db is not None:
            self.notify_data_changed()

    def _menu_after_save(self, record):
        self.last_hospital = record["hospital"]
        if self.search_screen is not None and self.search_screen.winfo_exists():
            self.search_screen._after_add(record)

    # -- screen navigation ---------------------------------------------------
    def _destroy_screens(self):
        for attr in ("main_frame", "search_screen"):
            frame = getattr(self, attr)
            if frame is not None:
                try:
                    frame.destroy()
                except tk.TclError:
                    pass
                setattr(self, attr, None)

    def show_main_menu(self):
        if self._dialog_open():
            return
        self._destroy_screens()
        self.main_frame = MainMenuScreen(self)
        self.main_frame.pack(fill="both", expand=True)
        try:
            self.root.title("{} | {}".format(C.APP_NAME_SI, C.APP_NAME_EN))
        except tk.TclError:
            pass
        return self.main_frame

    def show_search(self, hospital=None):
        if self._dialog_open():
            return None
        if self.db is None:
            return None
        self._destroy_screens()
        self.search_screen = SearchScreen(self, initial_hospital=hospital)
        self.search_screen.pack(fill="both", expand=True)
        try:
            self.root.title(
                "සොයන්න සහ තත්ත්වය / Search & Status | {}".format(C.APP_NAME_EN)
            )
        except tk.TclError:
            pass
        return self.search_screen

    def _current_hospital(self):
        if self.search_screen is not None and self.search_screen.winfo_exists():
            value = self.search_screen.hospital_var.get().strip()
            if value:
                return value
        return self.last_hospital

    # -- dialogs -------------------------------------------------------------
    def _dialog_open(self):
        dialog = self.active_dialog
        if dialog is not None:
            try:
                if dialog.winfo_exists():
                    dialog.deiconify()
                    dialog.lift()
                    try:
                        dialog.focus_force()
                    except tk.TclError:
                        pass
                    return True
            except tk.TclError:
                pass
            self.active_dialog = None
        return False

    def open_add_residence(self, initial_hospital=None, on_saved=None, parent=None):
        if self._dialog_open():
            return self.active_dialog
        dialog = AddResidenceDialog(
            self, initial_hospital=initial_hospital, on_saved=on_saved,
        )
        self.active_dialog = dialog
        return dialog

    def open_officer_form(self, initial_hospital=None, on_saved=None):
        if self._dialog_open():
            return self.active_dialog
        dialog = OfficerFormDialog(
            self, initial_hospital=initial_hospital, on_saved=on_saved,
        )
        self.active_dialog = dialog
        return dialog

    def open_edit_residence(self, residence_id, on_saved=None):
        if self._dialog_open():
            return self.active_dialog
        record = self.db.get_residence(residence_id) if self.db is not None else None
        if record is None:
            messagebox.showwarning(
                "නිල නිවාසය හමු නොවීය / Residence Not Found",
                "තෝරාගත් නිල නිවාසය දැන් තිබිය නොහැක.\n"
                "The selected residence is no longer available.",
                parent=self.root,
            )
            self.notify_data_changed()
            return None
        try:
            dialog = EditResidenceDialog(self, residence_id, on_saved=on_saved)
        except ValidationError as exc:
            messagebox.showwarning(
                "නිල නිවාසය හමු නොවීය / Residence Not Found", str(exc),
                parent=self.root,
            )
            self.notify_data_changed()
            return None
        self.active_dialog = dialog
        return dialog

    def dialog_closed(self, dialog):
        if self.active_dialog is dialog:
            self.active_dialog = None
        if self._closing:
            return
        # Keep keyboard focus inside the underlying screen after a dialog closes.
        try:
            self.root.after(30, self._restore_screen_focus)
        except tk.TclError:
            pass

    def _restore_screen_focus(self):
        if self._closing or self._dialog_open():
            return
        try:
            if self.search_screen is not None and self.search_screen.winfo_exists():
                self.search_screen.tree.focus_set()
            elif self.main_frame is not None and self.main_frame.winfo_exists():
                self.main_frame.search_button.focus_set()
        except tk.TclError:
            pass

    def notify_data_changed(self):
        """Refresh every live screen after a database write."""
        if self.db is None:
            return
        if self.main_frame is not None:
            try:
                if self.main_frame.winfo_exists():
                    self.main_frame.refresh_summary()
            except tk.TclError:
                pass
        if self.search_screen is not None:
            try:
                if self.search_screen.winfo_exists():
                    self.search_screen.refresh()
            except tk.TclError:
                pass

    def print_all_residences(self, parent=None):
        """Generate the all-residences overview report and open it to print."""
        if self.db is None:
            return None
        target = parent or self.root
        try:
            records = self.db.list_all_residences()
            counts = self.db.get_counts()
            path = reports_module.write_overview_report(
                self.reports_dir, records, counts=counts,
            )
            opened = reports_module.open_report_in_browser(path)
        except Exception as exc:
            self.handle_exception(target, exc, "print all residences overview")
            return None
        if not opened:
            messagebox.showwarning(
                "මුද්‍රණ වාර්තාව / Print Report",
                "වාර්තාව සුරකින ලදී, නමුත් බ්‍රව්සරය ස්වයංක්‍රීයව විවෘත කළ නොහැක.\n"
                "The report was saved, but the browser could not be opened automatically.\n\n"
                "{}".format(path),
                parent=target,
            )
        return path

    # -- exit and error dialogs ---------------------------------------------
    def confirm_exit(self):
        if self._closing:
            return
        parent = self.active_dialog if self._dialog_open() else self.root
        confirmed = messagebox.askyesno(
            "පිටවීම / Exit",
            "ඔබට පද්ධතියෙන් ඉවත් වීමට අවශ්‍යද?\nDo you really want to exit?",
            icon="question", parent=parent,
        )
        if confirmed:
            self.close_application()

    def handle_exception(self, parent, exc, action="complete the operation"):
        """Log an unexpected error and show a calm, bilingual message."""
        self.logger.exception("Unexpected error while trying to %s", action)
        target = parent
        try:
            if target is None or not target.winfo_exists():
                target = self.root
        except tk.TclError:
            target = self.root
        if isinstance(exc, sqlite3.Error):
            message = (
                "දත්ත ගබඩා දෝෂයක් සිදුවිය.\n"
                "A database error occurred.\n\n"
                "විස්තර: {}\nDetails: {}\n\n"
                "කරුණාකර නැවත උත්සාහ කරන්න. දෝෂය residence_app.log ගොනුවේ සටහන් කර ඇත.\n"
                "Please try again. The error was written to residence_app.log."
            ).format(type(exc).__name__, exc)
            title = "දත්ත ගබඩා දෝෂය / Database Error"
        else:
            message = (
                "අනපේක්ෂිත දෝෂයක් සිදුවිය.\n"
                "An unexpected error occurred.\n\n"
                "විස්තර: {}\nDetails: {}\n\n"
                "කරුණාකර නැවත උත්සාහ කරන්න. විස්තර residence_app.log ගොනුවේ ඇත.\n"
                "Please try again. Details were written to residence_app.log."
            ).format(type(exc).__name__, exc)
            title = "දෝෂය / Error"
        try:
            messagebox.showerror(title, message, parent=target)
        except tk.TclError:
            pass

    def show_database_location(self):
        parent = self.active_dialog if self._dialog_open() else self.root
        messagebox.showinfo(
            "දත්ත ගබඩා ස්ථානය / Database Location",
            "දත්ත ගබඩාව / Database:\n{}\n\nවාර්තා ෆෝල්ඩරය / Reports folder:\n{}".format(
                self.db_path, self.reports_dir,
            ),
            parent=parent,
        )

    def show_user_guide(self):
        parent = self.active_dialog if self._dialog_open() else self.root
        guide = (
            "1. සොයන්න සහ තත්ත්වය — රෝහල තෝරන්න. පුරප්පාඩු සහ පදිංචි ගණන සහ නිල නිවාස ලැයිස්තුව ස්වයංක්‍රීයව යාවත්කාලීන වේ.\n"
            "   Search & Status — choose a hospital; counts and the list update immediately.\n\n"
            "2. නව නිවාස දත්ත — රෝහල තෝරා නව නිල නිවාසයේ නම/අංකය සුරකින්න. එය පුරප්පාඩු ලෙස එක් වේ.\n"
            "   Add New Residence — pick a hospital, enter the residence name/number and save it as vacant.\n\n"
            "3. නිලධාරීන් ඇතුළත් කිරීම — සියලු තොරතුරු පුරවා සුරකින්න. දැනටමත් ඇති රෝහල/නිල නිවාස යුගලයක් නම් එය යාවත්කාලීන වේ.\n"
            "   Add User / Officer — fill all details and save. A matching hospital + residence pair is updated.\n\n"
            "4. සංස්කරණය — වගුවෙන් නිල නිවාසයක් තෝරා Edit ඔබන්න. 'නැත / No' තෝරා සුරකින විට පෙර නිලධාරියා ඉතිහාසයට එක් වේ.\n"
            "   Edit — select a residence, choose No to dispatch the officer, then save. The occupant is archived in history.\n\n"
            "5. ඉතිහාසය මුද්‍රණය — Edit තුළ Print History Report ඔබන්න. UTF-8 HTML වාර්තාව බ්‍රව්සරයේ විවෘත වී මුද්‍රණ කවුළුව පෙන්වයි.\n"
            "   Print History Report — opens a UTF-8 HTML report and the browser print dialog.\n\n"
            "6. සියලු නිල නිවාස — ප්‍රධාන මෙනුවේ දකුණු පසින් සියලු රෝහල්වල නිල නිවාස දැක ගත හැක. 'සියල්ල මුද්‍රණය / Print All' ඔබා සියලු වගු එකවර මුද්‍රණය කරන්න.\n"
            "   All Residences — see every hospital on the main menu; click Print All to print all tables at once.\n\n"
            "කෙටි මාර්ග / Shortcuts: Ctrl+F Search, Ctrl+N Add Residence, Ctrl+O Add Officer, Ctrl+R Refresh"
        )
        messagebox.showinfo("භාවිත මාර්ගෝපදේශය / User Guide", guide, parent=parent)

    def show_about(self):
        parent = self.active_dialog if self._dialog_open() else self.root
        messagebox.showinfo(
            "පද්ධතිය පිළිබඳව / About",
            "{}\n{}\n\nVersion {} | Windows 7 Edition\n\n"
            "Python 3.8 compatible • Tkinter • SQLite • No external libraries\n\n"
            "දත්ත ගබඩාව / Database: {}".format(
                C.APP_NAME_SI, C.APP_NAME_EN, C.VERSION, self.db_path,
            ),
            parent=parent,
        )
