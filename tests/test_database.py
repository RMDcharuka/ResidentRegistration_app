# -*- coding: utf-8 -*-
"""Standard-library unit tests for the data layer, reports and config.

Run from the project folder with:

    python -m unittest discover -s tests -v
"""

import os
import shutil
import sqlite3
import tempfile
import unittest
from datetime import datetime

from residence_app import config
from residence_app.database import (
    Database,
    DuplicateResidenceError,
    ValidationError,
    format_money,
    parse_money_value,
    today_str,
    validate_date_value,
)
from residence_app.reports import (
    build_history_report_html,
    build_overview_report_html,
    write_history_report,
    write_overview_report,
)


class DatabaseTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="residence_test_")
        self.db_path = os.path.join(self.temp_dir, "test.sqlite")
        self.db = Database(self.db_path)

    def tearDown(self):
        self.db.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)


class SeedAndSchemaTests(DatabaseTestCase):
    def test_seed_counts(self):
        self.assertEqual(len(self.db.list_hospitals()), 6)
        self.assertEqual(
            self.db.get_counts(), {"total": 15, "vacant": 8, "occupied": 7}
        )
        total_history = sum(
            self.db.count_history(record["id"])
            for record in self._all_residences()
        )
        self.assertEqual(total_history, 10)

    def test_hospitals_are_preloaded_and_unique(self):
        hospitals = self.db.list_hospitals()
        self.assertIn("Colombo National Hospital", hospitals)
        self.assertEqual(len(hospitals), len(set(hospitals)))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.conn.execute(
                "INSERT INTO hospitals (name) VALUES (?)",
                ("Colombo National Hospital",),
            )
        self.db.conn.rollback()

    def test_exact_residences_columns(self):
        columns = [
            row["name"]
            for row in self.db.conn.execute("PRAGMA table_info(residences)").fetchall()
        ]
        self.assertEqual(
            columns,
            [
                "id", "site_no", "site", "hospital", "official_residence",
                "officer_name", "designation", "residence_date", "is_in_use",
                "assessment_date", "assessment_value", "charging_basis",
            ],
        )

    def test_occupancy_history_columns_and_foreign_key(self):
        columns = [
            row["name"]
            for row in self.db.conn.execute(
                "PRAGMA table_info(occupancy_history)"
            ).fetchall()
        ]
        self.assertEqual(
            columns,
            [
                "id", "residence_id", "officer_name", "designation",
                "from_date", "to_date", "reason",
            ],
        )
        fks = self.db.conn.execute(
            "PRAGMA foreign_key_list(occupancy_history)"
        ).fetchall()
        self.assertEqual(len(fks), 1)
        self.assertEqual(fks[0]["table"], "residences")
        self.assertEqual(fks[0]["on_delete"], "CASCADE")

    def test_unique_hospital_residence_pair(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.conn.execute(
                "INSERT INTO residences (hospital, official_residence) VALUES (?, ?)",
                ("Colombo National Hospital", "OR/CNH/01"),
            )
        self.db.conn.rollback()

    def test_seed_runs_only_once(self):
        self.db.close()
        reopened = Database(self.db_path)
        try:
            self.assertEqual(reopened.get_counts()["total"], 15)
        finally:
            reopened.close()
        self.db = Database(self.db_path)

    def test_list_all_residences_covers_every_hospital(self):
        records = self.db.list_all_residences()
        self.assertEqual(len(records), 15)
        self.assertEqual(
            {record["hospital"] for record in records},
            set(self.db.list_hospitals()),
        )
        keys = [
            (record["hospital"].casefold(),
             record["official_residence"].casefold(), record["id"])
            for record in records
        ]
        self.assertEqual(keys, sorted(keys))
        new_id = self.db.add_residence("Ratnapura Provincial Hospital", "OR/RPH/09")
        self.assertIn(new_id, [record["id"] for record in self.db.list_all_residences()])

    def test_hospital_filtered_counts(self):
        self.assertEqual(
            self.db.get_counts("Colombo National Hospital"),
            {"total": 4, "vacant": 2, "occupied": 2},
        )
        self.assertEqual(
            self.db.get_counts("Kandy National Hospital"),
            {"total": 3, "vacant": 2, "occupied": 1},
        )

    def _all_residences(self):
        hospitals = self.db.list_hospitals()
        records = []
        for hospital in hospitals:
            records.extend(self.db.list_residences_by_hospital(hospital))
        return records


class AddAndDeleteTests(DatabaseTestCase):
    def test_add_residence_is_vacant(self):
        new_id = self.db.add_residence("Colombo National Hospital", "OR/CNH/05")
        record = self.db.get_residence(new_id)
        self.assertEqual(record["is_in_use"], 0)
        self.assertEqual(record["official_residence"], "OR/CNH/05")
        self.assertEqual(
            self.db.get_counts("Colombo National Hospital"),
            {"total": 5, "vacant": 3, "occupied": 2},
        )

    def test_add_residence_trims_values(self):
        new_id = self.db.add_residence("  Kandy National Hospital ", "  OR/KNH/99  ")
        record = self.db.get_residence(new_id)
        self.assertEqual(record["hospital"], "Kandy National Hospital")
        self.assertEqual(record["official_residence"], "OR/KNH/99")

    def test_add_duplicate_raises_clean_error(self):
        with self.assertRaises(DuplicateResidenceError):
            self.db.add_residence("Colombo National Hospital", "OR/CNH/01")
        # Same residence name under a different hospital is allowed.
        new_id = self.db.add_residence("Kandy National Hospital", "OR/CNH/01")
        self.assertTrue(new_id)

    def test_add_requires_valid_hospital_and_name(self):
        with self.assertRaises(ValidationError):
            self.db.add_residence("", "OR/X/01")
        with self.assertRaises(ValidationError):
            self.db.add_residence("Unknown Hospital", "OR/X/01")
        with self.assertRaises(ValidationError):
            self.db.add_residence("Colombo National Hospital", "   ")

    def test_delete_cascades_history(self):
        record = self.db.get_residence_by_pair(
            "Colombo National Hospital", "OR/CNH/01"
        )
        self.assertEqual(self.db.count_history(record["id"]), 1)
        self.assertTrue(self.db.delete_residence(record["id"]))
        self.assertIsNone(self.db.get_residence(record["id"]))
        self.assertEqual(self.db.count_history(record["id"]), 0)
        leftover = self.db.conn.execute(
            "SELECT COUNT(*) FROM occupancy_history WHERE residence_id = ?",
            (record["id"],),
        ).fetchone()[0]
        self.assertEqual(leftover, 0)

    def test_delete_missing_returns_false(self):
        self.assertFalse(self.db.delete_residence(999999))


class OfficerDataTests(DatabaseTestCase):
    def _base_payload(self, **overrides):
        payload = {
            "site_no": "CNH-05",
            "site": "Colombo 08",
            "hospital": "Colombo National Hospital",
            "official_residence": "OR/CNH/05",
            "officer_name": "Dr. New Officer",
            "designation": "Consultant Surgeon",
            "residence_date": "2024-01-15",
            "is_in_use": 1,
            "assessment_date": "2024-02-01",
            "assessment_value": "Rs. 123,456.78",
            "charging_basis": "Based on Assessment Value",
        }
        payload.update(overrides)
        return payload

    def test_insert_new_pair(self):
        new_id, created = self.db.save_officer_data(self._base_payload())
        self.assertTrue(created)
        record = self.db.get_residence(new_id)
        self.assertEqual(record["officer_name"], "Dr. New Officer")
        self.assertEqual(record["is_in_use"], 1)
        self.assertAlmostEqual(record["assessment_value"], 123456.78)
        self.assertEqual(self.db.get_counts()["total"], 16)

    def test_update_matching_pair_does_not_duplicate(self):
        existing = self.db.get_residence_by_pair(
            "Colombo National Hospital", "OR/CNH/01"
        )
        payload = self._base_payload(
            official_residence="OR/CNH/01",
            officer_name="Dr. Updated Officer",
            designation="Senior Consultant",
        )
        updated_id, created = self.db.save_officer_data(payload)
        self.assertFalse(created)
        self.assertEqual(updated_id, existing["id"])
        self.assertEqual(self.db.get_counts()["total"], 15)
        record = self.db.get_residence(existing["id"])
        self.assertEqual(record["officer_name"], "Dr. Updated Officer")
        self.assertEqual(record["designation"], "Senior Consultant")
        self.assertEqual(record["residence_date"], "2024-01-15")
        # Updating an occupied record without vacating it adds no history.
        self.assertEqual(self.db.count_history(existing["id"]), 1)

    def test_occupied_to_vacant_archives_previous_occupant(self):
        existing = self.db.get_residence_by_pair(
            "Colombo National Hospital", "OR/CNH/01"
        )
        payload = self._base_payload(
            official_residence="OR/CNH/01",
            is_in_use=0,
            dispatch_date="2024-06-30",
            dispatch_reason="Retired",
        )
        updated_id, created = self.db.save_officer_data(payload)
        self.assertFalse(created)
        self.assertEqual(updated_id, existing["id"])
        record = self.db.get_residence(existing["id"])
        self.assertEqual(record["is_in_use"], 0)
        self.assertIsNone(record["officer_name"])
        self.assertIsNone(record["designation"])
        self.assertIsNone(record["residence_date"])
        history = self.db.get_history(existing["id"])
        self.assertEqual(len(history), 2)
        newest = history[0]
        self.assertEqual(newest["officer_name"], "Dr. Anura Perera")
        self.assertEqual(newest["designation"], "Consultant Physician")
        self.assertEqual(newest["from_date"], "2021-03-15")
        self.assertEqual(newest["to_date"], "2024-06-30")
        self.assertEqual(newest["reason"], "Retired")

    def test_occupied_to_vacant_uses_default_dispatch(self):
        existing = self.db.get_residence_by_pair(
            "Jaffna Teaching Hospital", "OR/JTH/01"
        )
        payload = self._base_payload(
            hospital="Jaffna Teaching Hospital",
            official_residence="OR/JTH/01",
            is_in_use=0,
        )
        self.db.save_officer_data(payload)
        history = self.db.get_history(existing["id"])
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["to_date"], today_str())
        self.assertEqual(history[0]["reason"], "Other")

    def test_dispatch_date_cannot_precede_residence_date(self):
        existing = self.db.get_residence_by_pair(
            "Colombo National Hospital", "OR/CNH/01"
        )
        payload = self._base_payload(
            official_residence="OR/CNH/01",
            is_in_use=0,
            dispatch_date="2020-01-01",
            dispatch_reason="Transferred",
        )
        with self.assertRaises(ValidationError):
            self.db.save_officer_data(payload)
        record = self.db.get_residence(existing["id"])
        self.assertEqual(record["is_in_use"], 1)
        self.assertEqual(self.db.count_history(existing["id"]), 1)

    def test_occupied_requires_officer_designation_and_residence_date(self):
        for field in ("officer_name", "designation", "residence_date"):
            payload = self._base_payload(official_residence="OR/NEW/VALID")
            payload[field] = ""
            with self.assertRaises(ValidationError):
                self.db.save_officer_data(payload)
        self.assertIsNone(
            self.db.get_residence_by_pair(
                "Colombo National Hospital", "OR/NEW/VALID"
            )
        )

    def test_vacant_record_clears_officer_fields(self):
        new_id, _ = self.db.save_officer_data(
            self._base_payload(
                official_residence="OR/CNH/09",
                is_in_use=0,
                officer_name="Should Be Cleared",
                designation="Should Be Cleared",
                residence_date="2024-01-01",
            )
        )
        record = self.db.get_residence(new_id)
        self.assertEqual(record["is_in_use"], 0)
        self.assertIsNone(record["officer_name"])
        self.assertIsNone(record["designation"])
        self.assertIsNone(record["residence_date"])

    def test_optional_assessment_fields_may_be_blank(self):
        payload = self._base_payload(
            official_residence="OR/CNH/10",
            assessment_date="",
            assessment_value="",
            charging_basis="No Charge",
        )
        new_id, _ = self.db.save_officer_data(payload)
        record = self.db.get_residence(new_id)
        self.assertIsNone(record["assessment_date"])
        self.assertIsNone(record["assessment_value"])


