"""Формирование Excel только по клиникам с подтверждённой работой в новогодние праздники."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

COLUMNS = [
    "Регион", "Город", "Клиника", "Филиал", "Адрес", "Телефон",
    "График работы 31.12.2026–10.01.2027", "Какая работа подтверждена",
    "Источник", "Дата публикации источника", "Дата проверки", "Статус",
]
EXCLUDED = ("врачебный кабинет", "врачебные кабинеты", "кабинет врача", "кабинеты врачей")


def _is_excluded(record: dict[str, Any]) -> bool:
    text = " ".join(str(record.get(k, "")) for k in ("Клиника", "Филиал", "Какая работа подтверждена")).lower().replace("ё", "е")
    return any(term in text for term in EXCLUDED)


def load_confirmed_records(path: str) -> list[dict[str, Any]]:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"Не найден файл с подтверждёнными графиками: {source}")
    records = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise ValueError("Ожидается JSON-массив записей")
    result = []
    for item in records:
        if not isinstance(item, dict):
            continue
        row = {
            "Регион": str(item.get("region", "")).strip(),
            "Город": str(item.get("city", "")).strip(),
            "Клиника": str(item.get("clinic", "")).strip(),
            "Филиал": str(item.get("branch", "")).strip(),
            "Адрес": str(item.get("address", "")).strip(),
            "Телефон": str(item.get("phone", "")).strip(),
            "График работы 31.12.2026–10.01.2027": str(item.get("schedule", "")).strip(),
            "Какая работа подтверждена": str(item.get("scope", "")).strip(),
            "Источник": str(item.get("source", "")).strip(),
            "Дата публикации источника": str(item.get("published", "")).strip(),
            "Дата проверки": str(item.get("checked", "")).strip(),
            "Статус": "Подтверждено официальным источником",
        }
        if _is_excluded(row):
            continue
        if not row["Клиника"] or not row["График работы 31.12.2026–10.01.2027"] or not re.match(r"^https?://", row["Источник"]):
            continue
        if not any(token in row["График работы 31.12.2026–10.01.2027"].lower() for token in ("09:", "08:", "10:", "11:", "12:", "работает", "рабочий день", "рабочие дни", "круглосуточно", "обычный режим", "запись на приём")):
            continue
        result.append(row)
    seen = set()
    unique = []
    for row in result:
        key = (row["Клиника"].casefold(), row["Филиал"].casefold(), row["Адрес"].casefold(), row["Источник"])
        if key not in seen:
            seen.add(key)
            unique.append(row)
    return sorted(unique, key=lambda x: (x["Регион"], x["Город"], x["Клиника"], x["Филиал"]))


def export_excel(records: list[dict[str, Any]], output_path: str) -> str:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(records, columns=COLUMNS).fillna("")
    summary = pd.DataFrame([
        {"Показатель": "Клиник и филиалов с подтверждённой работой", "Значение": len(frame)},
        {"Показатель": "Регионов", "Значение": frame["Регион"].nunique() if not frame.empty else 0},
        {"Показатель": "Городов и населённых пунктов", "Значение": frame["Город"].nunique() if not frame.empty else 0},
        {"Показатель": "Период", "Значение": "31.12.2026–10.01.2027"},
        {"Показатель": "Критерий включения", "Значение": "Есть опубликованное подтверждение работы хотя бы в один день периода"},
        {"Показатель": "Важное ограничение", "Значение": "График сети не всегда гарантирует работу каждого врача или услуги; проверяйте примечание и источник"},
        {"Показатель": "Исключение", "Значение": "Врачебные кабинеты не включаются"},
    ])
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        frame.to_excel(writer, sheet_name="Клиники и филиалы", index=False)
        summary.to_excel(writer, sheet_name="Сводка", index=False)
        for sheet in writer.book.worksheets:
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions
            for cells in sheet.columns:
                values = [str(cell.value or "") for cell in cells[:250]]
                width = min(max(max((len(v) for v in values), default=10) + 2, 12), 55)
                sheet.column_dimensions[cells[0].column_letter].width = width
            for row in sheet.iter_rows(min_row=2):
                for cell in row:
                    if cell.column in (7, 8, 9):
                        cell.alignment = cell.alignment.copy(wrap_text=True, vertical="top")
    return str(output)


def main() -> None:
    parser = argparse.ArgumentParser(description="Собрать Excel клиник с подтверждённым графиком на новогодние праздники")
    parser.add_argument("--input", default="data/holiday_schedules_2026_2027.json")
    parser.add_argument("--output", default="output/clinics_open_new_year_2026_2027.xlsx")
    args = parser.parse_args()
    records = load_confirmed_records(args.input)
    result = export_excel(records, args.output)
    print(f"Клиник и филиалов с подтверждённой работой: {len(records)}")
    print(f"Excel создан: {result}")


if __name__ == "__main__":
    main()
