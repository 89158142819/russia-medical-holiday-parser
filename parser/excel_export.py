from pathlib import Path
import pandas as pd

COLUMNS = [
    "Регион", "Город", "Клиника", "Категория", "Адрес", "Телефон", "Сайт",
    "Обычный график OSM", "Праздничный график OSM",
    "Статус праздничного графика", "Широта", "Долгота",
    "OSM ID", "Источник", "Ссылка на OSM"
]


def export_excel(records: list[dict], output_path: str) -> str:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(records)
    for col in COLUMNS:
        if col not in df.columns:
            df[col] = ""
    df = df[COLUMNS].fillna("")
    if not df.empty:
        df = df.drop_duplicates(subset=["OSM ID"], keep="first")
        df = df.sort_values(["Регион", "Город", "Клиника"], na_position="last")

    missing_holiday = df[
        df["Статус праздничного графика"].astype(str).str.lower() != "найден"
    ].copy()

    summary = pd.DataFrame([
        {"Показатель": "Всего организаций", "Значение": len(df)},
        {"Показатель": "С праздничным графиком", "Значение": int((df["Статус праздничного графика"] == "Найден").sum())},
        {"Показатель": "Праздничный график не найден", "Значение": len(missing_holiday)},
        {"Показатель": "Источник", "Значение": "OpenStreetMap"},
        {"Показатель": "Лицензия", "Значение": "ODbL 1.0; требуется атрибуция"},
    ])

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Все клиники", index=False)
        missing_holiday.to_excel(writer, sheet_name="График не найден", index=False)
        summary.to_excel(writer, sheet_name="Сводка", index=False)
        for ws in writer.book.worksheets:
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions
            for cells in ws.columns:
                values = [str(c.value or "") for c in cells[:200]]
                width = min(max(max((len(v) for v in values), default=10) + 2, 12), 42)
                ws.column_dimensions[cells[0].column_letter].width = width

    return str(output)