class EditHistoryTests(DatabaseTestCase):
    def test_update_fields_without_dispatch(self):
        record = self.db.get_residence_by_pair(
            "Kandy National Hospital", "OR/KNH/01"
        )
        updated_id = self.db.update_residence_with_history(
            record["id"],
            {
                "site_no": "KNH-01A",
                "site": "Kandy Town",
                "officer_name": "Dr. Sunil Jayasinghe",
                "designation": "Senior Consultant Cardiologist",
                "residence_date": "2020-01-10",
                "is_in_use": 1,
                "assessment_date": "2024-01-01",
                "assessment_value": "200,000",
                "charging_basis": "Fixed Annual Rental",
            },
        )
        self.assertEqual(updated_id, record["id"])
        updated = self.db.get_residence(record["id"])
        self.assertEqual(updated["site_no"], "KNH-01A")
        self.assertEqual(updated["designation"], "Senior Consultant Cardiologist")
        self.assertAlmostEqual(updated["assessment_value"], 200000.0)
        self.assertEqual(self.db.count_history(record["id"]), 1)

    def test_dispatch_archives_and_clears(self):
        record = self.db.get_residence_by_pair(
            "Kandy National Hospital", "OR/KNH/01"
        )
        self.db.update_residence_with_history(
            record["id"],
            {
                "site_no": "KNH-01",
                "site": "Kandy",
                "officer_name": "Dr. Sunil Jayasinghe",
                "designation": "Consultant Cardiologist",
                "residence_date": "2020-01-10",
                "is_in_use": 0,
                "assessment_date": "2022-12-15",
                "assessment_value": "198,000",
                "charging_basis": "Based on Assessment Value",
                "dispatch_date": "2024-05-31",
                "dispatch_reason": "Transferred",
            },
        )
        updated = self.db.get_residence(record["id"])
        self.assertEqual(updated["is_in_use"], 0)
        self.assertIsNone(updated["officer_name"])
        history = self.db.get_history(record["id"])
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["officer_name"], "Dr. Sunil Jayasinghe")
        self.assertEqual(history[0]["to_date"], "2024-05-31")
        self.assertEqual(history[0]["reason"], "Transferred")
        # Kandy seeded 3 residences with 1 occupant (OR/KNH/01); after the
        # dispatch all three are vacant.
        self.assertEqual(
            self.db.get_counts("Kandy National Hospital"),
            {"total": 3, "vacant": 3, "occupied": 0},
        )

    def test_dispatch_validation_leaves_record_untouched(self):
        record = self.db.get_residence_by_pair(
            "Colombo National Hospital", "OR/CNH/03"
        )
        with self.assertRaises(ValidationError):
            self.db.update_residence_with_history(
                record["id"],
                {
                    "officer_name": "Dr. Malini Fernando",
                    "designation": "Chief Medical Officer",
                    "residence_date": "2022-07-01",
                    "is_in_use": 0,
                    "dispatch_date": "2021-12-31",
                    "dispatch_reason": "Other",
                },
            )
        still_there = self.db.get_residence(record["id"])
        self.assertEqual(still_there["is_in_use"], 1)
        self.assertEqual(still_there["officer_name"], "Dr. Malini Fernando")
        self.assertEqual(self.db.count_history(record["id"]), 1)

    def test_occupying_a_vacant_record_adds_no_history(self):
        record = self.db.get_residence_by_pair(
            "Colombo National Hospital", "OR/CNH/02"
        )
        self.db.update_residence_with_history(
            record["id"],
            {
                "site_no": "CNH-02",
                "site": "Colombo 08",
                "officer_name": "Dr. Nimal Silva",
                "designation": "Consultant Surgeon",
                "residence_date": "2024-01-01",
                "is_in_use": 1,
                "assessment_date": "2022-11-05",
                "assessment_value": "240000",
                "charging_basis": "Based on Assessment Value",
            },
        )
        updated = self.db.get_residence(record["id"])
        self.assertEqual(updated["is_in_use"], 1)
        self.assertEqual(updated["officer_name"], "Dr. Nimal Silva")
        self.assertEqual(self.db.count_history(record["id"]), 1)


