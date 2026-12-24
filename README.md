# නිල නිවාස කළමනාකරණ පද්ධතිය
# Official Residence Management System — Version 1.0 (Windows 7 Edition)

A complete, offline desktop application for managing hospital official residences,
their current occupants and past-occupant history. It is built with **Python 3.8+
compatible code**, **Tkinter** and **SQLite** only — there are **no third-party
runtime dependencies** and no external asset files.

The interface is bilingual (Sinhala + English) with large, high-contrast labels
for staff who may be less comfortable reading small text. At start-up the app
prefers **Iskoola Pota** (built into Windows 7; also used when installed on
Linux/macOS), followed by **Noto Sans Sinhala**, **Noto Sans Sinhala UI**,
**Noto Serif Sinhala**, **LKLUG**, **Malithi Web** and **UN Sinhala** as
fallbacks. Point sizes are tuned automatically for Iskoola Pota so Sinhala
lines, headers and dialog labels stay readable without clipping.

> **Linux note:** Tk 8.6 on X11 cannot fully shape Sinhala conjuncts and some
> vowel signs with *any* font. The app still picks the cleanest installed face,
> but for correct Sinhala shaping use Windows (Tk uses Uniscribe there) or view
> the generated HTML report in a browser.

---

## 1. Quick start (development / Linux)

Requirements: Python 3.8 or newer with Tkinter (on Debian/Ubuntu:
`sudo apt install python3-tk` and the `fonts-noto-core` / `fonts-noto-sinhala`
package for Sinhala text). SQLite is part of the Python standard library.

```bash
cd resident_app
python3 app.py
```

On first run the application creates `residence_db.sqlite` next to `app.py`,
builds the schema and seeds sample data (6 hospitals, 15 residences — 7 occupied
and 8 vacant — and 10 past-occupant history rows). Delete that file to start
fresh.

Run the automated data-layer tests with:

```bash
python3 -m unittest discover -s tests -v
```

(No display is needed for the unit tests. Run `python3 -m compileall -q app.py
residence_app` to check syntax.)

---

## 2. Features and screens

| Screen | What it does |
| --- | --- |
| **Splash** | Borderless, centred, dark-blue-framed window with a house + hospital vector banner, bilingual titles, green progress bar, live status text (`Version 1.0 \| Windows 7 Edition`) and status text. It opens the main menu automatically once the database is ready. |
| **Main Menu** | Menu bar `ගොනුව / File`, `මෙවලම් / Tools`, `උපකාර / Help`; dark-blue banner with three live count boxes (Total, Vacant in green, Occupied in red); live **All Residences — Right Now** table listing every residence across all hospitals (Hospital, Residence, Officer, Status; occupied red / vacant green, scrollable) with a **සියල්ල මුද්‍රණය / Print All** button; **exactly three** large action buttons in one row below (Blue **Search & Status**, Green **Add New Residence**, Orange **Add User / Officer**); bottom-right `පිටවීම / Exit` with Yes/No confirmation; status bar. |
| **Search & Status** | The top filter frame contains only a read-only **Hospital** dropdown (no Search button). Choosing a hospital immediately updates the two-part Vacant (green) / Occupied (red) banner and the table. Rows are red for occupied and green for vacant. Columns: `අනු අංකය`, `රෝහල`, `නිල නිවාසය`, `පදිංචි නිලධාරියාගේ නම`, `තත්ත්වය (Status)`. Four buttons below: `+ නව දත්ත (Add)`, `සංස්කරණය (Edit)`, `ඉවත් කරන්න (Remove)` (with confirmation and cascade delete of history), `පිටවීම (Exit)` (returns to the Main Menu). |
| **Print All Residences** | One click on **Print All** (or `File → Print All Residences`) builds a single print-ready HTML report containing the summary counts, a per-hospital summary table, and the full residence table for **every** hospital — all tables at once in one print job. |
| **Add New Residence** | Small popup with just two stacked fields — read-only **Select Hospital** dropdown and **Official Residence** entry — plus Save (green) / Cancel. Duplicate `(Hospital + Official Residence)` pairs are rejected with a friendly bilingual message. New residences are saved as vacant (`is_in_use = 0`). |
| **Add User / Officer** | All 12 fields on one screen in a 2-column × 6-row grid. Left: `id` (read-only), `site_no`, `site`, `hospital` dropdown, `official_residence` dropdown filtered by the chosen hospital (you may also type a brand-new name), `officer_name`. Right: `designation`, `residence_date` (defaults to today, `YYYY-MM-DD`), `is_in_use` Yes/No radios, `assessment_date`, `assessment_value` (with a `Rs.` prefix), `charging_basis` dropdown. Saving updates the existing record with the same hospital + residence pair, or inserts a new one. |
| **Edit Residence & History** | Split view with a header strip (residence, hospital, id, live status badge). **Left**: editable `site_no`, `site`, `officer_name`, `designation`, `residence_date`, Yes/No radios, `assessment_date`, `assessment_value`, `charging_basis`. Selecting **No** on an occupied record reveals the yellow **Dispatch** panel (Dispatch Date defaulting to today, and Reason: `Transferred`, `Retired`, `Resigned`, `Other`) and turns the badge yellow — `තත්ත්වය: පිටවී ඇත (පුරප්පාඩු) / Status: Vacated (Dispatch)`. On save the current officer is archived into `occupancy_history` and the current officer fields are cleared. **Right**: total past-occupant count and the history table (`පදිංචිකරුගේ නම`, `තනතුර`, `පදිංචි වූ දිනය`, `පිටවූ දිනය`, `හේතුව / විස්තර`). **Bottom**: `වෙනස්කම් සුරකින්න (Save Changes)`, `ඉතිහාසය මුද්‍රණය (Print History Report)`, `අවලංගු කරන්න (Cancel)`. |

