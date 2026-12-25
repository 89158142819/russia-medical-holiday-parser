"""Извлечение медицинских организаций из OSM PBF.
Врачебные кабинеты (amenity=doctors) намеренно исключены.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import osmium

CATEGORY_MAP = {
    ("amenity", "hospital"): "Больница",
    ("amenity", "clinic"): "Клиника",
    ("amenity", "dentist"): "Стоматология",
    ("healthcare", "laboratory"): "Лаборатория",
}


def first(tags, *keys: str) -> str:
    for key in keys:
        value = tags.get(key)
        if value:
            return str(value).strip()
    return ""


def object_category(tags) -> str | None:
    for (key, value), category in CATEGORY_MAP.items():
        if tags.get(key) == value:
            return category
    return None


class MedicalHandler(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.records: dict[str, dict[str, Any]] = {}

    def _save(self, obj, object_type: str, lat: float | None, lon: float | None):
        tags = obj.tags
        category = object_category(tags)
        if not category or tags.get("amenity") == "doctors":
            return

        osm_id = f"{object_type}/{obj.id}"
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
            lat = sum(p[0] for p in coords) / len(coords)
            lon = sum(p[1] for p in coords) / len(coords)
            self._save(w, "way", lat, lon)


def extract_pbf(pbf_path: str, output_jsonl: str | None = None) -> list[dict[str, Any]]:
    path = Path(pbf_path)
    if not path.exists():
        raise FileNotFoundError(f"Не найден PBF-файл: {path}")

    handler = MedicalHandler()
    handler.apply_file(str(path), locations=True)

    records = list(handler.records.values())
    if output_jsonl:
        out = Path(output_jsonl)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", encoding="utf-8") as f:
            for row in records:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return records
