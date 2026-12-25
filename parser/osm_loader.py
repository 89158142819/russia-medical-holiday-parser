"""Извлечение медицинских организаций из OSM PBF.

Поддерживаются узлы, ways и area, собранные pyosmium из закрытых ways
и multipolygon/boundary relations. Врачебные кабинеты исключены.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import osmium

CATEGORY_MAP = {
    ("amenity", "hospital"): "Больница",
    ("healthcare", "hospital"): "Больница",
    ("amenity", "clinic"): "Клиника",
    ("healthcare", "clinic"): "Клиника",
    ("amenity", "dentist"): "Стоматология",
    ("healthcare", "dentist"): "Стоматология",
    ("healthcare", "laboratory"): "Лаборатория",
    ("healthcare", "medical_imaging"): "Диагностический центр",
    ("healthcare", "rehabilitation"): "Реабилитационный центр",
    ("healthcare", "dialysis"): "Центр диализа",
    ("healthcare", "hospice"): "Хоспис",
    ("healthcare", "blood_bank"): "Банк крови",
    ("healthcare", "blood_donation"): "Пункт сдачи крови",
    ("healthcare", "sample_collection"): "Пункт забора анализов",
    ("healthcare", "vaccination_centre"): "Центр вакцинации",
    ("healthcare", "birthing_centre"): "Родильный центр",
    ("amenity", "health_post"): "Медицинский пункт",
}


def first(tags, *keys: str) -> str:
    for key in keys:
        value = tags.get(key)
        if value:
            return str(value).strip()
    return ""


def object_category(tags) -> str | None:
    # Исключаем врачебные кабинеты, даже если на объекте есть дополнительные
    # медицинские теги. healthcare=doctor — эквивалентная категория.
    if tags.get("amenity") == "doctors" or tags.get("healthcare") == "doctor":
        return None

    for (key, value), category in CATEGORY_MAP.items():
        if tags.get(key) == value:
            return category
    return None


class MedicalHandler(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.records: dict[str, dict[str, Any]] = {}

    def _save(
        self,
        obj,
        object_type: str,
        lat: float | None,
        lon: float | None,
        object_id: int | None = None,
    ):
        tags = obj.tags
        category = object_category(tags)
        if not category:
            return

        source_id = object_id if object_id is not None else obj.id
        osm_id = f"{object_type}/{source_id}"
        address_parts = [
            first(tags, "addr:postcode"),
            first(tags, "addr:street"),
            first(tags, "addr:housenumber"),
            first(tags, "addr:unit", "addr:flat"),
        ]
        address = ", ".join(part for part in address_parts if part)

        self.records[osm_id] = {
            "Регион": first(tags, "addr:region", "addr:state", "addr:province"),
            "Город": first(tags, "addr:city", "addr:town", "addr:village", "addr:place"),
            "Клиника": first(tags, "name", "official_name", "short_name"),
            "Категория": category,
            "Адрес": address,
            "Телефон": first(tags, "contact:phone", "phone"),
            "Сайт": first(tags, "contact:website", "website", "url"),
            "Обычный график OSM": first(tags, "opening_hours"),
            "Праздничный график OSM": first(tags, "opening_hours:holiday"),
            "Статус праздничного графика": "Не найден",
            "Широта": lat,
            "Долгота": lon,
            "OSM ID": osm_id,
            "Источник": "OpenStreetMap",
            "Ссылка на OSM": f"https://www.openstreetmap.org/{osm_id}",
        }

    def node(self, n):
        if n.location and n.location.valid():
            self._save(n, "node", n.location.lat, n.location.lon)

    def way(self, w):
        coords = []
        try:
            for node in w.nodes:
                if node.location.valid():
                    coords.append((node.location.lat, node.location.lon))
        except Exception:
            return
        if coords:
            lat = sum(point[0] for point in coords) / len(coords)
            lon = sum(point[1] for point in coords) / len(coords)
            self._save(w, "way", lat, lon)

    def area(self, area):
        """Сохраняет area, построенные из relations, без дублей ways."""
        if area.from_way():
            return

        latitudes = []
        longitudes = []
        try:
            for ring in area.outer_rings():
                for node_ref in ring:
                    latitudes.append(float(node_ref.lat))
                    longitudes.append(float(node_ref.lon))
        except (AttributeError, TypeError, ValueError):
            return

        if not latitudes or not longitudes:
            return

        lat = sum(latitudes) / len(latitudes)
        lon = sum(longitudes) / len(longitudes)
        self._save(area, "relation", lat, lon, object_id=area.orig_id())


def extract_pbf(pbf_path: str, output_jsonl: str | None = None) -> list[dict[str, Any]]:
    path = Path(pbf_path)
    if not path.exists():
        raise FileNotFoundError(f"Не найден PBF-файл: {path}")

    handler = MedicalHandler()
    # Наличие area() включает сборку закрытых ways и multipolygon relations.
    handler.apply_file(str(path), locations=True)

    records = list(handler.records.values())
    if output_jsonl:
        out = Path(output_jsonl)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", encoding="utf-8") as file:
            for row in records:
                file.write(json.dumps(row, ensure_ascii=False) + "\n")
    return records
