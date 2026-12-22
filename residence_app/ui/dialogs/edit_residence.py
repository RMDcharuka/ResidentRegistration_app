# -*- coding: utf-8 -*-
"""Split-view Edit Residence dialog with dynamic dispatch and history."""

import tkinter as tk
from tkinter import messagebox, ttk

from ... import config as C
from ...database import (
    DuplicateResidenceError,
    ValidationError,
    format_money,
    today_str,
)
from ... import reports as reports_module
from .base import BaseDialog
from ..helpers import (
    make_button,
    make_combobox,
    make_entry,
    make_field_label,
    make_money_field,
)


class EditResidenceDialog(BaseDialog):
    """Edit current details on the left and inspect history on the right."""

    HISTORY_COLUMNS = (
        ("officer_name", "පදිංචිකරුගේ නම", 175, 120, True, "w"),
        ("designation", "තනතුර", 132, 80, True, "w"),
        ("from_date", "පදිංචි වූ දිනය", 120, 118, False, "center"),
        ("to_date", "පිටවූ දිනය", 104, 100, False, "center"),
        ("reason", "හේතුව / විස්තර", 150, 110, True, "w"),
    )

    def __init__(self, app, residence_id, on_saved=None):
        super(EditResidenceDialog, self).__init__(
            app, "සංස්කරණය සහ පදිංචි ඉතිහාසය / Edit Residence & History",
            C.EDIT_DIALOG_SIZE, resizable=True, min_size=(974, 660),
        )
        self.on_saved = on_saved
        self.residence_id = int(residence_id)
        self.record = self.app.db.get_residence(self.residence_id)
        if self.record is None:
            self.destroy()
            raise ValidationError(
                "සංස්කරණය කිරීමට නිල නිවාසය හමු නොවීය.\n"
                "The residence to edit was not found."
            )

        # Editable left-panel variables
        self.site_no_var = tk.StringVar(master=self, value=self.record.get("site_no") or "")
        self.site_var = tk.StringVar(master=self, value=self.record.get("site") or "")
        self.officer_name_var = tk.StringVar(
            master=self, value=self.record.get("officer_name") or ""
        )
        self.designation_var = tk.StringVar(
            master=self, value=self.record.get("designation") or ""
        )
        self.residence_date_var = tk.StringVar(
            master=self, value=self.record.get("residence_date") or ""
        )
        self.is_in_use_var = tk.IntVar(
            master=self, value=int(self.record.get("is_in_use") or 0)
        )
        self.assessment_date_var = tk.StringVar(
            master=self, value=self.record.get("assessment_date") or ""
        )
        self.assessment_value_var = tk.StringVar(
            master=self, value=format_money(self.record.get("assessment_value"))
        )
        self.charging_basis_var = tk.StringVar(
            master=self, value=self.record.get("charging_basis") or ""
        )

        # Dynamic dispatch row variables
        self.dispatch_date_var = tk.StringVar(master=self, value=today_str())
        self.dispatch_reason_var = tk.StringVar(
            master=self, value=C.DISPATCH_REASONS[0]
        )
        self.badge_state = None
        self.history_records = []

        self._build()
        self.is_in_use_var.trace_add("write", self._on_status_changed)
        self._set_badge("occupied" if int(self.record["is_in_use"]) == 1 else "vacant")
        self._load_history()
        self.show_dialog()

    # -- construction --------------------------------------------------------
    def _build(self):
        self._build_header()
        tk.Frame(self, bg=C.GREEN_LIGHT, height=4).pack(fill="x")
        self._build_footer()

        body = tk.Frame(self, bg=C.BG)
        body.pack(fill="both", expand=True, padx=12, pady=(8, 4))
        body.grid_rowconfigure(0, weight=1)
        # The history table needs a little more room than the edit panel.
        body.grid_columnconfigure(0, weight=7, uniform="edit_split")
        body.grid_columnconfigure(1, weight=10, uniform="edit_split")

        self._build_left_panel(body)
        self._build_right_panel(body)

        self.bind("<Control-s>", self._on_ctrl_s)
        self.bind("<Control-p>", self._on_ctrl_p)

    def _build_header(self):
        header = tk.Frame(self, bg=C.HEADER, padx=16, pady=7)
        header.pack(fill="x")
        header.grid_columnconfigure(0, weight=1)

        titles = tk.Frame(header, bg=C.HEADER)
        titles.grid(row=0, column=0, rowspan=2, sticky="w")
        tk.Label(
            titles, text="සංස්කරණය සහ පදිංචි ඉතිහාසය",
            font=C.font_spec(15, "bold"), fg=C.WHITE, bg=C.HEADER, anchor="w",
        ).pack(anchor="w")
        tk.Label(
            titles, text="Edit Residence & Occupancy History",
            font=C.font_spec(9, "bold"), fg="#DCE9F7", bg=C.HEADER, anchor="w",
        ).pack(anchor="w")

        self.badge_label = tk.Label(
            header, text="", font=C.F_BADGE, padx=13, pady=7, anchor="center",
            justify="center",
        )
        self.badge_label.grid(row=0, column=1, rowspan=2, sticky="e", padx=(10, 0))

        self.info_label = tk.Label(
            header,
            text="නිල නිවාසය: {}   |   රෝහල: {}   |   අනු අංකය: {}".format(
                self.record["official_residence"], self.record["hospital"],
                self.record["id"],
            ),
            font=C.F_SMALL, fg="#F7FAFC", bg=C.HEADER, anchor="w", justify="left",
        )
        self.info_label.grid(row=2, column=0, columnspan=2, sticky="w", pady=(3, 0))

    def _build_footer(self):
        footer = tk.Frame(self, bg=C.BG)
        footer.pack(side="bottom", fill="x", padx=12, pady=(4, 10))
        footer.grid_columnconfigure(0, weight=1, uniform="edit_buttons")
        footer.grid_columnconfigure(1, weight=1, uniform="edit_buttons")
        footer.grid_columnconfigure(2, weight=1, uniform="edit_buttons")
        self.save_button = make_button(
            footer, "වෙනස්කම් සුරකින්න\nSave Changes", self._save,
            C.GREEN, C.GREEN_ACTIVE, font=C.F_BUTTON, padx=8, pady=9,
        )
        self.save_button.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        self.print_button = make_button(
            footer, "ඉතිහාසය මුද්‍රණය\nPrint History Report", self._print_history,
            C.PRIMARY, C.PRIMARY_ACTIVE, font=C.F_BUTTON, padx=8, pady=9,
        )
        self.print_button.grid(row=0, column=1, sticky="ew", padx=5)
        self.cancel_button = make_button(
            footer, "අවලංගු කරන්න\nCancel", self.close, C.SLATE, C.SLATE_ACTIVE,
            font=C.F_BUTTON, padx=8, pady=9,
        )
        self.cancel_button.grid(row=0, column=2, sticky="ew", padx=(5, 0))

    def _build_left_panel(self, parent):
        outer = tk.Frame(parent, bg=C.WHITE, highlightbackground=C.BORDER_SOFT,
                         highlightthickness=1)
        outer.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        panel = tk.Frame(outer, bg=C.WHITE)
        panel.pack(fill="both", expand=True, padx=10, pady=6)
        panel.grid_columnconfigure(0, minsize=194)
        panel.grid_columnconfigure(1, weight=1)

        # A section heading is intentionally omitted: the dialog header already
        # names the form, and dropping it keeps all nine fields visible on
        # 1024x768 screens (where the dialog is clamped to 673 px high).
        self.site_no_entry = make_entry(panel, self.site_no_var, width=14)
        self._add_row(panel, 1, "ස්ථාන අංකය", "Site No.", self.site_no_entry)

        self.site_entry = make_entry(panel, self.site_var, width=14)
        self._add_row(panel, 2, "ස්ථානය", "Site", self.site_entry)

        self.officer_entry = make_entry(panel, self.officer_name_var, width=14)
        self._add_row(
            panel, 3, "පදිංචි නිලධාරියාගේ නම", "Officer Name", self.officer_entry,
        )

        self.designation_entry = make_entry(panel, self.designation_var, width=14)
        self._add_row(panel, 4, "තනතුර", "Designation", self.designation_entry)

        self.residence_date_entry = make_entry(panel, self.residence_date_var, width=14)
        self._add_row(
            panel, 5, "පදිංචි වූ දිනය", "Residence Date",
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
            panel, 6, "භාවිතයේ තිබේද?", "In Use?", radios,
        )

        self.assessment_date_entry = make_entry(panel, self.assessment_date_var, width=14)
        self._add_row(
            panel, 7, "තක්සේරු කළ දිනය", "Assessment Date",
            self.assessment_date_entry,
        )

        self.money_frame, self.assessment_value_entry = make_money_field(
            panel, self.assessment_value_var, width=10,
        )
        self._add_row(
            panel, 8, "තක්සේරු වටිනාකම", "Assessment Value (Rs.)", self.money_frame,
        )

        self.charging_combo = make_combobox(
            panel, self.charging_basis_var, C.CHARGING_BASIS_OPTIONS,
            readonly=True, width=14, font=C.F_SMALL,
        )
        self._add_row(
            panel, 9, "අය කිරීමේ පදනම", "Charging Basis", self.charging_combo,
        )

    def _add_row(self, panel, row, si, en, widget):
        # Compact two-line labels keep every field visible at 1024x768.
        label = make_field_label(
            panel, si, en, bg=C.WHITE,
            si_font=C.font_spec(9, "bold"), en_font=C.font_spec(8),
            wraplength=190,
        )
        label.grid(row=row, column=0, sticky="w", padx=(0, 8), pady=0)
        widget.grid(row=row, column=1, sticky="ew", pady=0)

    def _build_dispatch_row(self, panel):
        """Yellow dispatch panel shown in the right column when an officer leaves."""
        self.dispatch_frame = tk.Frame(
            panel, bg=C.YELLOW_BG, highlightbackground=C.YELLOW_BORDER,
            highlightthickness=1,
        )
        tk.Label(
            self.dispatch_frame,
            text="පිටවීම / Dispatch — පෙර නිලධාරියා ඉතිහාසයට එක් කරයි",
            font=C.F_TINY_BOLD, fg=C.YELLOW_DARK, bg=C.YELLOW_BG, anchor="w",
        ).pack(fill="x", padx=8, pady=(5, 1))

        row = tk.Frame(self.dispatch_frame, bg=C.YELLOW_BG)
        row.pack(fill="x", padx=8, pady=(1, 6))
        tk.Label(
            row, text="දිනය / Date", font=C.F_TINY_BOLD, fg=C.TEXT,
            bg=C.YELLOW_BG,
        ).pack(side="left")
        self.dispatch_date_entry = make_entry(
            row, self.dispatch_date_var, width=10, font=C.F_TINY_BOLD,
        )
        self.dispatch_date_entry.pack(side="left", padx=(4, 10))
        tk.Label(
            row, text="හේතුව / Reason", font=C.F_TINY_BOLD, fg=C.TEXT,
            bg=C.YELLOW_BG,
        ).pack(side="left")
        self.dispatch_reason_combo = make_combobox(
            row, self.dispatch_reason_var, C.DISPATCH_REASONS, readonly=True,
            width=10, font=C.F_TINY_BOLD,
        )
        self.dispatch_reason_combo.pack(side="left", fill="x", expand=True, padx=(4, 0))

        self.dispatch_frame.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        self.dispatch_frame.grid_remove()

    def _build_right_panel(self, parent):
        outer = tk.Frame(parent, bg=C.WHITE, highlightbackground=C.BORDER_SOFT,
                         highlightthickness=1)
        outer.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        panel = tk.Frame(outer, bg=C.WHITE)
        panel.pack(fill="both", expand=True, padx=10, pady=8)
        panel.grid_rowconfigure(3, weight=1)
        panel.grid_columnconfigure(0, weight=1)

        tk.Label(
            panel, text="පසුගිය පදිංචිකරුවන් / Past Occupants History",
            font=C.F_H4, fg=C.HEADER, bg=C.WHITE, anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self._build_dispatch_row(panel)

        self.history_count_label = tk.Label(
            panel, text="", font=C.F_SMALL_BOLD, fg=C.HEADER, bg=C.LIGHT_BLUE_BG,
            padx=8, pady=4, anchor="w", justify="left",
            highlightbackground="#BEE3F8", highlightthickness=1,
        )
        self.history_count_label.grid(row=2, column=0, sticky="ew", pady=(4, 6))

        table_wrap = tk.Frame(panel, bg=C.WHITE, highlightbackground=C.BORDER_SOFT,
                              highlightthickness=1)
        table_wrap.grid(row=3, column=0, sticky="nsew")
        table_wrap.grid_rowconfigure(0, weight=1)
        table_wrap.grid_columnconfigure(0, weight=1)

        self.history_tree = ttk.Treeview(
            table_wrap, columns=[c[0] for c in self.HISTORY_COLUMNS], show="headings",
            style="History.Treeview", selectmode="browse",
        )
        for key, heading, width, minwidth, stretch, anchor in self.HISTORY_COLUMNS:
            self.history_tree.heading(key, text=heading, anchor="center")
            self.history_tree.column(
                key, width=width, minwidth=minwidth, stretch=stretch, anchor=anchor,
            )
        self.history_tree.grid(row=0, column=0, sticky="nsew")
        vsb = ttk.Scrollbar(
            table_wrap, orient="vertical", command=self.history_tree.yview,
            style="App.Vertical.TScrollbar",
        )
        vsb.grid(row=0, column=1, sticky="ns")
        hsb = ttk.Scrollbar(
            table_wrap, orient="horizontal", command=self.history_tree.xview,
            style="App.Horizontal.TScrollbar",
        )
        hsb.grid(row=1, column=0, sticky="ew")
        self.history_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.history_empty_label = tk.Label(
            table_wrap,
            text="පසුගිය පදිංචිකරුවන් නොමැත.\nNo past occupants recorded.",
            font=C.F_SMALL_BOLD, fg=C.MUTED, bg=C.WHITE, justify="center",
        )

        tk.Label(
            panel,
            text="මෙම නිල නිවාසයේ පසුගිය පදිංචිකරුවන් පමණි. / "
                 "Only this residence's past occupants are shown.",
            font=C.F_TINY, fg=C.SUBTLE, bg=C.WHITE, anchor="w", justify="left",
            wraplength=520,
        ).grid(row=4, column=0, sticky="w", pady=(5, 0))

    # -- dynamic status / dispatch logic ------------------------------------
    def initial_focus(self):
        return self.site_no_entry

    def _on_status_changed(self, *_args):
        if not self.winfo_exists():
            return
        try:
            new_value = int(self.is_in_use_var.get())
        except (tk.TclError, ValueError):
            return
        was_occupied = int(self.record["is_in_use"]) == 1
        if new_value == 1:
            self._show_dispatch(False)
            self._set_badge("occupied")
        elif was_occupied:
            # Occupied -> No: reveal the dispatch row and yellow badge.
            self._show_dispatch(True)
            self._set_badge("dispatch")
        else:
            # Already vacant record: remain vacant without a dispatch event.
            self._show_dispatch(False)
            self._set_badge("vacant")

    def _show_dispatch(self, visible):
        if visible:
            self.dispatch_frame.grid()
        else:
            self.dispatch_frame.grid_remove()

    def _set_badge(self, kind):
        self.badge_state = kind
        if kind == "occupied":
            self.badge_label.configure(
                text="තත්ත්වය: පදිංචි වී ඇත / Status: Occupied",
                bg=C.RED, fg=C.WHITE,
            )
        elif kind == "dispatch":
            self.badge_label.configure(
                text="තත්ත්වය: පිටවී ඇත (පුරප්පාඩු) / Status: Vacated (Dispatch)",
                bg=C.YELLOW, fg=C.YELLOW_DARK,
            )
        else:
            self.badge_label.configure(
                text="තත්ත්වය: පුරප්පාඩුයි / Status: Vacant",
                bg=C.GREEN_ACTIVE, fg=C.WHITE,
            )

    # -- history -------------------------------------------------------------
    def _load_history(self):
        records = self.app.db.get_history(self.residence_id)
        self.history_records = records
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        for row in records:
            self.history_tree.insert(
                "", "end",
                values=(
                    row.get("officer_name") or "—",
                    row.get("designation") or "—",
                    row.get("from_date") or "—",
                    row.get("to_date") or "—",
                    C.format_reason_short(row.get("reason")),
                ),
            )
        count = len(records)
        self.history_count_label.configure(
            text="මුළු පසුගිය පදිංචිකරුවන්: {0}\nTotal past occupants: {0}".format(count)
        )
        if count:
            self.history_empty_label.place_forget()
        else:
            self.history_empty_label.place(relx=0.5, rely=0.52, anchor="center")

    # -- save / print --------------------------------------------------------
    def _on_ctrl_s(self, _event=None):
        self._save()
        return "break"

    def _on_ctrl_p(self, _event=None):
        self._print_history()
        return "break"

    def _save(self):
        data = {
            "site_no": self.site_no_var.get(),
            "site": self.site_var.get(),
            "officer_name": self.officer_name_var.get(),
            "designation": self.designation_var.get(),
            "residence_date": self.residence_date_var.get(),
            "is_in_use": self.is_in_use_var.get(),
            "assessment_date": self.assessment_date_var.get(),
            "assessment_value": self.assessment_value_var.get(),
            "charging_basis": self.charging_basis_var.get(),
        }
        leaving = (
            int(self.record["is_in_use"]) == 1 and int(data["is_in_use"]) == 0
        )
        if leaving:
            data["dispatch_date"] = self.dispatch_date_var.get()
            data["dispatch_reason"] = self.dispatch_reason_var.get()
        archived = leaving and bool((self.record.get("officer_name") or "").strip())

        try:
            updated_id = self.app.db.update_residence_with_history(
                self.residence_id, data
            )
        except (ValidationError, DuplicateResidenceError) as exc:
            messagebox.showwarning(
                "තොරතුරු පරීක්ෂා කරන්න / Check Your Entry", str(exc), parent=self,
            )
            return
        except Exception as exc:
            self.app.handle_exception(self, exc, "update residence")
            return

        record = self.app.db.get_residence(updated_id)
        if self.on_saved is not None and record is not None:
            self.on_saved(record)
        self.app.notify_data_changed()
        if archived:
            message = (
                "වෙනස්කම් සාර්ථකව සුරකින ලදී. පෙර පදිංචිකරු ඉතිහාසයට එක් කරන ලදී.\n"
                "Changes saved. The previous occupant was archived in history."
            )
        else:
            message = (
                "වෙනස්කම් සාර්ථකව සුරකින ලදී.\nChanges saved successfully."
            )
        messagebox.showinfo("සාර්ථකයි / Saved", message, parent=self)
        self.close()

    def _print_history(self):
        history = self.app.db.get_history(self.residence_id)
        record = self.app.db.get_residence(self.residence_id) or self.record
        try:
            path = reports_module.write_history_report(
                self.app.reports_dir, record, history
            )
            opened = reports_module.open_report_in_browser(path)
        except Exception as exc:
            self.app.handle_exception(self, exc, "print history report")
            return
        if not opened:
            messagebox.showwarning(
                "මුද්‍රණ වාර්තාව / Print Report",
                "වාර්තාව සුරකින ලදී, නමුත් බ්‍රව්සරය ස්වයංක්‍රීයව විවෘත කළ නොහැක.\n"
                "The report was saved, but the browser could not be opened automatically.\n\n"
                "{}".format(path),
                parent=self,
            )
