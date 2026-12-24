# -*- coding: utf-8 -*-
"""SQLite data access layer for the Official Residence Management System.

The layer owns the schema, first-run sample data and all validation rules.
UI code talks only to :class:`Database` so that business rules (for example
archiving a departing officer) are enforced in one place.
"""

import sqlite3
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path


class AppError(Exception):
    """Base class for user-presentable errors."""


class ValidationError(AppError):
    """A form value is missing or invalid.  The message is bilingual."""


class DuplicateResidenceError(AppError):
    """A (hospital, official_residence) pair already exists."""


def today_str():
    return date.today().isoformat()


def clean_text(value):
    if value is None:
        return ""
    return str(value).strip()


def format_money(value):
    """Format an assessment value for an entry box (without the Rs. prefix)."""
    if value is None or value == "":
        return ""
    try:
        return "{:,.2f}".format(float(value))
    except (TypeError, ValueError):
        return str(value)


def validate_date_value(value, field_si, field_en, required=False):
    text = clean_text(value)
    if not text:
        if required:
            raise ValidationError(
                "{} අවශ්‍යයි.\n{} is required.".format(field_si, field_en)
            )
        return None
    try:
        parsed = datetime.strptime(text, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        parsed = None
    if parsed is None or parsed.isoformat() != text:
        raise ValidationError(
            "{} සඳහා වලංගු දිනයක් YYYY-MM-DD ආකාරයෙන් ලියන්න.\n"
            "Please enter a valid date for {} as YYYY-MM-DD.".format(field_si, field_en)
        )
    return parsed.isoformat()


def parse_money_value(value):
    """Parse an optional, non-negative currency amount into a float.

    Empty input is stored as NULL.  Commas, a leading ``Rs.`` or ``රු.`` are
    accepted so that values copied from documents can be pasted directly.
    """
    text = clean_text(value)
    if not text:
        return None
    compact = text.replace("Rs.", "").replace("රු.", "").replace(",", "").strip()
    try:
        amount = Decimal(compact)
    except (InvalidOperation, ValueError):
        raise ValidationError(
            "තක්සේරු වටිනාකම සංඛ්‍යාවක් ලෙස ලියන්න.\n"
            "Please enter the assessment value as a number."
        )
    if not amount.is_finite() or amount < 0:
        raise ValidationError(
            "තක්සේරු වටිනාකම ඍණ නොවන සංඛ්‍යාවක් විය යුතුය.\n"
            "Assessment value must be a non-negative number."
        )
    if amount > Decimal("999999999999.99"):
        raise ValidationError(
            "තක්සේරු වටිනාකම ඉතා විශාලය.\nAssessment value is too large."
        )
    amount = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return float(amount)


HOSPITAL_SEED = [
    "Colombo National Hospital",
    "Kandy National Hospital",
    "Galle Karapitiya Teaching Hospital",
    "Jaffna Teaching Hospital",
    "Anuradhapura Teaching Hospital",
    "Ratnapura Provincial Hospital",
]

# Each tuple: (hospital, official_residence, site_no, site, officer, designation,
#              residence_date, is_in_use, assessment_date, assessment_value,
#              charging_basis)
RESIDENCE_SEED = [
    ("Colombo National Hospital", "OR/CNH/01", "CNH-01", "Colombo 08",
     "Dr. Anura Perera", "Consultant Physician", "2021-03-15", 1,
     "2023-01-10", 285000.00, "Based on Assessment Value"),
    ("Colombo National Hospital", "OR/CNH/02", "CNH-02", "Colombo 08",
     None, None, None, 0,
     "2022-11-05", 240000.00, "Based on Assessment Value"),
    ("Colombo National Hospital", "OR/CNH/03", "CNH-03", "Colombo 07",
     "Dr. Malini Fernando", "Chief Medical Officer", "2022-07-01", 1,
     "2023-02-20", 310000.00, "Based on Assessment Value"),
    ("Colombo National Hospital", "OR/CNH/04", "CNH-04", "Colombo 08",
     None, None, None, 0,
     "2021-05-12", 265000.00, "Fixed Monthly Rental"),
    ("Kandy National Hospital", "OR/KNH/01", "KNH-01", "Kandy",
     "Dr. Sunil Jayasinghe", "Consultant Cardiologist", "2020-01-10", 1,
     "2022-12-15", 198000.00, "Based on Assessment Value"),
    ("Kandy National Hospital", "OR/KNH/02", "KNH-02", "Peradeniya",
     None, None, None, 0,
     "2022-08-15", 172500.00, "Based on Assessment Value"),
    ("Kandy National Hospital", "OR/KNH/03", "KNH-03", "Kandy",
     None, None, None, 0,
     None, None, "No Charge"),
    ("Galle Karapitiya Teaching Hospital", "OR/GKT/01", "GKT-01", "Galle",
     "Dr. Ruwan Wickramasinghe", "Consultant Orthopaedic Surgeon", "2022-02-01", 1,
     "2023-03-01", 175000.00, "Based on Assessment Value"),
    ("Galle Karapitiya Teaching Hospital", "OR/GKT/02", "GKT-02", "Unawatuna",
     None, None, None, 0,
     "2022-07-20", 160000.00, "Fixed Monthly Rental"),
    ("Jaffna Teaching Hospital", "OR/JTH/01", "JTH-01", "Jaffna",
     "Dr. K. Sivakumar", "Consultant Paediatrician", "2021-09-01", 1,
     "2023-01-25", 162000.00, "Based on Assessment Value"),
    ("Jaffna Teaching Hospital", "OR/JTH/02", "JTH-02", "Nallur",
     None, None, None, 0,
     None, None, "No Charge"),
    ("Anuradhapura Teaching Hospital", "OR/ATH/01", "ATH-01", "Anuradhapura",
     "Dr. Chaminda Herath", "Consultant Physician", "2019-11-20", 1,
     "2022-10-10", 148000.00, "Based on Assessment Value"),
    ("Anuradhapura Teaching Hospital", "OR/ATH/02", "ATH-02", "Anuradhapura",
     None, None, None, 0,
     "2021-09-01", 141000.00, "Fixed Annual Rental"),
    ("Ratnapura Provincial Hospital", "OR/RPH/01", "RPH-01", "Ratnapura",
     "Dr. Dilini Gunawardena", "Consultant Obstetrician", "2023-01-15", 1,
     "2023-04-01", 136000.00, "Based on Assessment Value"),
    ("Ratnapura Provincial Hospital", "OR/RPH/02", "RPH-02", "Ratnapura",
     None, None, None, 0,
     None, None, "No Charge"),
]

# Each tuple: (hospital, official_residence, officer, designation,
#              from_date, to_date, reason)
HISTORY_SEED = [
    ("Colombo National Hospital", "OR/CNH/01",
     "Dr. Piyal Weerasinghe", "Senior Registrar", "2015-05-01", "2021-02-28", "Transferred"),
    ("Colombo National Hospital", "OR/CNH/02",
     "Dr. Nimal Silva", "Consultant Surgeon", "2018-06-01", "2022-09-30", "Transferred"),
    ("Colombo National Hospital", "OR/CNH/03",
     "Dr. Rohan de Silva", "Consultant Anaesthetist", "2017-01-15", "2022-06-15", "Transferred"),
    ("Kandy National Hospital", "OR/KNH/01",
     "Dr. Nadeeka Bandara", "Consultant Physician", "2014-03-01", "2019-12-20", "Other"),
    ("Kandy National Hospital", "OR/KNH/02",
     "Mrs. Kumari Dissanayake", "Matron", "2016-04-01", "2021-12-31", "Retired"),
    ("Galle Karapitiya Teaching Hospital", "OR/GKT/01",
     "Dr. Sampath Ekanayake", "Consultant Surgeon", "2016-09-01", "2022-01-15", "Transferred"),
    ("Galle Karapitiya Teaching Hospital", "OR/GKT/02",
     "Mr. Priyantha Kumara", "Hospital Secretary", "2015-08-15", "2022-05-20", "Resigned"),
    ("Jaffna Teaching Hospital", "OR/JTH/01",
     "Dr. T. Rajan", "Consultant Surgeon", "2015-10-01", "2021-06-30", "Retired"),
    ("Anuradhapura Teaching Hospital", "OR/ATH/02",
     "Mr. S. Bandara", "Chief Administrative Officer", "2014-02-01", "2019-10-31", "Retired"),
    ("Ratnapura Provincial Hospital", "OR/RPH/01",
     "Dr. E. M. Wijesuriya", "Consultant Obstetrician", "2016-05-10", "2022-12-31", "Transferred"),
]

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS hospitals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS residences (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site_no TEXT,
    site TEXT,
    hospital TEXT NOT NULL,
    official_residence TEXT NOT NULL,
    officer_name TEXT,
    designation TEXT,
    residence_date TEXT,
    is_in_use INTEGER NOT NULL DEFAULT 0 CHECK (is_in_use IN (0, 1)),
    assessment_date TEXT,
    assessment_value REAL,
    charging_basis TEXT,
    UNIQUE (hospital, official_residence)
);

CREATE TABLE IF NOT EXISTS occupancy_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    residence_id INTEGER NOT NULL,
    officer_name TEXT,
    designation TEXT,
    from_date TEXT,
    to_date TEXT,
    reason TEXT,
    FOREIGN KEY (residence_id) REFERENCES residences (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_residences_hospital
    ON residences (hospital);
CREATE INDEX IF NOT EXISTS idx_history_residence
    ON occupancy_history (residence_id);
"""


class Database(object):
    """Owns one SQLite connection and exposes high-level operations."""

    def __init__(self, db_path):
        self.path = str(db_path)
        if self.path != ":memory:":
            Path(self.path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.execute("PRAGMA busy_timeout = 5000")
        self._create_schema()
        self._seed_if_empty()

    # -- connection / schema -------------------------------------------------
    def _create_schema(self):
        self.conn.executescript(SCHEMA_SQL)

    def close(self):
        try:
            self.conn.close()
        except sqlite3.Error:
            pass

    def _seed_if_empty(self):
        counts = [
            self.conn.execute("SELECT COUNT(*) FROM {}".format(table)).fetchone()[0]
            for table in ("hospitals", "residences", "occupancy_history")
        ]
        if any(counts):
            return
        with self.conn:
            for name in HOSPITAL_SEED:
                self.conn.execute("INSERT INTO hospitals (name) VALUES (?)", (name,))
            for item in RESIDENCE_SEED:
                self.conn.execute(
                    """
                    INSERT INTO residences
                        (hospital, official_residence, site_no, site, officer_name,
                         designation, residence_date, is_in_use, assessment_date,
                         assessment_value, charging_basis)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    item,
                )
            for item in HISTORY_SEED:
                hospital, official, officer, designation, from_date, to_date, reason = item
                row = self.conn.execute(
                    "SELECT id FROM residences WHERE hospital = ? AND official_residence = ?",
                    (hospital, official),
                ).fetchone()
                if row is not None:
                    self.conn.execute(
                        """
                        INSERT INTO occupancy_history
                            (residence_id, officer_name, designation, from_date, to_date, reason)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (row["id"], officer, designation, from_date, to_date, reason),
                    )

    # -- generic helpers -----------------------------------------------------
    @staticmethod
    def _row_to_dict(row):
        return dict(row) if row is not None else None

    def _fetchall_dicts(self, sql, params=()):
        return [dict(row) for row in self.conn.execute(sql, params).fetchall()]

    def _fetchone_dict(self, sql, params=()):
        return self._row_to_dict(self.conn.execute(sql, params).fetchone())

    @staticmethod
    def _limit(text, limit, field_si, field_en):
        if len(text) > limit:
            raise ValidationError(
                "{} අක්ෂර {} ට වඩා වැඩි විය නොහැක.\n"
                "{} must be {} characters or fewer.".format(field_si, limit, field_en, limit)
            )
        return text

    # -- hospitals / lookups -------------------------------------------------
    def list_hospitals(self):
        rows = self.conn.execute(
            "SELECT name FROM hospitals ORDER BY name COLLATE NOCASE, name"
        ).fetchall()
        return [row["name"] for row in rows]

    def hospital_exists(self, hospital):
        row = self.conn.execute(
            "SELECT 1 FROM hospitals WHERE name = ?", (hospital,)
        ).fetchone()
        return row is not None

    def get_counts(self, hospital=None):
        """Return total / vacant / occupied counts for all or one hospital."""
        hospital = clean_text(hospital)
        if hospital:
            row = self.conn.execute(
                """
                SELECT COUNT(*) AS total,
                       COALESCE(SUM(CASE WHEN is_in_use = 0 THEN 1 ELSE 0 END), 0) AS vacant,
                       COALESCE(SUM(CASE WHEN is_in_use = 1 THEN 1 ELSE 0 END), 0) AS occupied
                FROM residences WHERE hospital = ?
                """,
                (hospital,),
            ).fetchone()
        else:
            row = self.conn.execute(
                """
                SELECT COUNT(*) AS total,
                       COALESCE(SUM(CASE WHEN is_in_use = 0 THEN 1 ELSE 0 END), 0) AS vacant,
                       COALESCE(SUM(CASE WHEN is_in_use = 1 THEN 1 ELSE 0 END), 0) AS occupied
                FROM residences
                """
            ).fetchone()
        return {
            "total": int(row["total"] or 0),
            "vacant": int(row["vacant"] or 0),
            "occupied": int(row["occupied"] or 0),
        }

    def list_residences_by_hospital(self, hospital):
        return self._fetchall_dicts(
            """
            SELECT * FROM residences
            WHERE hospital = ?
            ORDER BY official_residence COLLATE NOCASE, official_residence, id
            """,
            (hospital,),
        )

    def list_all_residences(self):
        """Return every residence across all hospitals for the live overview."""
        return self._fetchall_dicts(
            """
            SELECT * FROM residences
            ORDER BY hospital COLLATE NOCASE, hospital,
                     official_residence COLLATE NOCASE, official_residence, id
            """
        )

    def list_residence_names(self, hospital):
        rows = self.conn.execute(
            """
            SELECT official_residence FROM residences
            WHERE hospital = ?
            ORDER BY official_residence COLLATE NOCASE, official_residence, id
            """,
            (hospital,),
        ).fetchall()
        return [row["official_residence"] for row in rows]

    def get_residence(self, residence_id):
        try:
            residence_id = int(residence_id)
        except (TypeError, ValueError):
            return None
        return self._fetchone_dict(
            "SELECT * FROM residences WHERE id = ?", (residence_id,)
        )

    def get_residence_by_pair(self, hospital, official_residence):
        return self._fetchone_dict(
            "SELECT * FROM residences WHERE hospital = ? AND official_residence = ?",
            (clean_text(hospital), clean_text(official_residence)),
        )

    # -- add / delete --------------------------------------------------------
    def add_residence(self, hospital, official_residence):
        """Insert a minimal, vacant residence.  Returns the new row id."""
        hospital = clean_text(hospital)
        official = clean_text(official_residence)
        if not hospital:
            raise ValidationError(
                "රෝහල තෝරන්න.\nPlease select a hospital."
            )
        if not self.hospital_exists(hospital):
            raise ValidationError(
                "තෝරාගත් රෝහල වලංගු නොවේ.\nThe selected hospital is not valid."
            )
        if not official:
            raise ValidationError(
                "නිල නිවාසයේ නම හෝ අංකය ඇතුළත් කරන්න.\n"
                "Please enter the official residence name or number."
            )
        self._limit(official, 100, "නිල නිවාසය", "Official residence")
        if self.get_residence_by_pair(hospital, official) is not None:
            raise DuplicateResidenceError(
                "මෙම රෝහල සඳහා මෙම නිල නිවාසය දැනටමත් පවතී.\n"
                "This official residence already exists for the selected hospital."
            )
        try:
            with self.conn:
                cur = self.conn.execute(
                    """
                    INSERT INTO residences (hospital, official_residence, is_in_use)
                    VALUES (?, ?, 0)
                    """,
                    (hospital, official),
                )
                return int(cur.lastrowid)
        except sqlite3.IntegrityError:
            raise DuplicateResidenceError(
                "මෙම රෝහල සඳහා මෙම නිල නිවාසය දැනටමත් පවතී.\n"
                "This official residence already exists for the selected hospital."
            )

    def delete_residence(self, residence_id):
        """Delete a residence; occupancy_history rows cascade automatically."""
        try:
            residence_id = int(residence_id)
        except (TypeError, ValueError):
            return False
        with self.conn:
            cur = self.conn.execute("DELETE FROM residences WHERE id = ?", (residence_id,))
            return cur.rowcount > 0

    # -- validation / normalisation -----------------------------------------
    def _prepare_residence_data(self, data, existing=None):
        """Validate user data and return a normalised column dictionary."""
        hospital = clean_text(data.get("hospital"))
        official = clean_text(data.get("official_residence"))
        if not hospital:
            raise ValidationError("රෝහල තෝරන්න.\nPlease select a hospital.")
        if not self.hospital_exists(hospital):
            raise ValidationError(
                "තෝරාගත් රෝහල වලංගු නොවේ.\nThe selected hospital is not valid."
            )
        if not official:
            raise ValidationError(
                "නිල නිවාසය තෝරන්න හෝ නව නමක් ලියන්න.\n"
                "Please select an official residence or type a new name."
            )
        self._limit(hospital, 100, "රෝහල", "Hospital")
        self._limit(official, 100, "නිල නිවාසය", "Official residence")

        site_no = self._limit(clean_text(data.get("site_no")), 60, "ස්ථාන අංකය", "Site No.")
        site = self._limit(clean_text(data.get("site")), 120, "ස්ථානය", "Site")
        officer = self._limit(
            clean_text(data.get("officer_name")), 150,
            "පදිංචි නිලධාරියාගේ නම", "Officer name",
        )
        designation = self._limit(
            clean_text(data.get("designation")), 150, "තනතුර", "Designation"
        )
        charging_basis = self._limit(
            clean_text(data.get("charging_basis")), 120,
            "අය කිරීමේ පදනම", "Charging basis",
        )

        try:
            is_in_use = int(data.get("is_in_use", 0))
        except (TypeError, ValueError):
            is_in_use = -1
        if is_in_use not in (0, 1):
            raise ValidationError(
                "භාවිතයේ තිබේද යන්න තෝරන්න.\n"
                "Please choose Yes or No for In Use."
            )

        residence_date = validate_date_value(
            data.get("residence_date"), "පදිංචි වූ දිනය", "residence date",
            required=bool(is_in_use == 1),
        )
        assessment_date = validate_date_value(
            data.get("assessment_date"), "තක්සේරු කළ දිනය", "assessment date",
            required=False,
        )
        assessment_value = parse_money_value(data.get("assessment_value"))

        if is_in_use == 1:
            if not officer:
                raise ValidationError(
                    "පදිංචි නිලධාරියාගේ නම අවශ්‍යයි.\nOfficer name is required when occupied."
                )
            if not designation:
                raise ValidationError(
                    "තනතුර අවශ්‍යයි.\nDesignation is required when occupied."
                )
        else:
            # A vacant residence has no current occupant.
            officer = ""
            designation = ""
            residence_date = None

        return {
            "site_no": site_no or None,
            "site": site or None,
            "hospital": hospital,
            "official_residence": official,
            "officer_name": officer or None,
            "designation": designation or None,
            "residence_date": residence_date,
            "is_in_use": is_in_use,
            "assessment_date": assessment_date,
            "assessment_value": assessment_value,
            "charging_basis": charging_basis or None,
        }

    def _archive_occupant(self, existing, to_date, reason):
        """Insert the previous occupant into occupancy_history (no commit)."""
        self.conn.execute(
            """
            INSERT INTO occupancy_history
                (residence_id, officer_name, designation, from_date, to_date, reason)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                existing["id"],
                existing.get("officer_name"),
                existing.get("designation"),
                existing.get("residence_date"),
                to_date,
                reason,
            ),
        )

    @staticmethod
    def _check_dispatch_date(dispatch_date, existing):
        if existing.get("residence_date") and dispatch_date < existing["residence_date"]:
            raise ValidationError(
                "පිටවූ දිනය පදිංචි වූ දිනයට පෙර විය නොහැක.\n"
                "The dispatch date cannot be earlier than the residence date."
            )

    @staticmethod
    def _update_params(record):
        return (
            record["site_no"],
            record["site"],
            record["officer_name"],
            record["designation"],
            record["residence_date"],
            record["is_in_use"],
            record["assessment_date"],
            record["assessment_value"],
            record["charging_basis"],
        )

    # -- main write operations -----------------------------------------------
    def save_officer_data(self, data):
        """Update the matching (hospital, official_residence) row or insert it.

        Returns ``(residence_id, created)``.  If an occupied residence is set
        to vacant, the previous occupant is archived using the optional
        ``dispatch_date`` / ``dispatch_reason`` values (today / Other by
        default).
        """
        try:
            with self.conn:
                existing = self.get_residence_by_pair(
                    data.get("hospital"), data.get("official_residence")
                )
                record = self._prepare_residence_data(data, existing=existing)
                if existing is not None:
                    leaving = (
                        int(existing["is_in_use"]) == 1
                        and record["is_in_use"] == 0
                        and bool(clean_text(existing.get("officer_name")))
                    )
                    if leaving:
                        dispatch_date = validate_date_value(
                            data.get("dispatch_date") or today_str(),
                            "පිටවූ දිනය", "dispatch date", required=True,
                        )
                        self._check_dispatch_date(dispatch_date, existing)
                        reason = clean_text(data.get("dispatch_reason")) or "Other"
                        self._archive_occupant(existing, dispatch_date, reason)
                    self.conn.execute(
                        """
                        UPDATE residences
                        SET site_no = ?, site = ?, officer_name = ?, designation = ?,
                            residence_date = ?, is_in_use = ?, assessment_date = ?,
                            assessment_value = ?, charging_basis = ?
                        WHERE id = ?
                        """,
                        self._update_params(record) + (existing["id"],),
                    )
                    return int(existing["id"]), False

                cur = self.conn.execute(
                    """
                    INSERT INTO residences
                        (site_no, site, hospital, official_residence, officer_name,
                         designation, residence_date, is_in_use, assessment_date,
                         assessment_value, charging_basis)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record["site_no"], record["site"], record["hospital"],
                        record["official_residence"], record["officer_name"],
                        record["designation"], record["residence_date"],
                        record["is_in_use"], record["assessment_date"],
                        record["assessment_value"], record["charging_basis"],
                    ),
                )
                return int(cur.lastrowid), True
        except sqlite3.IntegrityError:
            raise DuplicateResidenceError(
                "මෙම රෝහල සහ නිල නිවාසය යුගලය දැනටමත් පවතී.\n"
                "This hospital and official residence pair already exists."
            )

    def update_residence_with_history(self, residence_id, data):
        """Save the Edit Residence form, archiving a dispatched occupant.

        ``data`` contains the editable fields plus ``dispatch_date`` and
        ``dispatch_reason`` for an occupied-to-vacant transition.
        """
        try:
            with self.conn:
                existing = self.get_residence(residence_id)
                if existing is None:
                    raise ValidationError(
                        "සංස්කරණය කිරීමට නිල නිවාසය හමු නොවීය.\n"
                        "The residence to edit was not found."
                    )
                merged = dict(existing)
                for key in (
                    "site_no", "site", "officer_name", "designation",
                    "residence_date", "is_in_use", "assessment_date",
                    "assessment_value", "charging_basis",
                ):
                    if key in data:
                        merged[key] = data.get(key)
                # Hospital / residence identity cannot be changed in this form.
                merged["hospital"] = existing["hospital"]
                merged["official_residence"] = existing["official_residence"]
                record = self._prepare_residence_data(merged, existing=existing)

                leaving = (
                    int(existing["is_in_use"]) == 1
                    and record["is_in_use"] == 0
                    and bool(clean_text(existing.get("officer_name")))
                )
                if leaving:
                    dispatch_date = validate_date_value(
                        data.get("dispatch_date") or today_str(),
                        "පිටවූ දිනය", "dispatch date", required=True,
                    )
                    self._check_dispatch_date(dispatch_date, existing)
                    reason = clean_text(data.get("dispatch_reason")) or "Other"
                    self._archive_occupant(existing, dispatch_date, reason)

                self.conn.execute(
                    """
                    UPDATE residences
                    SET site_no = ?, site = ?, officer_name = ?, designation = ?,
                        residence_date = ?, is_in_use = ?, assessment_date = ?,
                        assessment_value = ?, charging_basis = ?
                    WHERE id = ?
                    """,
                    self._update_params(record) + (int(existing["id"]),),
                )
                return int(existing["id"])
        except sqlite3.IntegrityError:
            raise DuplicateResidenceError(
                "මෙම රෝහල සහ නිල නිවාසය යුගලය දැනටමත් පවතී.\n"
                "This hospital and official residence pair already exists."
            )

    # -- history -------------------------------------------------------------
    def get_history(self, residence_id):
        return self._fetchall_dicts(
            """
            SELECT * FROM occupancy_history
            WHERE residence_id = ?
            ORDER BY COALESCE(to_date, '') DESC, id DESC
            """,
            (int(residence_id),),
        )

    def count_history(self, residence_id):
        row = self.conn.execute(
            "SELECT COUNT(*) FROM occupancy_history WHERE residence_id = ?",
            (int(residence_id),),
        ).fetchone()
        return int(row[0] or 0)