class ValidationHelperTests(unittest.TestCase):
    def test_parse_money_value(self):
        self.assertIsNone(parse_money_value(""))
        self.assertIsNone(parse_money_value("   "))
        self.assertEqual(parse_money_value("1000"), 1000.0)
        self.assertEqual(parse_money_value("Rs. 1,250.50"), 1250.5)
        self.assertEqual(parse_money_value("රු. 500"), 500.0)
        self.assertEqual(parse_money_value("12.345"), 12.35)
        with self.assertRaises(ValidationError):
            parse_money_value("-5")
        with self.assertRaises(ValidationError):
            parse_money_value("abc")
        with self.assertRaises(ValidationError):
            parse_money_value("NaN")

    def test_format_money(self):
        self.assertEqual(format_money(None), "")
        self.assertEqual(format_money(285000), "285,000.00")
        self.assertEqual(format_money(12.5), "12.50")

    def test_validate_date_value(self):
        self.assertIsNone(validate_date_value("", "දිනය", "date"))
        self.assertEqual(
            validate_date_value("2024-02-29", "දිනය", "date"), "2024-02-29"
        )
        for bad in ("2024-02-30", "2024-2-9", "29/02/2024", "2024-13-01"):
            with self.assertRaises(ValidationError):
                validate_date_value(bad, "දිනය", "date")
        with self.assertRaises(ValidationError):
            validate_date_value("", "දිනය", "date", required=True)