### Printing reports

**Print History Report** (inside Edit) writes a self-contained UTF-8 HTML report
to the `reports/` folder (next to `app.py` / the `.exe`) named
`occupancy_history_<id>_<YYYYMMDD_HHMMSS>.html` and opens it in the default web
browser. The page opens the browser print dialog automatically
(`window.print()`) and also has a manual Print button. Reports are plain files,
so they can be e-mailed or archived.

**Print All** (on the Main Menu, also available in `ගොනුව / File → සියලු නිල
නිවාස මුද්‍රණය / Print All Residences`) writes
`all_residences_overview_<YYYYMMDD_HHMMSS>.html` in the same `reports/` folder
and opens it in the browser with the print dialog. That single print job
contains the current summary counts, a hospital summary table and **every
hospital's residence table at once** (all current residences, site details,
current officer, designation and status) — no need to select and print each
hospital separately. The dashboard table and printable report always reflect
the latest saved data.

### Keyboard shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl+F` | Open Search & Status |
| `Ctrl+N` | Open Add New Residence |
| `Ctrl+O` | Open Add User / Officer form |
| `Ctrl+R` | Refresh the main-menu summary counts (on the main menu) |
| `Ctrl+S` | Save (inside the Officer and Edit dialogs) |
| `Ctrl+P` | Print history report (inside the Edit dialog) |
| `Esc` | Cancel / close the current dialog |

### Business rules (enforced in the data layer)

* `(hospital, official_residence)` is unique; the same residence name may exist
  under different hospitals.
* An occupied record requires `officer_name`, `designation` and `residence_date`.
* A vacant record stores `NULL` for `officer_name`, `designation` and
  `residence_date`.
* Changing an occupied record to vacant archives the occupant into
  `occupancy_history` (`from_date` = residence date, `to_date` = dispatch date,
  `reason` = chosen reason). If no dispatch date/reason is supplied it defaults
  to today / `Other`.
* The dispatch date may not be earlier than the residence date.
* `assessment_value` is stored as a non-negative `REAL` rounded to 2 decimals.
  Input may be blank, include commas, or start with `Rs.` / `රු.`.
* Deleting a residence cascades to its `occupancy_history` rows
  (`ON DELETE CASCADE`, with `PRAGMA foreign_keys = ON`).
* Counts refresh live across all open screens after every save or delete.

### Charging-basis options

`Based on Assessment Value`, `Fixed Monthly Rental`, `Fixed Annual Rental`,
`No Charge`, `Other`.

---

## 3. Database

SQLite file: `residence_db.sqlite` next to `app.py` (or next to the packaged
`.exe`). It is created and seeded automatically on first run. The schema is
exactly:

```sql
CREATE TABLE hospitals (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    name    TEXT NOT NULL UNIQUE
);

CREATE TABLE residences (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    site_no            TEXT,
    site               TEXT,
    hospital           TEXT NOT NULL,
    official_residence TEXT NOT NULL,
    officer_name       TEXT,
    designation        TEXT,
    residence_date     TEXT,
    is_in_use          INTEGER NOT NULL DEFAULT 0,
    assessment_date    TEXT,
    assessment_value   REAL,
    charging_basis     TEXT,
    UNIQUE (hospital, official_residence)
);

CREATE TABLE occupancy_history (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    residence_id INTEGER NOT NULL REFERENCES residences(id) ON DELETE CASCADE,
    officer_name TEXT,
    designation  TEXT,
    from_date    TEXT,
    to_date      TEXT,
    reason       TEXT
);
```

