# -*- coding: utf-8 -*-
"""Add User / Officer data entry form containing all 12 mapped fields."""

import tkinter as tk
from tkinter import messagebox

from ... import config as C
from ...database import (
    DuplicateResidenceError,
    ValidationError,
    format_money,
    today_str,
)
from .base import BaseDialog, build_dialog_header
from ..helpers import (
    make_button,
    make_combobox,
    make_entry,
    make_field_label,
    make_money_field,
)


class OfficerFormDialog(BaseDialog):
    """Two-column, single-screen form for inserting or updating a residence."""

    def __init__(self, app, initial_hospital=None, on_saved=None):
        super(OfficerFormDialog, self).__init__(
            app, "නිලධාරීන් ඇතුළත් කිරීම / Add User / Officer",
            C.OFFICER_DIALOG_SIZE, resizable=True, min_size=(974, 660),
        )
        self.on_saved = on_saved
        self.hospitals = self.app.db.list_hospitals()
        self._loaded_id = None
        self._loaded_name = None

        # All 12 mapped fields
        self.id_var = tk.StringVar(master=self, value="")
        self.site_no_var = tk.StringVar(master=self, value="")
        self.site_var = tk.StringVar(master=self, value="")
        self.hospital_var = tk.StringVar(master=self, value="")
        self.official_residence_var = tk.StringVar(master=self, value="")
        self.officer_name_var = tk.StringVar(master=self, value="")
        self.designation_var = tk.StringVar(master=self, value="")
        self.residence_date_var = tk.StringVar(master=self, value=today_str())
        self.is_in_use_var = tk.IntVar(master=self, value=0)
        self.assessment_date_var = tk.StringVar(master=self, value="")
        self.assessment_value_var = tk.StringVar(master=self, value="")
        self.charging_basis_var = tk.StringVar(master=self, value="")

        self._build(initial_hospital)
        self.show_dialog()

    # -- construction --------------------------------------------------------
    def _build(self, initial_hospital):
        build_dialog_header(self, "නිලධාරීන් ඇතුළත් කිරීම", "Add User / Officer")

        # Footer (packed before the expanding body)
        footer = tk.Frame(self, bg=C.BG)
        footer.pack(side="bottom", fill="x", padx=16, pady=(4, 10))
        footer.grid_columnconfigure(0, weight=1, uniform="officer_buttons")
        footer.grid_columnconfigure(1, weight=1, uniform="officer_buttons")
        self.save_button = make_button(
            footer, "සුරකින්න\nSave", self._save, C.GREEN, C.GREEN_ACTIVE,
            font=C.F_BUTTON, padx=12, pady=10,
        )
        self.save_button.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.cancel_button = make_button(
            footer, "අවලංගු කරන්න\nCancel", self.close, C.SLATE, C.SLATE_ACTIVE,
            font=C.F_BUTTON, padx=12, pady=10,
        )
        self.cancel_button.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        body = tk.Frame(self, bg=C.BG)
        body.pack(fill="both", expand=True, padx=16, pady=(8, 4))

        tip = tk.Frame(body, bg=C.LIGHT_BLUE_BG, highlightbackground="#BEE3F8",
                       highlightthickness=1)
        tip.pack(fill="x", pady=(0, 8))
        tk.Label(
            tip,
            text="දැනට ඇති නිල නිවාසය තෝරන්න, නැතහොත් නව නමක් ලියන්න.  "
                 "ගැළපෙන වාර්තාවක් නම් යාවත්කාලීන වේ.",
            font=C.F_TINY, fg=C.TEXT, bg=C.LIGHT_BLUE_BG, anchor="w",
        ).pack(fill="x", padx=10, pady=(4, 0))
        tk.Label(
            tip,
            text="Select an existing official residence or type a new name. "
                 "An existing matching record will be updated.",
            font=C.F_TINY, fg=C.MUTED, bg=C.LIGHT_BLUE_BG, anchor="w",
        ).pack(fill="x", padx=10, pady=(0, 4))

        panels = tk.Frame(body, bg=C.BG)
        panels.pack(fill="both", expand=True)
        panels.grid_rowconfigure(0, weight=1)
        panels.grid_columnconfigure(0, weight=1, uniform="officer_panels")
        panels.grid_columnconfigure(1, weight=1, uniform="officer_panels")

        left = self._make_panel(
            panels, 0, "නිල නිවාස තොරතුරු", "Residence Details",
        )
        right = self._make_panel(
            panels, 1, "නිලධාරී සහ තක්සේරු තොරතුරු", "Officer & Assessment",
        )
        self._build_left_panel(left)
        self._build_right_panel(right)

        # Initial values: hospital -> filtered residence list -> new record.
        initial = None
        for candidate in (initial_hospital, self.app.last_hospital):
            if candidate in self.hospitals:
                initial = candidate
                break
        if initial is None and self.hospitals:
            initial = self.hospitals[0]
        self.hospital_var.set(initial or "")
        self._reload_residence_choices()
        self._reset_detail_fields()

        self.hospital_combo.bind("<<ComboboxSelected>>", self._on_hospital_changed)
        self.official_combo.bind("<<ComboboxSelected>>", self._on_official_selected)
        self.official_combo.bind("<FocusOut>", self._on_official_focus_out)
        self.official_residence_var.trace_add("write", self._on_official_text_changed)
        self.bind("<Control-s>", self._on_ctrl_s)

    def _make_panel(self, parent, column, heading_si, heading_en):
        outer = tk.Frame(parent, bg=C.WHITE, highlightbackground=C.BORDER_SOFT,
                         highlightthickness=1)
        outer.grid(
            row=0, column=column, sticky="nsew",
            padx=(0, 5) if column == 0 else (5, 0),
        )
        inner = tk.Frame(outer, bg=C.WHITE)
        inner.pack(fill="both", expand=True, padx=12, pady=9)
        # The label column is wide enough for the longest English hint on one
        # line, so no field row wraps to a second line and gets clipped when
        # the dialog is clamped to 673 px on 1024x768 screens.
        inner.grid_columnconfigure(0, minsize=236)
        inner.grid_columnconfigure(1, weight=1)

        heading = tk.Frame(inner, bg=C.WHITE)
        heading.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        tk.Label(
            heading, text=heading_si, font=C.F_H4, fg=C.HEADER, bg=C.WHITE,
            anchor="w",
        ).pack(anchor="w")
        tk.Label(
            heading, text=heading_en, font=C.font_spec(9, "bold"),
            fg=C.MUTED, bg=C.WHITE, anchor="w",
        ).pack(anchor="w")
        for row in range(1, 7):
            inner.grid_rowconfigure(row, weight=1)
        return inner

    def _add_row(self, panel, row, si, en, widget, field_pad=(10, 0)):
        label = make_field_label(
            panel, si, en, bg=C.WHITE, si_font=C.F_SMALL_BOLD,
            en_font=C.font_spec(8), wraplength=226,
        )
        label.grid(row=row, column=0, sticky="w", padx=(0, 10), pady=2)
        widget.grid(row=row, column=1, sticky="ew", padx=field_pad, pady=2)
        return label

    def _build_left_panel(self, panel):
        self.id_entry = make_entry(panel, self.id_var, width=14, readonly=True)
        self._add_row(panel, 1, "අනු අංකය", "Record ID (read-only)", self.id_entry)

        self.site_no_entry = make_entry(panel, self.site_no_var, width=14)
        self._add_row(panel, 2, "ස්ථාන අංකය", "Site No.", self.site_no_entry)

        self.site_entry = make_entry(panel, self.site_var, width=14)
        self._add_row(panel, 3, "ස්ථානය", "Site", self.site_entry)

        self.hospital_combo = make_combobox(
            panel, self.hospital_var, self.hospitals, readonly=True, width=14,
        )
        self._add_row(panel, 4, "රෝහල", "Hospital", self.hospital_combo)

        self.official_combo = make_combobox(
            panel, self.official_residence_var, [], readonly=False, width=14,
        )
        self._add_row(
            panel, 5, "නිල නිවාසය", "Official Residence", self.official_combo,
        )

        self.officer_entry = make_entry(panel, self.officer_name_var, width=14)
        self._add_row(
            panel, 6, "පදිංචි නිලධාරියාගේ නම", "Officer Name", self.officer_entry,
        )

    def _build_right_panel(self, panel):
        self.designation_entry = make_entry(panel, self.designation_var, width=14)
        self._add_row(panel, 1, "තනතුර", "Designation", self.designation_entry)

        self.residence_date_entry = make_entry(panel, self.residence_date_var, width=14)
        self._add_row(
            panel, 2, "පදිංචි වූ දිනය", "Residence Date (YYYY-MM-DD)",
            self.residence_date_entry,
        )

        radios = tk.Frame(panel, bg=C.WHITE)
        self.yes_radio = tk.Radiobutton(
            radios, text="ඔව් / Yes", variable=self.is_in_use_var, value=1,
            font=C.F_SMALL_BOLD, fg=C.RED_DARK, bg=C.WHITE,
            activebackground=C.WHITE, activeforeground=C.RED_DARK,
            selectcolor=C.WHITE, highlightthickness=0, bd=0, cursor="hand2",
            anchor="w",
        )
        self.yes_radio.pack(anchor="w")
        self.no_radio = tk.Radiobutton(
            radios, text="නැත / No", variable=self.is_in_use_var, value=0,
            font=C.F_SMALL_BOLD, fg=C.GREEN_DARK, bg=C.WHITE,
            activebackground=C.WHITE, activeforeground=C.GREEN_DARK,
            selectcolor=C.WHITE, highlightthickness=0, bd=0, cursor="hand2",
            anchor="w",
        )
        self.no_radio.pack(anchor="w")
        self._add_row(
            panel, 3, "භාවිතයේ තිබේද?", "In Use? (Yes = Occupied)",
            radios,
        )

        self.assessment_date_entry = make_entry(panel, self.assessment_date_var, width=14)
        self._add_row(
            panel, 4, "තක්සේරු කළ දිනය", "Assessment Date (YYYY-MM-DD)",
            self.assessment_date_entry,
        )

        self.money_frame, self.assessment_value_entry = make_money_field(
            panel, self.assessment_value_var, width=10,
        )
        self._add_row(
            panel, 5, "තක්සේරු වටිනාකම", "Assessment Value (Rs.)", self.money_frame,
        )

        self.charging_combo = make_combobox(
            panel, self.charging_basis_var, C.CHARGING_BASIS_OPTIONS,
            readonly=True, width=14,
        )
        self._add_row(
            panel, 6, "අය කිරීමේ පදනම", "Charging Basis",
            self.charging_combo,
        )

    # -- state helpers -------------------------------------------------------
    def initial_focus(self):
        return self.official_combo

    def _reload_residence_choices(self):
        hospital = self.hospital_var.get().strip()
        names = self.app.db.list_residence_names(hospital) if hospital else []
        self.official_combo.configure(values=tuple(names))

    def _reset_detail_fields(self):
        self._loaded_id = None
        self._loaded_name = None
        self.id_var.set("නව / New")
        self.site_no_var.set("")
        self.site_var.set("")
        self.officer_name_var.set("")
        self.designation_var.set("")
        self.residence_date_var.set(today_str())
        self.is_in_use_var.set(0)
        self.assessment_date_var.set("")
        self.assessment_value_var.set("")
        self.charging_basis_var.set(C.CHARGING_BASIS_OPTIONS[0])

    def _load_record(self, record):
        self._loaded_id = int(record["id"])
        self._loaded_name = record.get("official_residence") or ""
        self.id_var.set(str(record["id"]))
        self.site_no_var.set(record.get("site_no") or "")
        self.site_var.set(record.get("site") or "")
        self.officer_name_var.set(record.get("officer_name") or "")
        self.designation_var.set(record.get("designation") or "")
        self.residence_date_var.set(record.get("residence_date") or "")
        self.is_in_use_var.set(int(record.get("is_in_use") or 0))
        self.assessment_date_var.set(record.get("assessment_date") or "")
        self.assessment_value_var.set(format_money(record.get("assessment_value")))
        self.charging_basis_var.set(record.get("charging_basis") or "")

    def _on_official_text_changed(self, *_args):
        # If the typed residence name no longer matches the loaded record,
        # the form now represents a new record (keep the other fields as-is).
        if self._loaded_id is None:
            return
        current = self.official_residence_var.get().strip()
        if current != (self._loaded_name or ""):
            self._loaded_id = None
            self._loaded_name = None
            self.id_var.set("නව / New")

    def _on_hospital_changed(self, _event=None):
        self._reload_residence_choices()
        self.official_residence_var.set("")
        self._reset_detail_fields()

    def _on_official_selected(self, _event=None):
        hospital = self.hospital_var.get().strip()
        name = self.official_residence_var.get().strip()
        record = self.app.db.get_residence_by_pair(hospital, name) if name else None
        if record is not None:
            self._load_record(record)
        else:
            self._reset_detail_fields()

    def _on_official_focus_out(self, _event=None):
        # If the user typed an existing name instead of choosing it from the
        # dropdown, load that record safely instead of overwriting it blindly.
        if not self.winfo_exists():
            return
        hospital = self.hospital_var.get().strip()
        name = self.official_residence_var.get().strip()
        if not hospital or not name:
            return
        record = self.app.db.get_residence_by_pair(hospital, name)
        if record is not None and self._loaded_id != int(record["id"]):
            self._load_record(record)

    def _on_ctrl_s(self, _event=None):
        self._save()
        return "break"

    # -- save ----------------------------------------------------------------
    def _warn(self, exc):
        messagebox.showwarning(
            "තොරතුරු පරීක්ෂා කරන්න / Check Your Entry", str(exc), parent=self,
        )

    def _save(self):
        data = {
            "site_no": self.site_no_var.get(),
            "site": self.site_var.get(),
            "hospital": self.hospital_var.get(),
            "official_residence": self.official_residence_var.get(),
            "officer_name": self.officer_name_var.get(),
            "designation": self.designation_var.get(),
            "residence_date": self.residence_date_var.get(),
            "is_in_use": self.is_in_use_var.get(),
            "assessment_date": self.assessment_date_var.get(),
            "assessment_value": self.assessment_value_var.get(),
            "charging_basis": self.charging_basis_var.get(),
        }
        try:
            residence_id, _created = self.app.db.save_officer_data(data)
        except (ValidationError, DuplicateResidenceError) as exc:
            self._warn(exc)
            return
        except Exception as exc:
            self.app.handle_exception(self, exc, "save officer data")
            return

        record = self.app.db.get_residence(residence_id)
        if self.on_saved is not None and record is not None:
            self.on_saved(record)
        self.app.notify_data_changed()
        messagebox.showinfo(
            "සාර්ථකයි / Saved",
            "නිලධාරී තොරතුරු සාර්ථකව සුරකින ලදී.\nOfficer details saved successfully.",
            parent=self,
        )
        self.close()