class ReportTests(DatabaseTestCase):
    def test_report_is_utf8_html_with_escaped_values(self):
        record = self.db.get_residence_by_pair(
            "Colombo National Hospital", "OR/CNH/01"
        )
        history = self.db.get_history(record["id"])
        document = build_history_report_html(
            record, history, generated_at=__import__("datetime").datetime(2024, 5, 1, 9, 30)
        )
        self.assertIn('<meta charset="utf-8">', document)
        self.assertIn("window.print()", document)
        self.assertIn("OR/CNH/01", document)
        self.assertIn("Dr. Piyal Weerasinghe", document)
        self.assertIn("Transferred / ස්ථාන මාරුව", document)
        self.assertIn("Total past occupants: 1", document)
        self.assertIn("2024-05-01 09:30:00", document)

    def test_report_escapes_html_in_data(self):
        record = {
            "id": 5, "official_residence": "<script>alert(1)</script>",
            "hospital": "A & B Hospital", "is_in_use": 0,
            "site_no": None, "site": None,
        }
        document = build_history_report_html(
            record,
            [{"officer_name": "<b>X</b>", "designation": "D", "from_date": "2020-01-01",
              "to_date": "2021-01-01", "reason": "Other"}],
        )
        self.assertNotIn("<script>alert(1)</script>", document)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", document)
        self.assertIn("A &amp; B Hospital", document)
        self.assertIn("&lt;b&gt;X&lt;/b&gt;", document)

    def test_report_for_empty_history(self):
        document = build_history_report_html(
            {"id": 1, "official_residence": "OR/X", "hospital": "H", "is_in_use": 0},
            [],
        )
        self.assertIn("No past occupants recorded", document)
        self.assertIn("Total past occupants: 0", document)

    def test_write_history_report_creates_utf8_file(self):
        record = self.db.get_residence_by_pair(
            "Colombo National Hospital", "OR/CNH/01"
        )
        path = write_history_report(
            os.path.join(self.temp_dir, "reports"), record,
            self.db.get_history(record["id"]),
        )
        self.assertTrue(os.path.exists(path))
        self.assertTrue(path.endswith(".html"))
        with open(path, "r", encoding="utf-8") as handle:
            content = handle.read()
        self.assertIn("Dr. Piyal Weerasinghe", content)

    def test_overview_report_contains_all_hospital_tables(self):
        records = self.db.list_all_residences()
        counts = self.db.get_counts()
        document = build_overview_report_html(
            records, counts=counts, generated_at=datetime(2024, 5, 2, 10, 15),
        )
        self.assertIn('<meta charset="utf-8">', document)
        self.assertIn("window.print()", document)
        self.assertIn("All Residences Overview Report", document)
        self.assertIn("Hospital Summary", document)
        for hospital in self.db.list_hospitals():
            self.assertIn(hospital, document)
        for record in records:
            self.assertIn(record["official_residence"], document)
        self.assertIn("OR/CNH/01", document)
        self.assertIn("OR/RPH/02", document)
        self.assertIn("2024-05-02 10:15:00", document)
        # Summary counts: 15 total / 8 vacant / 7 occupied
        self.assertIn(">15<", document)
        self.assertIn(">8<", document)
        self.assertIn(">7<", document)

    def test_overview_report_escapes_html_and_handles_empty(self):
        records = [
            {"id": 1, "hospital": "A & B Hospital", "official_residence": "<b>R1</b>",
             "site_no": None, "site": None, "officer_name": "<script>x</script>",
             "designation": None, "is_in_use": 1},
            {"id": 2, "hospital": "A & B Hospital", "official_residence": "R2",
             "site_no": None, "site": None, "officer_name": None,
             "designation": None, "is_in_use": 0},
        ]
        document = build_overview_report_html(records)
        self.assertNotIn("<script>x</script>", document)
        self.assertNotIn("<b>R1</b>", document)
        self.assertIn("A &amp; B Hospital", document)
        self.assertIn("&lt;b&gt;R1&lt;/b&gt;", document)
        self.assertIn("&lt;script&gt;x&lt;/script&gt;", document)
        empty = build_overview_report_html([], counts={"total": 0, "vacant": 0, "occupied": 0})
        self.assertIn("No residences recorded", empty)
        self.assertIn("No data available", empty)

    def test_write_overview_report_creates_utf8_file(self):
        path = write_overview_report(
            os.path.join(self.temp_dir, "reports"),
            self.db.list_all_residences(),
            counts=self.db.get_counts(),
            generated_at=datetime(2024, 5, 2, 10, 15, 30),
        )
        self.assertTrue(os.path.exists(path))
        self.assertTrue(os.path.basename(path).startswith("all_residences_overview_"))
        self.assertTrue(path.endswith(".html"))
        with open(path, "r", encoding="utf-8") as handle:
            content = handle.read()
        self.assertIn("Galle Karapitiya Teaching Hospital", content)
        self.assertIn("Dr. Anura Perera", content)
        self.assertNotIn("<script>x</script>", content)


class ConfigTests(unittest.TestCase):
    def test_font_family_depends_on_platform(self):
        self.assertEqual(config.choose_font_family("nt"), "Iskoola Pota")
        self.assertEqual(config.choose_font_family("posix"), "Noto Sans Sinhala")

    def test_reason_labels(self):
        self.assertEqual(config.format_reason("Retired"), "Retired / විශ්‍රාම")
        self.assertEqual(config.format_reason("Other"), "Other / වෙනත්")
        self.assertEqual(config.format_reason(None), "—")
        self.assertEqual(config.format_reason_short("Transferred"), "Transferred / මාරුව")


if __name__ == "__main__":
    unittest.main()