* **Hospitals** are pre-loaded (Colombo National Hospital, Kandy National
  Hospital, Galle Karapitiya Teaching Hospital, Jaffna Teaching Hospital,
  Anuradhapura Teaching Hospital, Ratnapura Provincial Hospital) — there is
  intentionally no hospital management screen.
* **Seed data** is inserted only when all three tables are empty, so restarts
  never duplicate it. Seeds: 6 hospitals, 15 residences (7 occupied, 8 vacant),
  10 history rows.
* **Dates** are stored as ISO text `YYYY-MM-DD` and validated as real calendar
  dates.
* **Reasons** are stored canonically in English (`Transferred`, `Retired`,
  `Resigned`, `Other`) and displayed bilingually.

### Environment overrides (optional)

| Variable | Purpose |
| --- | --- |
| `RESIDENCE_DB_PATH` | Full path for the SQLite file |
| `RESIDENCE_REPORTS_DIR` | Folder for generated HTML history reports |
| `RESIDENCE_LOG_PATH` | Log file path (default `residence_app.log`) |

---

## 4. Packaging as a standalone Windows 7 `.exe`

PyInstaller must be run **on Windows** (it does not cross-compile). The
combination below is the one that works on Windows 7:

* **Windows 7 SP1** (32-bit or 64-bit) with the **Universal C Runtime (UCRT)**
  update installed (Windows Update `KB2999226`, or `KB3118401`). On a pristine
  Windows 7 SP1 machine also make sure `KB2533623` is installed — Python 3.8
  and the PyInstaller bootloader rely on it. Windows 8.1/10/11 need nothing
  extra.
