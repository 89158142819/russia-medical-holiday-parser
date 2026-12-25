import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from parser.osm_loader import MedicalHandler, object_category
from parser.excel_export import export_excel


class ParserTests(unittest.TestCase):
    def test_supported_categories(self):
        cases = [
            ({"amenity": "hospital"}, "Больница"),
            ({"healthcare": "hospital"}, "Больница"),
            ({"amenity": "clinic"}, "Клиника"),
            ({"healthcare": "clinic"}, "Клиника"),
            ({"amenity": "dentist"}, "Стоматология"),
            ({"healthcare": "dentist"}, "Стоматология"),
            ({"healthcare": "laboratory"}, "Лаборатория"),
            ({"healthcare": "medical_imaging"}, "Диагностический центр"),
            ({"healthcare": "rehabilitation"}, "Реабилитационный центр"),
            ({"healthcare": "dialysis"}, "Центр диализа"),
            ({"healthcare": "hospice"}, "Хоспис"),
            ({"healthcare": "blood_bank"}, "Банк крови"),
            ({"healthcare": "blood_donation"}, "Пункт сдачи крови"),
            ({"healthcare": "sample_collection"}, "Пункт забора анализов"),
            ({"healthcare": "vaccination_centre"}, "Центр вакцинации"),
            ({"healthcare": "birthing_centre"}, "Родильный центр"),
            ({"amenity": "health_post"}, "Медицинский пункт"),
        ]
        for tags, expected in cases:
            with self.subTest(tags=tags):
                self.assertEqual(object_category(tags), expected)

    def test_doctors_categories_are_excluded(self):
        excluded = [
            {"amenity": "doctors"},
            {"healthcare": "doctor"},
            {"amenity": "doctors", "healthcare": "hospital"},
        ]
        for tags in excluded:
            with self.subTest(tags=tags):
                self.assertIsNone(object_category(tags))
        handler = MedicalHandler()
        obj = SimpleNamespace(
            id=1,
            tags={"amenity": "doctors", "name": "Не включать"},
        )
        handler._save(obj, "node", 55.0, 37.0)
        self.assertEqual(handler.records, {})

    def test_medical_object_fields_and_holiday_status(self):
        handler = MedicalHandler()
        obj = SimpleNamespace(
            id=25,
            tags={
                "amenity": "clinic",
                "name": "Тестовая клиника",
                "addr:city": "Москва",
                "addr:street": "Тестовая улица",
                "addr:housenumber": "10",
                "phone": "+7 000 000-00-00",
                "opening_hours": "Mo-Fr 09:00-18:00",
            },
        )
        handler._save(obj, "node", 55.75, 37.61)
        row = handler.records["node/25"]
        self.assertEqual(row["Город"], "Москва")
        self.assertEqual(row["Клиника"], "Тестовая клиника")
        self.assertEqual(row["Статус праздничного графика"], "Не найден")
        self.assertEqual(row["Праздничный график OSM"], "")

    def test_relation_area_is_saved_with_original_relation_id(self):
        handler = MedicalHandler()
        ring = [
            SimpleNamespace(lat=55.0, lon=37.0),
            SimpleNamespace(lat=55.2, lon=37.2),
            SimpleNamespace(lat=55.4, lon=37.4),
        ]
        area = SimpleNamespace(
            tags={"amenity": "hospital", "name": "Больница в relation"},
            from_way=lambda: False,
            orig_id=lambda: 987,
            outer_rings=lambda: [ring],
        )
        handler.area(area)
        self.assertIn("relation/987", handler.records)
        row = handler.records["relation/987"]
        self.assertEqual(row["Клиника"], "Больница в relation")
        self.assertAlmostEqual(row["Широта"], 55.2)
        self.assertAlmostEqual(row["Долгота"], 37.2)

    def test_way_area_is_not_saved_twice(self):
        handler = MedicalHandler()
        area = SimpleNamespace(
            tags={"amenity": "clinic", "name": "Клиника way"},
            from_way=lambda: True,
            orig_id=lambda: 123,
            outer_rings=lambda: [],
        )
        handler.area(area)
        self.assertEqual(handler.records, {})

    def test_excel_export_creates_expected_sheets(self):
        row = {
            "Регион": "Тестовый регион",
            "Город": "Тестовый город",
            "Клиника": "Тестовая клиника",
            "Категория": "Клиника",
            "OSM ID": "node/1",
            "Статус праздничного графика": "Не найден",
        }
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "result.xlsx"
            export_excel([row], str(output))
            self.assertTrue(output.exists())
            from openpyxl import load_workbook
            workbook = load_workbook(output, read_only=True)
            self.assertEqual(
                workbook.sheetnames,
                ["Все клиники", "График не найден", "Сводка"],
            )
            workbook.close()


if __name__ == "__main__":
    unittest.main()
