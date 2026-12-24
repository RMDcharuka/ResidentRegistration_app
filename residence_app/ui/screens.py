# -*- coding: utf-8 -*-
"""Main menu and Search & Status screens."""

import tkinter as tk
from tkinter import messagebox, ttk

from .. import config as C
from .helpers import draw_logo, make_button, make_combobox


class MainMenuScreen(tk.Frame):
    """Landing screen with live summary counts and exactly three actions."""

    def __init__(self, app):
        super(MainMenuScreen, self).__init__(app.root, bg=C.BG)
        self.app = app
        self.total_count_label = None
        self.vacant_count_label = None
        self.occupied_count_label = None
        self.overview_tree = None
        self.overview_empty_label = None
        self.print_all_button = None
        self._build()
        self.refresh_summary()

    # -- construction --------------------------------------------------------
    def _build(self):
        # Dark blue header banner (tall enough for the mapped Sinhala face
        # without clipping the English subtitle underneath).
        header = tk.Frame(self, bg=C.HEADER, height=104)
        header.pack(fill="x")
        header.pack_propagate(False)

        logo = tk.Canvas(header, width=68, height=68, bg=C.HEADER, highlightthickness=0)
        logo.pack(side="left", padx=(22, 12), pady=11)
        draw_logo(logo, 68, bg=C.HEADER)

        titles = tk.Frame(header, bg=C.HEADER)
        titles.pack(side="left", fill="y", pady=10)
        tk.Label(
            titles, text=C.APP_NAME_SI, font=C.F_H1, fg=C.WHITE, bg=C.HEADER,
            anchor="w",
        ).pack(anchor="w")
        tk.Label(
            titles, text=C.APP_NAME_EN, font=C.font_spec(11, "bold"),
            fg="#DCE9F7", bg=C.HEADER, anchor="w",
        ).pack(anchor="w", pady=(1, 0))

        version_box = tk.Frame(header, bg=C.HEADER)
        version_box.pack(side="right", padx=(8, 22), pady=12)
        tk.Label(
            version_box, text="Version {}".format(C.VERSION), font=C.F_TINY_BOLD,
            fg=C.WHITE, bg=C.HEADER, anchor="e",
        ).pack(anchor="e")
        tk.Label(
            version_box, text="Windows 7 Edition", font=C.F_TINY,
            fg="#DCE9F7", bg=C.HEADER, anchor="e",
        ).pack(anchor="e")

        tk.Frame(self, bg=C.GREEN_LIGHT, height=4).pack(fill="x")

        # Status bar (packed before the expanding content so it stays visible)
        status_bar = tk.Frame(self, bg=C.STATUS_BG, height=34, relief="sunken", bd=1)
        status_bar.pack(side="bottom", fill="x")
        status_bar.pack_propagate(False)
        tk.Label(
            status_bar, text="සූදානම් / Ready", font=C.F_TINY, fg=C.TEXT,
            bg=C.STATUS_BG, anchor="w",
        ).pack(side="left", padx=10, pady=3)
        self.status_right = tk.Label(
            status_bar, text="", font=C.F_TINY, fg=C.MUTED, bg=C.STATUS_BG,
            anchor="e",
        )
        self.status_right.pack(side="right", padx=10, pady=3)

        # Footer with the single bottom-right Exit button
        footer = tk.Frame(self, bg=C.BG)
        footer.pack(side="bottom", fill="x", padx=26, pady=(0, 9))
        self.exit_button = make_button(
            footer, "පිටවීම / Exit", self.app.confirm_exit, C.SLATE,
            C.SLATE_ACTIVE, font=C.F_BUTTON, padx=26, pady=9,
        )
        self.exit_button.pack(side="right")
        tk.Label(
            footer,
            text="ඉඟිය: දත්ත මෙම පරිගණකයේම ආරක්ෂිතව සුරැකේ. / "
                 "Tip: Data is stored safely on this PC.",
            font=C.F_TINY, fg=C.MUTED, bg=C.BG, anchor="w",
        ).pack(side="left", pady=6)

        # Main content: header with Print All, live summary cards, the live
        # all-residences table and the three large service buttons below it.
        content = tk.Frame(self, bg=C.BG)
        content.pack(fill="both", expand=True, padx=26, pady=(8, 5))

        topbar = tk.Frame(content, bg=C.BG)
        topbar.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        tk.Label(
            topbar, text="දැනට ඇති තත්ත්වය / Current Overview",
            font=C.font_spec(12, "bold"), fg=C.HEADER, bg=C.BG, anchor="w",
        ).pack(side="left")
        self.print_all_button = make_button(
            topbar, "සියල්ල මුද්‍රණය / Print All",
            self._on_print_all, C.HEADER, C.HEADER_ACTIVE,
            font=C.F_SMALL_BOLD, padx=12, pady=3,
        )
        self.print_all_button.pack(side="right")

        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(2, weight=1)

        summary = tk.Frame(content, bg=C.BG)
        summary.grid(row=1, column=0, sticky="ew")
        for col in range(3):
            summary.grid_columnconfigure(col, weight=1, uniform="summary")
        self.total_count_label = self._build_summary_card(
            summary, 0, "මුළු නිවාස", "Total", C.PRIMARY, C.LIGHT_BLUE_BG,
        )
        self.vacant_count_label = self._build_summary_card(
            summary, 1, "පුරප්පාඩුයි", "Vacant", C.GREEN, C.GREEN_BG,
        )
        self.occupied_count_label = self._build_summary_card(
            summary, 2, "පදිංචි වී ඇත", "Occupied", C.RED, C.RED_BG,
        )

        overview = tk.Frame(content, bg=C.BG)
        overview.grid(row=2, column=0, sticky="nsew", pady=(9, 0))
        overview.grid_columnconfigure(0, weight=1)
        overview.grid_rowconfigure(1, weight=1)
        tk.Label(
            overview,
            text="සියලු නිල නිවාස — දැන් / All Residences — Right Now",
            font=C.font_spec(11, "bold"), fg=C.HEADER, bg=C.BG, anchor="w",
        ).grid(row=0, column=0, sticky="w", pady=(0, 4))

        table_wrap = tk.Frame(
            overview, bg=C.WHITE, highlightbackground=C.BORDER, highlightthickness=1,
        )
        table_wrap.grid(row=1, column=0, sticky="nsew")
        table_wrap.grid_rowconfigure(0, weight=1)
        table_wrap.grid_columnconfigure(0, weight=1)
        self.overview_columns = (
            ("hospital", "රෝහල / Hospital", 280, 150, True, "w"),
            ("official_residence", "නිල නිවාසය / Residence", 205, 110, True, "w"),
            ("officer_name", "පදිංචි නිලධාරියා / Officer", 225, 130, True, "w"),
            ("status", "තත්ත්වය / Status", 185, 170, False, "center"),
        )
        self.overview_tree = ttk.Treeview(
            table_wrap, columns=[c[0] for c in self.overview_columns],
            show="headings", style="Overview.Treeview", selectmode="browse",
        )
        for key, heading, width, minwidth, stretch, anchor in self.overview_columns:
            self.overview_tree.heading(key, text=heading, anchor="center")
            self.overview_tree.column(
                key, width=width, minwidth=minwidth, stretch=stretch, anchor=anchor,
            )
        self.overview_tree.tag_configure(
            "occupied", background="#FDE8E8", foreground=C.RED_DARK,
        )
        self.overview_tree.tag_configure(
            "vacant", background="#E6F6EC", foreground=C.GREEN_DARK,
        )
        self.overview_tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(
            table_wrap, orient="vertical", command=self.overview_tree.yview,
            style="App.Vertical.TScrollbar",
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.overview_tree.configure(yscrollcommand=scrollbar.set)
        self.overview_empty_label = tk.Label(
            table_wrap,
            text="නිල නිවාස නොමැත.\nNo residences yet.",
            font=C.F_BODY_BOLD, fg=C.MUTED, bg=C.WHITE, justify="center",
        )

        # Three large action buttons in one row (and no other service buttons)
        action_section = tk.Frame(content, bg=C.BG)
        action_section.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        for col in range(3):
            action_section.grid_columnconfigure(col, weight=1, uniform="actions")
        self.action_frame = action_section
        service_font = C.font_spec(12, "bold")

        # Sinhala labels wrap onto two short lines so the mapped face fits
        # each button on 1024x768 screens (where the window is about 974 px wide).
        self.search_button = make_button(
            action_section,
            "සොයන්න සහ තත්ත්වය\nSearch & Status",
            self.app.show_search, C.PRIMARY, C.PRIMARY_ACTIVE,
            font=service_font, padx=10, pady=7, fg=C.WHITE,
        )
        self.search_button.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        self.add_residence_button = make_button(
            action_section,
            "නව නිවාස දත්ත\nAdd New Residence",
            self._on_add_residence, C.GREEN, C.GREEN_ACTIVE,
            font=service_font, padx=10, pady=7, fg=C.WHITE,
        )
        self.add_residence_button.grid(row=0, column=1, sticky="nsew", padx=5)

        self.add_officer_button = make_button(
            action_section,
            "නිලධාරීන් ඇතුළත් කිරීම\nAdd User / Officer",
            self._on_add_officer, C.ORANGE, C.ORANGE_ACTIVE,
            font=service_font, padx=10, pady=7, fg=C.TEXT_ON_ORANGE,
        )
        self.add_officer_button.grid(row=0, column=2, sticky="nsew", padx=(5, 0))

    def _build_summary_card(self, parent, column, title_si, title_en, color, soft_bg):
        outer = tk.Frame(parent, bg=color)
        outer.grid(
            row=0, column=column, sticky="nsew",
            padx=(0 if column == 0 else 7, 0 if column == 2 else 7),
        )
        inner = tk.Frame(outer, bg=C.WHITE)
        inner.pack(fill="both", expand=True, padx=2, pady=(5, 2))

        text_box = tk.Frame(inner, bg=C.WHITE)
        text_box.pack(side="left", fill="both", expand=True, padx=(12, 3), pady=8)
        tk.Label(
            text_box, text=title_si, font=C.font_spec(13, "bold"), fg=color,
            bg=C.WHITE, anchor="w",
        ).pack(anchor="w")
        tk.Label(
            text_box, text=title_en, font=C.font_spec(10, "bold"), fg=C.MUTED,
            bg=C.WHITE, anchor="w",
        ).pack(anchor="w")

        count_label = tk.Label(
            inner, text="0", font=C.font_spec(28, "bold"), fg=color, bg=soft_bg,
            padx=14, pady=2, anchor="center",
        )
        count_label.pack(side="right", padx=(3, 8), pady=8)
        return count_label

    # -- actions / refresh ---------------------------------------------------
    def _remember_hospital(self, record):
        if record and record.get("hospital"):
            self.app.last_hospital = record["hospital"]

    def _on_add_residence(self):
        self.app.open_add_residence(
            initial_hospital=self.app.last_hospital,
            on_saved=self._remember_hospital,
        )

    def _on_add_officer(self):
        self.app.open_officer_form(
            initial_hospital=self.app.last_hospital,
            on_saved=self._remember_hospital,
        )

    def _on_print_all(self):
        self.app.print_all_residences(parent=self)

    def refresh_summary(self):
        counts = self.app.db.get_counts()
        if self.total_count_label is not None:
            self.total_count_label.configure(text=str(counts["total"]))
            self.vacant_count_label.configure(text=str(counts["vacant"]))
            self.occupied_count_label.configure(text=str(counts["occupied"]))
        self._refresh_overview()
        try:
            db_name = self.app.db.path.replace("\\", "/").split("/")[-1]
            self.status_right.configure(
                text="දත්ත ගබඩාව / Database: {}  |  {}".format(db_name, C.APP_NAME_EN)
            )
        except Exception:
            self.status_right.configure(text=C.APP_NAME_EN)

    def _refresh_overview(self):
        """Reload every residence across all hospitals into the live table."""
        if self.overview_tree is None:
            return
        for item in self.overview_tree.get_children():
            self.overview_tree.delete(item)
        records = self.app.db.list_all_residences() if self.app.db is not None else []
        for record in records:
            occupied = int(record["is_in_use"]) == 1
            status = (
                "පදිංචි වී ඇත / Occupied" if occupied else "පුරප්පාඩුයි / Vacant"
            )
            self.overview_tree.insert(
                "", "end", iid=str(record["id"]),
                values=(
                    record["hospital"],
                    record["official_residence"],
                    record["officer_name"] or "—",
                    status,
                ),
                tags=("occupied",) if occupied else ("vacant",),
            )
        if records:
            self.overview_empty_label.place_forget()
        else:
            self.overview_empty_label.place(relx=0.5, rely=0.5, anchor="center")


class SearchScreen(tk.Frame):
    """Hospital-filtered status table with live occupancy banner."""

    COLUMNS = (
        ("id", "අනු අංකය", 104, 92, False, "center"),
        ("hospital", "රෝහල", 230, 150, True, "w"),
        ("official_residence", "නිල නිවාසය", 170, 120, True, "w"),
        ("officer_name", "පදිංචි නිලධාරියාගේ නම", 240, 220, True, "w"),
        ("status", "තත්ත්වය (Status)", 240, 225, True, "center"),
    )

    def __init__(self, app, initial_hospital=None):
        super(SearchScreen, self).__init__(app.root, bg=C.BG)
        self.app = app
        self.hospitals = []
        self.hospital_var = tk.StringVar(master=self, value="")
        self._pending_select_id = None
        self._pending_hospital = None
        self.vacant_count_label = None
        self.occupied_count_label = None
        self._build()
        self.refresh(preferred_hospital=initial_hospital)

    # -- construction --------------------------------------------------------
    def _build(self):
        header = tk.Frame(self, bg=C.HEADER, height=86)
        header.pack(fill="x")
        header.pack_propagate(False)

        logo = tk.Canvas(header, width=46, height=46, bg=C.HEADER, highlightthickness=0)
        logo.pack(side="left", padx=(18, 10), pady=11)
        draw_logo(logo, 46, bg=C.HEADER)

        titles = tk.Frame(header, bg=C.HEADER)
        titles.pack(side="left", fill="y", pady=8)
        tk.Label(
            titles, text="සොයන්න සහ තත්ත්වය", font=C.font_spec(17, "bold"),
            fg=C.WHITE, bg=C.HEADER, anchor="w",
        ).pack(anchor="w")
        tk.Label(
            titles, text="Search & Status", font=C.font_spec(10, "bold"),
            fg="#DCE9F7", bg=C.HEADER, anchor="w",
        ).pack(anchor="w")

        tk.Label(
            header, text=C.APP_NAME_EN, font=C.F_TINY, fg="#DCE9F7", bg=C.HEADER,
            anchor="e",
        ).pack(side="right", padx=20)

        tk.Frame(self, bg=C.GREEN_LIGHT, height=4).pack(fill="x")

        body = tk.Frame(self, bg=C.BG)
        body.pack(fill="both", expand=True, padx=20, pady=(10, 10))
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(3, weight=1)

        tk.Label(
            body,
            text="රෝහල තෝරන්න — නිල නිවාස ස්වයංක්‍රීයව පෙන්වයි / "
                 "Select a hospital — residences update automatically",
            font=C.font_spec(12, "bold"), fg=C.HEADER, bg=C.BG, anchor="w",
        ).grid(row=0, column=0, sticky="w", pady=(0, 5))

        # Top filter frame: ONLY the read-only hospital dropdown. Choosing a
        # hospital refreshes the live banner and table immediately (no Search
        # button needed).
        self.search_frame = tk.Frame(
            body, bg=C.WHITE, highlightbackground=C.BORDER, highlightthickness=1,
            padx=10, pady=8,
        )
        self.search_frame.grid(row=1, column=0, sticky="w")
        self.hospital_combo = make_combobox(
            self.search_frame, self.hospital_var, self.hospitals,
            readonly=True, width=44, font=C.F_BODY,
        )
        self.hospital_combo.pack(side="left")
        self.hospital_combo.bind("<<ComboboxSelected>>", self._on_hospital_selected)

        # Two-part occupancy banner
        banner = tk.Frame(body, bg=C.BG)
        banner.grid(row=2, column=0, sticky="ew", pady=(10, 8))
        banner.grid_columnconfigure(0, weight=1, uniform="banner")
        banner.grid_columnconfigure(1, weight=1, uniform="banner")
        self.vacant_count_label = self._build_banner_part(
            banner, 0, "පුරප්පාඩුයි", "Vacant", C.GREEN, C.GREEN_BG, C.GREEN_DARK,
        )
        self.occupied_count_label = self._build_banner_part(
            banner, 1, "පදිංචි වී ඇත", "Occupied", C.RED, C.RED_BG, C.RED_DARK,
        )

        # Table
        table_wrap = tk.Frame(body, bg=C.WHITE, highlightbackground=C.BORDER,
                              highlightthickness=1)
        table_wrap.grid(row=3, column=0, sticky="nsew")
        table_wrap.grid_rowconfigure(0, weight=1)
        table_wrap.grid_columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(
            table_wrap, columns=[c[0] for c in self.COLUMNS], show="headings",
            style="Search.Treeview", selectmode="browse",
        )
        for key, heading, width, minwidth, stretch, anchor in self.COLUMNS:
            self.tree.heading(key, text=heading, anchor="center")
            self.tree.column(
                key, width=width, minwidth=minwidth, stretch=stretch, anchor=anchor,
            )
        self.tree.tag_configure("occupied", background="#FDE8E8", foreground=C.RED_DARK)
        self.tree.tag_configure("vacant", background="#E6F6EC", foreground=C.GREEN_DARK)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(
            table_wrap, orient="vertical", command=self.tree.yview,
            style="App.Vertical.TScrollbar",
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.bind("<Double-1>", self._on_tree_double_click)
        self.tree.bind("<Return>", lambda _e: self._on_edit())

        self.empty_label = tk.Label(
            table_wrap, text="නිල නිවාස හමු නොවීය.\nNo residences found.",
            font=C.F_BODY_BOLD, fg=C.MUTED, bg=C.WHITE, justify="center",
        )

        # Bottom action row
        actions = tk.Frame(body, bg=C.BG)
        actions.grid(row=4, column=0, sticky="ew", pady=(10, 0))
        for col in range(4):
            actions.grid_columnconfigure(col, weight=1, uniform="search_actions")
        # Slightly smaller than the dialog buttons and tighter padding so all
        # four labels fit their columns even on a 1024x768 screen.
        row_font = C.font_spec(11, "bold")
        self.add_button = make_button(
            actions, "+ නව දත්ත\nAdd New Residence", self._on_add,
            C.GREEN, C.GREEN_ACTIVE, font=row_font, padx=8, pady=9,
        )
        self.add_button.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        self.edit_button = make_button(
            actions, "සංස්කරණය\nEdit", self._on_edit, C.ORANGE, C.ORANGE_ACTIVE,
            fg=C.TEXT_ON_ORANGE, font=row_font, padx=8, pady=9,
        )
        self.edit_button.grid(row=0, column=1, sticky="ew", padx=5)
        self.remove_button = make_button(
            actions, "ඉවත් කරන්න\nRemove", self._on_remove, C.RED, C.RED_ACTIVE,
            font=row_font, padx=8, pady=9,
        )
        self.remove_button.grid(row=0, column=2, sticky="ew", padx=5)
        self.exit_button = make_button(
            actions, "පිටවීම\nExit", self._on_exit, C.SLATE, C.SLATE_ACTIVE,
            font=row_font, padx=8, pady=9,
        )
        self.exit_button.grid(row=0, column=3, sticky="ew", padx=(5, 0))

    def _build_banner_part(self, parent, column, title_si, title_en, color, soft_bg,
                           dark_text):
        outer = tk.Frame(parent, bg=color)
        outer.grid(
            row=0, column=column, sticky="ew",
            padx=(0, 4) if column == 0 else (4, 0),
        )
        inner = tk.Frame(outer, bg=soft_bg)
        inner.pack(fill="both", expand=True, padx=(8, 1), pady=1)
        text_box = tk.Frame(inner, bg=soft_bg)
        text_box.pack(side="left", fill="y", padx=(10, 4), pady=8)
        tk.Label(
            text_box, text=title_si, font=C.font_spec(14, "bold"), fg=dark_text,
            bg=soft_bg, anchor="w",
        ).pack(anchor="w")
        tk.Label(
            text_box, text=title_en, font=C.F_SMALL_BOLD, fg=dark_text,
            bg=soft_bg, anchor="w",
        ).pack(anchor="w")
        count = tk.Label(
            inner, text="0", font=C.F_COUNT, fg=color, bg=soft_bg, padx=14,
            anchor="center",
        )
        count.pack(side="right", padx=(0, 8))
        return count

    # -- data / refresh ------------------------------------------------------
    def refresh(self, preferred_hospital=None, select_id=None):
        """Reload hospitals and refresh the filtered table and live banner."""
        hospitals = self.app.db.list_hospitals()
        self.hospitals = hospitals
        self.hospital_combo.configure(values=tuple(hospitals))
        current = preferred_hospital or self.hospital_var.get() or self.app.last_hospital
        if current not in hospitals:
            current = hospitals[0] if hospitals else ""
        self.hospital_var.set(current)
        if current:
            self.app.last_hospital = current
        want_id = select_id if select_id is not None else self._pending_select_id
        pending_hospital = self._pending_hospital
        self._pending_select_id = None
        self._pending_hospital = None
        if pending_hospital and preferred_hospital is None and pending_hospital in hospitals:
            self.hospital_var.set(pending_hospital)
            current = pending_hospital
            self.app.last_hospital = current
        self._apply_filter(select_id=want_id)

    def _apply_filter(self, select_id=None):
        hospital = self.hospital_var.get().strip()
        counts = self.app.db.get_counts(hospital) if hospital else {
            "total": 0, "vacant": 0, "occupied": 0,
        }
        self.vacant_count_label.configure(text=str(counts["vacant"]))
        self.occupied_count_label.configure(text=str(counts["occupied"]))

        for item in self.tree.get_children():
            self.tree.delete(item)
        rows = self.app.db.list_residences_by_hospital(hospital) if hospital else []
        selected_iid = None
        for record in rows:
            occupied = int(record["is_in_use"]) == 1
            status = "පදිංචි වී ඇත / Occupied" if occupied else "පුරප්පාඩුයි / Vacant"
            values = (
                record["id"],
                record["hospital"],
                record["official_residence"],
                record["officer_name"] or "—",
                status,
            )
            iid = str(record["id"])
            self.tree.insert(
                "", "end", iid=iid, values=values,
                tags=("occupied",) if occupied else ("vacant",),
            )
            if select_id is not None and str(select_id) == iid:
                selected_iid = iid

        if rows:
            self.empty_label.place_forget()
            if selected_iid is not None:
                self.tree.selection_set(selected_iid)
                self.tree.focus(selected_iid)
                self.tree.see(selected_iid)
        else:
            self.empty_label.place(relx=0.5, rely=0.52, anchor="center")
        return rows

    def _on_hospital_selected(self, _event=None):
        """Selecting a hospital immediately refreshes the banner and table."""
        self.app.last_hospital = self.hospital_var.get().strip()
        self._apply_filter()

    # -- button handlers -----------------------------------------------------
    def _selected_record(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning(
                "නිල නිවාසයක් තෝරන්න / Select a Residence",
                "කරුණාකර පළමුව වගුවෙන් නිල නිවාසයක් තෝරන්න.\n"
                "Please select a residence from the table first.",
                parent=self,
            )
            return None
        return self.app.db.get_residence(selection[0])

    def _after_add(self, record):
        self.app.last_hospital = record["hospital"]
        self.hospital_var.set(record["hospital"])
        self._pending_hospital = record["hospital"]
        self._pending_select_id = record["id"]

    def _after_edit(self, record):
        self.app.last_hospital = record["hospital"]
        self._pending_select_id = record["id"]

    def _on_add(self):
        self.app.open_add_residence(
            initial_hospital=self.hospital_var.get().strip() or None,
            on_saved=self._after_add,
        )

    def _on_edit(self):
        record = self._selected_record()
        if record is None:
            return
        self.app.open_edit_residence(record["id"], on_saved=self._after_edit)

    def _on_tree_double_click(self, event):
        iid = self.tree.identify_row(event.y)
        if iid:
            self.tree.selection_set(iid)
            self.tree.focus(iid)
            self._on_edit()

    def _on_remove(self):
        record = self._selected_record()
        if record is None:
            return
        confirmed = messagebox.askyesno(
            "ඉවත් කිරීම තහවුරු කරන්න / Confirm Remove",
            "පහත නිල නිවාසය සහ එහි සමස්ත පදිංචි ඉතිහාසය ඉවත් කරනවාද?\n\n"
            "රෝහල: {}\nනිල නිවාසය: {}\n\n"
            "Do you really want to remove this residence and all of its occupancy history?".format(
                record["hospital"], record["official_residence"]
            ),
            icon="warning", parent=self,
        )
        if not confirmed:
            return
        try:
            self.app.db.delete_residence(record["id"])
        except Exception as exc:
            self.app.handle_exception(self, exc, "remove residence")
            return
        self.app.notify_data_changed()

    def _on_exit(self):
        self.app.show_main_menu()
