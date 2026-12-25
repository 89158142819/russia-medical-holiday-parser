import json
import tempfile
import unittest
from pathlib import Path

from parser.holiday_schedule_export import load_confirmed_records, export_excel


class HolidayScheduleExportTests(unittest.TestCase):
    def test_only_confirmed_sources_and_non_doctors_offices_are_exported(self):
        rows = [
            {"region":"Тест","city":"Город","clinic":"Клиника А","branch":"Филиал 1","schedule":"02.01 — 09:00–18:00","source":"https://clinic.example/holiday","checked":"2026-12-25"},
            {"region":"Тест","city":"Город","clinic":"Врачебный кабинет","branch":"","schedule":"02.01 — 09:00–18:00","source":"https://clinic.example/holiday","checked":"2026-12-25"},
            {"region":"Тест","city":"Город","clinic":"Клиника без источника","schedule":"02.01 — 09:00–18:00","source":"","checked":"2026-12-25"},
            {"region":"Тест","city":"Город","clinic":"Госпиталь","branch":"Стационар","schedule":"Круглосуточно, в том числе 31.12–10.01","source":"https://hospital.example/holiday","checked":"2026-12-25"},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "rows.json"
            source.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
            result = load_confirmed_records(str(source))
            self.assertEqual(len(result), 2)
            self.assertEqual({row["Клиника"] for row in result}, {"Клиника А", "Госпиталь"})
            output = Path(tmp) / "result.xlsx"
            export_excel(result, str(output))
            self.assertTrue(output.exists())
            from openpyxl import load_workbook
            workbook = load_workbook(output, read_only=True)
            self.assertEqual(workbook.sheetnames, ["Клиники и филиалы", "Сводка"])
            self.assertEqual(workbook["Клиники и филиалы"].max_row, 3)
            workbook.close()


if __name__ == "__main__":
    unittest.main()
