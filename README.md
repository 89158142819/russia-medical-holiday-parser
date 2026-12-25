# Парсер медицинских учреждений России

Парсер собирает медицинские объекты из файла OpenStreetMap `.osm.pbf` и формирует Excel.

## Включённые категории
- Больницы: `amenity=hospital`, `healthcare=hospital`
- Клиники: `amenity=clinic`, `healthcare=clinic`
- Стоматологии: `amenity=dentist`, `healthcare=dentist`
- Лаборатории: `healthcare=laboratory`
- Диагностические центры: `healthcare=medical_imaging`
- Реабилитационные центры: `healthcare=rehabilitation`
- Центры диализа: `healthcare=dialysis`
- Хосписы: `healthcare=hospice`
- Банки крови и пункты сдачи крови: `healthcare=blood_bank`, `healthcare=blood_donation`
- Пункты забора анализов: `healthcare=sample_collection`
- Центры вакцинации: `healthcare=vaccination_centre`
- Родильные центры: `healthcare=birthing_centre`
- Медицинские пункты: `amenity=health_post`

**Исключено:** `amenity=doctors` и `healthcare=doctor` — врачебные кабинеты. Исключение действует и при наличии дополнительных медицинских тегов.

Категории основаны на схеме медицинских тегов OpenStreetMap. См. [ключ healthcare](https://wiki.openstreetmap.org/wiki/Key:healthcare) и [обзор Healthcare](https://wiki.openstreetmap.org/wiki/Healthcare).

## Обработка географических объектов
- Узлы OSM обрабатываются как отдельные точки.
- Ways обрабатываются с координатами их узлов.
- Закрытые ways и multipolygon/boundary relations дополнительно проходят через механизм area pyosmium.
- Area, построенные из ways, повторно не добавляются.
- Для relation используется исходный OSM ID relation. Координата на карте рассчитывается как среднее координат внешних колец и является ориентировочной точкой, а не точным геометрическим центроидом.
- Обычные relations без площадной геометрии в этой версии не выгружаются.

## Важные ограничения
1. OSM — открытая картографическая база, а не база праздничных опросов клиник.
2. `opening_hours` — обычный график. Он не подтверждает работу в новогодние даты.
3. В этой версии праздничное расписание автоматически не подтверждается. До добавления проверки официальных источников статус — «Не найден».
4. Регион и город берутся из адресных тегов OSM; при их отсутствии поля останутся пустыми. Пространственное сопоставление с административными границами — следующий этап.
5. Специальные теги праздничных часов не считаются подтверждением новогоднего расписания без проверки даты и источника.
6. Для массовой обработки используйте PBF-выгрузку и соблюдайте ODbL и требования атрибуции OpenStreetMap.

## Установка
Требуется Python 3.10+.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Загрузка данных
Скачайте файл `.osm.pbf` с https://download.geofabrik.de/russia.html и поместите его в `data/russia-latest.osm.pbf`.

## Запуск
```bash
python parser/main.py
```

Или:
```bash
python parser/main.py --pbf data/russia-latest.osm.pbf --output output/medical_clinics_russia.xlsx
```

## Выходные файлы
- `output/medical_clinics_russia.xlsx`
- `output/medical_clinics.jsonl`

## Ограничения текущей версии
- Географические объекты обрабатываются через pyosmium; построение area требует повторного чтения исходного PBF.
- Для relation без площадной геометрии координаты и запись не формируются.
- Центр way рассчитывается как среднее координат его узлов.
- Координата relation — усреднённая точка внешних колец; это приближение для отображения на карте.
- Дубликаты удаляются по OSM ID; разные OSM-объекты одного филиала могут потребовать дополнительного сопоставления.
- Нет массового веб-поиска праздничных графиков.
