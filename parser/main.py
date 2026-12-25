from __future__ import annotations

import argparse
import json
from pathlib import Path

from osm_loader import extract_pbf
from excel_export import export_excel


def main():
    cli = argparse.ArgumentParser(description="Сбор медицинских учреждений России из OpenStreetMap PBF")
    cli.add_argument("--config", default="config.json")
    cli.add_argument("--pbf", help="Путь к .osm.pbf; переопределяет config.json")
    cli.add_argument("--output", help="Путь к Excel; переопределяет config.json")
    args = cli.parse_args()

    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    pbf = args.pbf or config["input_pbf"]
    output = args.output or config["output_xlsx"]

    print(f"Читаем OSM PBF: {pbf}")
    records = extract_pbf(pbf, "output/medical_clinics.jsonl")
    print(f"Найдено объектов: {len(records)}")
    print(f"Excel создан: {export_excel(records, output)}")


if __name__ == "__main__":
    main()
