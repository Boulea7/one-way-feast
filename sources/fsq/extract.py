"""Select candidate restaurants from a verified global Foursquare snapshot."""
import argparse
from collections import Counter
import csv
from pathlib import Path
import re
import unicodedata

import duckdb

from fetch import manifest, valid

FIELDS = 'source source_id brand lat lon country region city address name confidence updated ref'.split()
# Broad multilingual screen in DuckDB, followed by more precise name filters.
SCREEN = (
    r"m[a]?c[ .-]*donald|ｍｃｄｏ|^mcdo( |$)|맥도날드|マクドナルド|[麦麥][當当]劳|[麥麦][當当]勞|"
    r"макдонал|מקדונלד|ماكدونالد|แมคโดนัล|ΜακΝτόναλ|მაკდონალდ|मैकडॉनल्ड|"
    r"k[ .-]*f[ .-]*c|ｋｆｃ|kentucky fried chicken|肯[德徳]基|ケンタッキー|ك[يى] ?إ?ف ?س[يى]|"
    r"كنتاك[يى]|קנטאקי|кфс|เคเอฟซี|케이에프씨"
)
MCD = re.compile(
    r"^(?:mc[ .-]*donald['’`ʼ´ ]?s(?![a-z])|맥도날드|マクドナルド|[麦麥][當当][劳勞]|"
    r"макдонал(?:д|ь)|מקדונלד|ماكدونالد|แมคโดนัล|μακντόναλ|მაკდონალდ|मैकडॉनल्ड)"
)
# A surname or a shortened name alone is weak evidence. Only accept it
# when a fast food / burger category supports the interpretation.
SHORT_MCD = re.compile(r"^(?:ma?c[ .-]*donald(?:['’`ʼ´ ]?s)?|mcdo)(?![a-z])")
KFC = re.compile(
    r"^(?:(?:(?:taco bell|pizza hut|a&w|long john silver['’]?s|pollo)[ /+&-]+)?"
    r"k[ .-]*f[ .-]*c(?![a-z])|kentucky fried chicken(?![a-z])|肯[德徳]基|ケンタッキー|"
    r"ك[يى] ?إ?ف ?س[يى]|كنتاك[يى]|קנטאקי|кфс|เคเอฟซี|케이에프씨)"
)
NOT_RESTAURANT = re.compile(
    r'\b(?:office|headquarters|hq|warehouse|parking|training|administration|corporate|distribution|'
    r'playground|playplace|closed|foundation|memorial|charity|charities|factory|museum|'
    r'bakery|tavern|kennel|farm|pub|market|lounge|hotel|motel|barbershop|garage|'
    r'butchers?|club|hearing aid|auto service|dmd|associates|machinery|diner|bbq|'
    r'desserts?|mcdelivery kitchen|home delivery|bar and grill|ghost kitchen|dark kitchen|'
    r"karakol fried chicken|imitations?|franchisees?)\b|总部|總部|停车|停車|闭店|閉店|甜品站|甜品店|採用センター|"
    r"دائرة|مكتب|مستودع"
)
FOOD = re.compile(r'^Dining and Drinking(?:$| > (?:Restaurant|Food Court|Fast Food|Burger|Fried Chicken)(?: > |$))')
NEGATIVE_FLAGS = {'closed', 'duplicate', 'doesnt_exist', 'not_public', 'private', 'privatevenue', 'delete', 'inappropriate'}


def clean(value):
    return ' '.join((value or '').split())


def classify(name, labels):
    text = unicodedata.normalize('NFKC', name).casefold().strip()
    if not any(FOOD.match(label) for label in labels or [] if label):
        return None
    if NOT_RESTAURANT.search(text):
        return None
    if MCD.match(text):
        return 'mcd'
    if SHORT_MCD.match(text) and any(
        label and label.endswith((' > Fast Food Restaurant', ' > Burger Joint'))
        for label in labels
    ):
        return 'mcd'
    if KFC.match(text):
        return 'kfc'
    return None


def extract(folder, output):
    files = []
    for item in manifest():
        path = folder / item['Name']
        if not valid(path, item):
            raise ValueError(f'Missing or changed file: {path}')
        files.append(str(path))
    db = duckdb.connect(config={'threads': 2, 'memory_limit': '2GB'})
    db.read_parquet(files, hive_partitioning=False).create_view('places')
    print('Rows in snapshot:', db.sql('SELECT count(*) FROM places').fetchall()[0][0])
    rows = db.execute("""
        SELECT fsq_place_id, name, latitude, longitude, country, region, locality, address,
               date_refreshed, fsq_category_labels, unresolved_flags
        FROM places
        WHERE date_closed IS NULL AND fsq_place_id IS NOT NULL
          AND latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180
          AND NOT (latitude = 0 AND longitude = 0)
          AND regexp_matches(name, ?, 'i')
        ORDER BY fsq_place_id
    """, [SCREEN]).fetchall()
    print('Screened:', len(rows))
    seen = set()
    counts = Counter()
    with output.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(FIELDS)
        for key, name, lat, lon, country, region, city, address, date, labels, flags in rows:
            if NEGATIVE_FLAGS.intersection(flags or []):
                continue
            name = clean(name)
            brand = classify(name, labels)
            if not brand:
                continue
            if key in seen:
                raise ValueError(f'Duplicate FSQ ID: {key}')
            seen.add(key)
            counts[brand] += 1
            writer.writerow(['fsq', key, brand, f'{lat:.7f}', f'{lon:.7f}', country,
                             clean(region), clean(city), clean(address), name, '', date, ''])
    print('Selected:', dict(counts))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('folder', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    extract(args.folder, args.output)
