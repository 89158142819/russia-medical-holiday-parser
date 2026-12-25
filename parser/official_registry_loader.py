"""Импорт медицинских организаций из официальных реестров и каталогов.

Модуль не обращается к сайтам с ограничениями на автоматизированное
извлечение. Он обрабатывает локально полученные официальные CSV/XLSX-файлы.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any

import pandas as pd

FIELD_ALIASES = {
    "Регион": ["регион", "субъект рф", "субъект российской федерации", "область", "край", "республика", "subj"],
    "Город": ["город", "населенный пункт", "населённый пункт", "муниципальное образование"],
    "Клиника": ["наименование", "наименование организации", "полное наименование", "медицинская организация", "название", "nam_mop"],
    "Филиал": ["филиал", "структурное подразделение", "обособленное подразделение", "nam_mok"],
    "Адрес": ["адрес", "место нахождения", "адрес места осуществления деятельности", "фактический адрес", "juraddress_address"],
    "Телефон": ["телефон", "контактный телефон", "номер телефона", "тел.", "phone"],
    "Сайт": ["сайт", "официальный сайт", "веб-сайт", "website", "url"],
    "Категория": ["тип организации", "вид организации", "категория", "профиль", "тип", "vid_mo"],
    "Лицензия": ["номер лицензии", "лицензия", "регистрационный номер лицензии"],\n    "Электронная почта": ["электронная почта", "e-mail", "email"],\n    "ИНН": ["инн", "inn"],\n    "ОГРН": ["огрн", "ogrn"],\n    "Код организации": ["uidmo", "idmo", "код медицинской организации"],\n    "Дата начала записи": ["datebeg", "дата начала записи"],\n    "Дата окончания записи": ["dateend", "дата окончания записи"],
    "Обычный график": ["режим работы", "график работы", "часы работы", "время работы"],
    "Источник": ["источник", "ссылка на источник", "url источника"],
}

OUTPUT_COLUMNS = [
    "Регион", "Город", "Клиника", "Филиал", "Категория", "Адрес",
    "Телефон", "Сайт", "Обычный график", "Праздничный график",
    "Статус праздничного графика", "Лицензия", "Источник",
    "Дата проверки",
]

EXCLUDED_TERMS = (
    "врачебный кабинет",
    "врачебные кабинеты",
    "кабинет врача",
    "кабинеты врачей",
)


def _normalize_header(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip().lower().replace("ё", "е"))


def _read_source(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path, dtype=str).fillna("")
    if suffix == ".csv":
        last_error = None
        for encoding in ("utf-8-sig", "cp1251"):
            try:
                return pd.read_csv(path, dtype=str, encoding=encoding).fillna("")
            except UnicodeDecodeError as exc:
                last_error = exc
        raise ValueError(f"Не удалось определить кодировку CSV: {last_error}")
    raise ValueError("Поддерживаются только файлы CSV, XLSX и XLS")


def _map_columns(frame: pd.DataFrame) -> pd.DataFrame:
    normalized = {_normalize_header(col): col for col in frame.columns}
    mapped: dict[str, pd.Series] = {}
    for target, aliases in FIELD_ALIASES.items():
        source_col = next(
            (normalized[_normalize_header(alias)] for alias in aliases
             if _normalize_header(alias) in normalized),
            None,
        )
        mapped[target] = frame[source_col].astype(str).str.strip() if source_col else pd.Series("", index=frame.index)
    result = pd.DataFrame(mapped)
    for column in OUTPUT_COLUMNS:
        if column not in result:
            result[column] = ""
    return result[OUTPUT_COLUMNS]


def _is_excluded(row: pd.Series) -> bool:
    searchable = " ".join(
        str(row.get(field, "")) for field in ("Категория", "Клиника", "Филиал")
    ).lower().replace("ё", "е")
    return any(term in searchable for term in EXCLUDED_TERMS)


def load_official_registry(source_path: str) -> list[dict[str, Any]]:
    """Загружает официальный CSV/XLSX, нормализует поля и исключает кабинеты."""
    path = Path(source_path)
    if not path.is_file():
        raise FileNotFoundError(f"Не найден файл реестра: {path}")
    frame = _map_columns(_read_source(path))
    frame = frame[~frame.apply(_is_excluded, axis=1)].copy()

    # Отсутствие отдельного подтверждения никогда не трактуется как обычный график.
    frame["Праздничный график"] = ""
    frame["Статус праздничного графика"] = "Не найден"
    frame["Дата проверки"] = ""
    frame = frame.drop_duplicates(
        subset=["Клиника", "Филиал", "Адрес", "Лицензия"], keep="first"
    )
    frame = frame.sort_values(["Регион", "Город", "Клиника"], na_position="last")
    return frame.fillna("").to_dict(orient="records")


def export_official_registry_excel(records: list[dict[str, Any]], output_path: str) -> str:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(records, columns=OUTPUT_COLUMNS).fillna("")
    missing = frame[frame["Статус праздничного графика"] != "Найден"].copy()
    summary = pd.DataFrame([
        {"Показатель": "Всего организаций", "Значение": len(frame)},
        {"Показатель": "Праздничный график подтверждён", "Значение": int((frame["Статус праздничного графика"] == "Найден").sum())},
        {"Показатель": "Праздничный график не найден", "Значение": len(missing)},
        {"Показатель": "Правило", "Значение": "Обычный график не подменяет праздничный"},
        {"Показатель": "Источник", "Значение": "Официальный реестр/каталог, указанный в исходном файле"},
    ])
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        frame.to_excel(writer, sheet_name="Все организации", index=False)
        missing.to_excel(writer, sheet_name="Праздничный график не найден", index=False)
        summary.to_excel(writer, sheet_name="Сводка", index=False)
        for sheet in writer.book.worksheets:
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions
            for cells in sheet.columns:
                values = [str(cell.value or "") for cell in cells[:200]]
                width = min(max(max((len(value) for value in values), default=10) + 2, 12), 45)
                sheet.column_dimensions[cells[0].column_letter].width = width
    return str(output)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Импорт медицинских организаций из официального CSV/XLSX-реестра"
    )
    parser.add_argument("--input", required=True, help="Официальный CSV/XLSX-файл")
    parser.add_argument("--output", default="output/medical_clinics_russia.xlsx")
    args = parser.parse_args()
    records = load_official_registry(args.input)
    result = export_official_registry_excel(records, args.output)
    print(f"Организаций после очистки: {len(records)}")
    print(f"Excel создан: {result}")


if __name__ == "__main__":
    main()
