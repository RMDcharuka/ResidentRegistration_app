# -*- coding: utf-8 -*-
"""Minimal Add New Residence popup (hospital + official residence only)."""

import tkinter as tk
from tkinter import messagebox

from ... import config as C
from ...database import DuplicateResidenceError, ValidationError
from .base import BaseDialog, build_dialog_header
from ..helpers import make_button, make_combobox, make_entry, make_field_label


class AddResidenceDialog(BaseDialog):
    """Two-field popup that inserts a new vacant residence."""

    def __init__(self, app, initial_hospital=None, on_saved=None):
        super(AddResidenceDialog, self).__init__(
            app, "නව නිවාස දත්ත / Add New Residence", C.ADD_DIALOG_SIZE,
            resizable=False,
        )
        self.on_saved = on_saved
        self.hospitals = self.app.db.list_hospitals()
        self.hospital_var = tk.StringVar(master=self, value="")
        self.official_var = tk.StringVar(master=self, value="")
        self._build(initial_hospital)
        self.show_dialog()

    def _build(self, initial_hospital):
        build_dialog_header(self, "නව නිවාස දත්ත", "Add New Residence")

        # Footer packed first so it is always visible at the bottom.
        footer = tk.Frame(self, bg=C.BG)
        footer.pack(side="bottom", fill="x", padx=22, pady=(8, 14))
        footer.grid_columnconfigure(0, weight=1, uniform="add_buttons")
        footer.grid_columnconfigure(1, weight=1, uniform="add_buttons")
        self.save_button = make_button(
            footer, "සුරකින්න\nSave", self._save, C.GREEN, C.GREEN_ACTIVE,
            font=C.F_BUTTON, padx=12, pady=9,
        )
        self.save_button.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.cancel_button = make_button(
            footer, "අවලංගු කරන්න\nCancel", self.close, C.SLATE, C.SLATE_ACTIVE,
            font=C.F_BUTTON, padx=12, pady=9,
        )
        self.cancel_button.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        body = tk.Frame(self, bg=C.BG)
        body.pack(fill="both", expand=True, padx=22, pady=(13, 4))
        card = tk.Frame(body, bg=C.WHITE, highlightbackground=C.BORDER_SOFT,
                        highlightthickness=1)
        card.pack(fill="both", expand=True)
        inner = tk.Frame(card, bg=C.WHITE)
        inner.pack(fill="both", expand=True, padx=18, pady=14)

        make_field_label(
            inner, "රෝහල තෝරන්න", "Select Hospital", bg=C.WHITE,
            si_font=C.F_BODY_BOLD, en_font=C.F_SMALL,
        ).pack(anchor="w")
        self.hospital_combo = make_combobox(
            inner, self.hospital_var, self.hospitals, readonly=True, width=36,
            font=C.F_BODY,
        )
        self.hospital_combo.pack(fill="x", pady=(4, 12))

        make_field_label(
            inner, "නිල නිවාසය", "Official Residence", bg=C.WHITE,
            si_font=C.F_BODY_BOLD, en_font=C.F_SMALL,
        ).pack(anchor="w")
        self.official_entry = make_entry(
            inner, self.official_var, width=36, font=C.font_spec(12),
        )
        self.official_entry.pack(fill="x", pady=(4, 2))
        tk.Label(
            inner,
            text="උදා: OR/CNH/05 හෝ නිවාස අංකය / e.g. OR/CNH/05",
            font=C.F_TINY, fg=C.MUTED, bg=C.WHITE, anchor="w",
        ).pack(fill="x", pady=(3, 0))

        # Preselect the hospital from the search screen (or the first one).
        if initial_hospital in self.hospitals:
            self.hospital_var.set(initial_hospital)
        elif self.app.last_hospital in self.hospitals:
            self.hospital_var.set(self.app.last_hospital)
        elif self.hospitals:
            self.hospital_var.set(self.hospitals[0])

        self.bind("<Return>", self._on_return)

    def initial_focus(self):
        return self.official_entry

    def _on_return(self, _event=None):
        self._save()
        return "break"

    def _save(self):
        hospital = self.hospital_var.get().strip()
        official = self.official_var.get().strip()
        try:
            new_id = self.app.db.add_residence(hospital, official)
        except DuplicateResidenceError as exc:
            messagebox.showwarning(
                "දැනටමත් පවතී / Already Exists", str(exc), parent=self,
            )
            self.official_entry.focus_set()
            self.official_entry.select_range(0, "end")
            return
        except ValidationError as exc:
            messagebox.showwarning(
                "තොරතුරු පරීක්ෂා කරන්න / Check Your Entry", str(exc), parent=self,
            )
            return
        except Exception as exc:
            self.app.handle_exception(self, exc, "add residence")
            return

        record = self.app.db.get_residence(new_id)
        if self.on_saved is not None and record is not None:
            self.on_saved(record)
        self.app.notify_data_changed()
        messagebox.showinfo(
            "සාර්ථකයි / Saved",
            "නව නිවාසය සාර්ථකව සුරකින ලදී.\nNew residence added successfully.",
            parent=self,
        )
        self.close()
