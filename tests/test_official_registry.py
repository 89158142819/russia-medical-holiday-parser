import tempfile
import unittest
from pathlib import Path

import pandas as pd

from parser.official_registry_loader import (
    load_official_registry,
    export_official_registry_excel,
)


class OfficialRegistryTests(unittest.TestCase):
    def test_import_maps_fields_excludes_doctors_offices_and_does_not_infer_holidays(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "registry.xlsx"
            pd.DataFrame([
                {
                    "Регион": "Московская область",
                    "Город": "Химки",
                    "Наименование организации": "Городская клиника",
                    "Тип организации": "Клиника",
                    "Адрес": "ул. Примерная, 1",
                    "Телефон": "+7 000 000-00-00",
                    "Официальный сайт": "https://example.ru",
                    "Режим работы": "Пн-Пт 09:00-18:00",
                },
                {
                    "Регион": "Московская область",
                    "Город": "Химки",
                    "Наименование организации": "Кабинет врача Иванова",
                    "Тип организации": "Врачебный кабинет",
                    "Адрес": "ул. Вторая, 2",
                },
            ]).to_excel(source, index=False)

            rows = load_official_registry(str(source))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["Клиника"], "Городская клиника")
            self.assertEqual(rows[0]["Город"], "Химки")
            self.assertEqual(rows[0]["Статус праздничного графика"], "Не найден")
            self.assertEqual(rows[0]["Праздничный график"], "")

    def test_excel_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "registry.csv"
            output = Path(tmp) / "result.xlsx"
            source.write_text(
                "Регион,Город,Наименование организации,Тип организации\n"
                "Тестовый регион,Тестовый город,Тестовая клиника,Клиника\n",
                encoding="utf-8-sig",
            )
            rows = load_official_registry(str(source))
            export_official_registry_excel(rows, str(output))
            self.assertTrue(output.exists())
            from openpyxl import load_workbook
            workbook = load_workbook(output, read_only=True)
            self.assertEqual(
                workbook.sheetnames,
                ["Все организации", "Праздничный график не найден", "Сводка"],
            )
            workbook.close()

    def test_ffoms_column_names_are_supported(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "ffoms.xlsx"
            pd.DataFrame([{
                "SUBJ": "Республика Адыгея",
                "NAM_MOP": "ГБУЗ Тахтамукайская ЦРБ",
                "NAM_MOK": "Поликлиника",
                "VID_MO": "Больница",
                "JURADDRESS_ADDRESS": "аул Тахтамукай, ул. Ленина, 15",
                "PHONE": "+7 000 000-00-00",
                "EMAIL": "info@example.ru",
                "UIDMO": "01202600300",
                "DATEBEG": "02.09.2026",
            }]).to_excel(source, index=False)
            rows = load_official_registry(str(source))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["Регион"], "Республика Адыгея")
            self.assertEqual(rows[0]["Клиника"], "ГБУЗ Тахтамукайская ЦРБ")
            self.assertEqual(rows[0]["Филиал"], "Поликлиника")
            self.assertEqual(rows[0]["Телефон"], "+7 000 000-00-00")
            self.assertEqual(rows[0]["Код организации"], "01202600300")


if __name__ == "__main__":
    unittest.main()
