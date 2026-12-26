"""Regression checks for multilingual branch names and common non-branches."""
import duckdb

from extract import SCREEN, classify

FAST = ['Dining and Drinking > Restaurant > Fast Food Restaurant']


def test_multilingual_screen_and_match():
    cases = {
        'mcd': ["McDonald's", 'McDonald’s', 'McDonalds', '麦当劳', '麥當勞',
                'マクドナルド', 'ماكدونالدز', '맥도날드', 'McDo'],
        'kfc': ['KFC', 'K.F.C.', 'KFC/Taco Bell', 'Pizza Hut & KFC', 'ＫＦＣ',
                '肯德基', '肯徳基', 'เคเอฟซี', 'Kentucky Fried Chicken', 'كنتاكي'],
    }
    db = duckdb.connect(config={'threads': 1})
    for brand, names in cases.items():
        for name in names:
            assert db.execute("SELECT regexp_matches(?, ?, 'i')", [name, SCREEN]).fetchall()[0][0]
            assert classify(name, FAST) == brand


def test_non_branches():
    for name in ("McDonald's office", 'KFC Warehouse', 'McDonald Auto Service',
                 'McDonald BBQ', 'McDonalds & Associates', 'McDonaldson',
                 'McDonald’s McDelivery Kitchen', '肯德基总部', '麦当劳甜品站',
                 'KFC / Karakol Fried Chicken', 'KFCX', 'Kentucky Fried Chickens'):
        assert classify(name, FAST) is None
    assert classify('KFC', ['Travel and Transportation > Parking']) is None
    assert classify('McDonald', ['Dining and Drinking > Restaurant']) is None
    assert classify('KFC', None) is None