* **Python 3.8.10** — the last Python release that supports Windows 7. Use the
  **32-bit (x86)** installer (`python-3.8.10.exe`, "Windows x86 executable
  installer") so the single `.exe` runs on both 32-bit and 64-bit Windows 7.
  During installation keep the optional **tcl/tk and IDLE** feature enabled
  (it is on by default).
* **PyInstaller 5.13.2** — the last PyInstaller line that supports Python 3.8
  and Windows 7. Do **not** upgrade to PyInstaller 6.x.

### Step-by-step (Command Prompt)

```bat
cd C:\path\to\resident_app

REM 1. Install PyInstaller into the Python 3.8 environment
py -3.8-32 -m pip install --upgrade "pip==24.0" "setuptools<70" "wheel"
py -3.8-32 -m pip install "pyinstaller==5.13.2"

REM 2. Build the single-file, windowed executable
py -3.8-32 -m PyInstaller --noconfirm --clean --onefile --windowed ^
    --name OfficialResidenceManager app.py
```

Or simply double-click **`build_windows7.bat`** in this folder, which runs the
same steps (it falls back to the default `python` if `py -3.8-32` is not
registered).

Output:

```
dist\OfficialResidenceManager.exe
```

Notes:

* No `--add-data` or `--icon` flag is required: the application has no external
  image/resource files (the banner and window icon are drawn in code with
  Tkinter canvas primitives). If you later add an `app.ico`, pass
  `--icon app.ico`.
* `--onefile` produces a single portable `.exe`; `--windowed` hides the console
  window. Startup takes a second or two while PyInstaller unpacks into a
  temporary folder — the splash window appears right after that.
* If you prefer faster startup over a single file, replace `--onefile` with
  `--onedir`; ship the whole `dist\OfficialResidenceManager\` folder.

### What to ship on Windows 7

Copy `OfficialResidenceManager.exe` into a **writable** folder for the logged-in
user — for example `C:\Users\<user>\ResidenceManager\` or a folder on `D:\`.
**Do not place it in `C:\Program Files`**, because on first run the application
creates its data files beside the executable:

```
OfficialResidenceManager.exe
residence_db.sqlite        (created on first run)
residence_app.log          (created on first run)
reports\                   (created when a history report is printed)
```

To back up all data, copy `residence_db.sqlite` (and optionally `reports\`).
To reset to the seeded sample data, close the application and delete
`residence_db.sqlite` — the next launch recreates it.

### Windows 7 checklist

1. Windows 7 **SP1** with UCRT (`KB2999226`) and `KB2533623` installed.
2. `Iskoola Pota` font is included with Windows 7 (Sinhala keyboard/language
   support is not required to *display* the text).
3. Browser for reports: Internet Explorer 8+ (default on Windows 7), or
   Chrome/Firefox. The generated HTML uses UTF-8, `<meta charset="utf-8">` and
   standard CSS; `-webkit-print-color-adjust`/`print-color-adjust` keep the
   header colours when printing.
4. Test the built `.exe` on a clean Windows 7 SP1 machine (or VM) before
   deployment.

### Alternative: run from source on Windows 7

With Python 3.8.10 installed, no packaging is needed:

```bat
py -3.8 app.py
```

---

## 5. Project structure

```
resident_app/
├── app.py                          Entry point: logging, Tk root, starts ResidenceApp
├── build_windows7.bat              One-click PyInstaller build for Windows 7
├── README.md                       This file
├── .gitignore                      Ignores runtime data, caches and build outputs
├── residence_app/
│   ├── __init__.py
│   ├── application.py              ResidenceApp controller: menus, navigation, errors
│   ├── config.py                   Names, palette, fonts, sizes, paths, option lists
│   ├── database.py                 SQLite schema, seeding, validation, CRUD, history
│   ├── reports.py                  UTF-8 HTML history + all-residences overview reports
│   └── ui/
│       ├── __init__.py
│       ├── helpers.py              ttk styling, buttons, fields, money widget, badges
│       ├── splash.py               Borderless splash window with progress bar
│       ├── screens.py              Main Menu screen + Search & Status screen
│       └── dialogs/
│           ├── __init__.py
│           ├── base.py             Shared modal dialog base (centring, Esc, close)
│           ├── add_residence.py    Add New Residence popup (2 fields)
│           ├── officer_form.py     Add User / Officer 12-field form
│           └── edit_residence.py   Edit Residence & Occupancy History split view
└── tests/
    └── test_database.py            Standard-library unittest suite (38 tests)
```

Runtime files created on first use (not shipped): `residence_db.sqlite`,
`residence_app.log`, `reports/`, `__pycache__/`. Build outputs: `build/`,
`dist/`, `OfficialResidenceManager.spec`.

---

## 6. Troubleshooting

| Symptom | Fix |
| --- | --- |
| Sinhala text shows as boxes on Linux | Install Noto Sans Sinhala (`sudo apt install fonts-noto-core` or `fonts-noto-sinhala`), or install Iskoola Pota into `~/.local/share/fonts/`. Iskoola Pota is not bundled with this project for licensing reasons. |
| Sinhala vowel signs / conjuncts look slightly off on Linux | Tk 8.6 on X11 does not fully shape Sinhala with any font; run on Windows or print/open the HTML report in a browser for fully shaped text. |
| `ModuleNotFoundError: No module named 'tkinter'` (running from source) | Install Tk for your Python (`sudo apt install python3-tk` on Debian/Ubuntu; on Windows re-run the Python installer, choose **Modify** and enable **tcl/tk and IDLE**). |
| Built `.exe` shows “Failed to execute script 'app' … No module named 'tkinter'” | The Python used to build the `.exe` had no Tkinter, so PyInstaller could not bundle it. Re-run the Python installer → **Modify** → tick **tcl/tk and IDLE**, verify `py -3.8 -c "import tkinter"`, then rebuild with `build_windows7.bat`. |
| Splash shows an error and closes at start-up | The folder containing the app/exe is not writable, or the database file is damaged/locked. Check `residence_app.log`; move the `.exe` to a user-writable folder. |
| Built `.exe` fails on Windows 7 with a missing DLL / api-ms-win-crt error | Install the Universal C Runtime update (`KB2999226`) and `KB2533623`, and rebuild with Python 3.8.10 + PyInstaller 5.13.2 as described above. |
| Report does not open | A default web browser is not configured. Open the generated `.html` file from the `reports/` folder manually; check `Tools → Database Location` or `residence_app.log` for the folder. |
| Database is locked | Close other copies of the application (or DB browser tools) using the same `residence_db.sqlite`; the app waits up to 5 seconds on locks. |

---

## 7. Key design notes

* Only standard-library imports are used (`tkinter`, `sqlite3`, `datetime`,
  `pathlib`, `html`, `webbrowser`, `logging`, `unicodedata`, `re`, etc.).
* Code targets Python 3.8 (no `match`, no PEP 585/604 `.py`-evaluated generic
  annotations, no `removeprefix`), so it runs unchanged on 3.8.10 through
  current Python releases.
* One SQLite connection per `Database` instance with `PRAGMA foreign_keys = ON`
  and `busy_timeout = 5000`; writes are committed per operation and rolled back
  on error.
* All persistence/validation logic lives in `Database`; dialogs call
  `save_officer_data(...)` / `update_residence_with_history(...)` and then
  notify the controller, which refreshes every open screen.
* Unexpected errors are logged and shown as bilingual message boxes rather than
  crashing the application.
