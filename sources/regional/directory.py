"""Rebuild the stand-alone BizLocationDB directory from local free CSVs. No network access."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
LICENSE = "https://creativecommons.org/licenses/by/4.0/"
ORIGIN = "https://bizlocationdb.com/locations/"
# Pinned inputs make the privacy review specific to exactly these files.
FILES = {
    "kfc": ("kfc", "2026-08-13", 30413, "30ce36551bb9019eed637fef90e883a37e3324d80884bbf89a2a34c9b250efb8"),
    "mcd": ("mcdonalds", "2026-06-11", 21307, "9d8e79a80cca827b54807b41605c4988bd7d037dd83c4e9818a0a456e763ccf1"),
}
REDACT = {"KMN270_T1", "SZ1103_T1", "QG1377_T2"}
KFC_REDACTED = "13651edcdba94f5873653455f438077612dd70a5ac0d967afcdcdbe0a917eabc"
FIELDS = "id name country_code country city region zip coordinates".split()
PAIR = re.compile(r"\[(-?\d+\.\d\d),(-?\d+\.\d\d)\]")
PROVINCES = {
    "Beijing": "北京", "Tianjin": "天津", "Hebei": "河北", "Shanxi": "山西", "Inner Mongolia": "内蒙古",
    "Liaoning": "辽宁", "Jilin": "吉林", "Heilongjiang": "黑龙江", "Shanghai": "上海", "Jiangsu": "江苏",
    "Zhejiang": "浙江", "Anhui": "安徽", "Fujian": "福建", "Jiangxi": "江西", "Shandong": "山东",
    "Henan": "河南", "Hubei": "湖北", "Hunan": "湖南", "Guangdong Province": "广东", "Guangxi": "广西",
    "Hainan": "海南", "Chongqing": "重庆", "Sichuan": "四川", "Guizhou": "贵州", "Yunnan": "云南",
    "Tibet": "西藏", "Shaanxi": "陕西", "Gansu": "甘肃", "Qinghai": "青海", "Ningxia": "宁夏", "Xinjiang": "新疆",
}
# Negative signals outrank "restaurant". The file includes e.g. 临时店-…餐厅 and 甜品站餐厅.
EXCLUDE = {
    "inactive_or_test": r"测试|样板|虚拟|暂停|不营业|停业|关闭|筹备|筹建|招募中|勿下单测试",
    "coffee": r"咖|肯悦|COFFEE",
    "other_concept": r"K\W*PRO|爷爷自在茶|炸鸡兄弟|肯律|轻食|沙拉",
    "dessert_or_drink": r"甜品|冰淇|冰激|酷饮|饮料|豆浆版",
    "mobile_or_event": r"餐车|花车|胶囊车|TRUCK|快闪|临时|流动|外摆|摊位|早餐摊|演唱会",
    "delivery_or_pickup": r"外卖|外送|外带|宅急|配送|速取窗|取餐点|取餐口|自取|自提|窗口|核券|预约点|大神卡点餐",
}
REVIEW = {
    "limited_format": r"精选|小站|档口|迷你|子店|早餐",
    "access_check": r"仅|校内|校外|园外|凭身份证|内部|不对外|食堂|勿点|师生|安检内|景区内|登机口|员工专属",
}
POSITIVE = {"restaurant": r"餐厅", "brand": r"KFC|肯德基", "drive_through": r"车速取|DT(?:店|$)"}
DECISIONS = ["restaurant_name", "review", "excluded"]
WARNINGS = {
    "closed": re.compile(r"\bclosed\b", re.I),
    "test_or_lab": re.compile(r"\b(?:test|testing|lab|laboratorio)\b", re.I),
    "delivery_kitchen": re.compile(r"\b(?:mc)?delivery kitchen\b", re.I),
}


def classify(row):
    name = unicodedata.normalize("NFKC", row["name"]).upper()
    for reason, pattern in EXCLUDE.items():
        if re.search(pattern, name):
            return "excluded", reason
    if "_T" in row["id"]:
        return "review", "secondary_id"
    for reason, pattern in REVIEW.items():
        if re.search(pattern, name):
            return "review", reason
    for reason, pattern in POSITIVE.items():
        if re.search(pattern, name):
            return "restaurant_name", reason
    return "review", "weak_name"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def basename(brand):
    slug, date, _, _ = FILES[brand]
    return f"bizlocationdb-{slug}-free-{date[:7]}.csv"


def validate_cell(value):
    normalized = unicodedata.normalize("NFKC", value)
    if (re.search(r"[\x00-\x1f\x7f]", value)
            or re.search(r"^[\s\ufeff\u200b]*[=+@-]", normalized)
            or re.search(r"\b[\w.+-]+@[\w.-]+\.\w+\b", normalized)):
        raise ValueError("Unexpected control, formula prefix or email. Inspect locally.")


def rows_of(blob, brand):
    table = csv.DictReader(io.StringIO(blob.decode("utf-8"), newline=""))
    if table.fieldnames != FIELDS:
        raise ValueError("Unexpected source columns")
    rows = list(table)
    if len(rows) != FILES[brand][2] or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Wrong number of rows or ID collision")
    for r in rows:
        if None in r or None in r.values():
            raise ValueError("Ragged CSV record")
        for value in r.values():
            validate_cell(value)
        xy = PAIR.fullmatch(r["coordinates"])
        if not xy or abs(float(xy[1])) > 90 or abs(float(xy[2])) > 180:
            raise ValueError("Unexpected coordinate format or range")
        if not r["id"] or not re.fullmatch("[A-Z]{2}", r["country_code"]):
            raise ValueError("Missing ID or country")
        if re.search(r"\d{7,}", r["name"]):
            raise ValueError("Long number in a name. Recheck privacy.")
    return rows


def sanitize(raw, brand):
    if digest(raw) != FILES[brand][3]:
        raise ValueError("Unreviewed source version. Do not publish before privacy review.")
    if brand != "kfc":
        return raw
    # Preserve all bytes except the three potential local phone numbers.
    text = raw.decode("utf-8")
    for key in sorted(REDACT):
        pattern = rf"^({key},[^,\n]*?)\d{{8}}(?=,CN,)"
        text, count = re.subn(pattern, r"\1[已遮盖]", text, flags=re.M)
        if count != 1:
            raise ValueError("Redaction failed")
    return text.encode("utf-8")


def pack(blob):
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, filename="", mode="wb", mtime=0, compresslevel=9) as f:
        f.write(blob)
    return buf.getvalue()


def write_table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            for v in row.values():
                validate_cell(str(v))
            writer.writerow(row)


def cn_directory(rows):
    cn = [r for r in rows if r["country_code"] == "CN"]
    cells = Counter(r["coordinates"] for r in cn)
    by_region = {region: [] for region in PROVINCES}
    for r in cn:
        decision, reason = classify(r)
        lat, lon = PAIR.fullmatch(r["coordinates"]).groups()
        flags = ["coarse", "crs_unknown"]
        if cells[r["coordinates"]] > 1:
            flags.append("shared_cell")
        if r["id"] in REDACT:
            flags.append("redacted")
        by_region[r["region"]].append(dict(
            id=r["id"], region_zh=PROVINCES[r["region"]], region=r["region"], city=r["city"], name=r["name"],
            decision=decision, reason=reason, lat=lat, lon=lon, flags="|".join(flags),
            source=ORIGIN + "kfc", license=LICENSE, changes="classified|region_zh|coordinates_split|some_names_redacted",
        ))
    directory, totals = [], []
    for region, group in by_region.items():
        directory.extend(sorted(group, key=lambda r: (r["city"], r["name"], r["id"])))
        decisions = Counter(r["decision"] for r in group)
        totals.append(dict(
            region_zh=PROVINCES[region], region=region, rows=len(group),
            **{d: decisions[d] for d in DECISIONS},
            city_labels=len({r["city"] for r in group}), coordinate_pairs=len({(r["lat"], r["lon"]) for r in group}),
            source=ORIGIN + "kfc", license=LICENSE, changes="classified|region_zh|grouped",
        ))
    summary = dict(
        rows=len(cn), regions=len(totals), city_labels=len({(r["region"], r["city"]) for r in cn}),
        coordinate_pairs=len(cells), shared_cell_rows=sum(n for n in cells.values() if n > 1),
        max_rows_per_pair=max(cells.values()),
        decisions=Counter(r["decision"] for r in directory),
        reasons=Counter(r["reason"] for r in directory),
    )
    return directory, totals, summary


def build(output, originals=None, archives=HERE):
    output.mkdir(exist_ok=True, parents=True)
    report = dict(source="BizLocationDB", license=LICENSE, retrieved_utc="2026-12-19", files={})
    for brand, (slug, date, count, raw_hash) in FILES.items():
        name = basename(brand)
        if originals:
            data = sanitize((originals / name).read_bytes(), brand)
            archive = pack(data)
        else:
            archive = (archives / (name + ".gz")).read_bytes()
            data = gzip.decompress(archive)
        if digest(data) != (KFC_REDACTED if brand == "kfc" else raw_hash):
            raise ValueError("Archive differs from the reviewed public CSV")
        rows = rows_of(data, brand)
        if originals:
            (output / (name + ".gz")).write_bytes(archive)
        report["files"][name] = dict(
            page=ORIGIN + slug, dataset="https://bizlocationdb.com/data/" + slug, as_of=date,
            rows=count, country_codes=len({r["country_code"] for r in rows}),
            coordinate_pairs=len({r["coordinates"] for r in rows}),
            name_warnings={key: Counter(r["country_code"] for r in rows if pattern.search(r["name"]))
                           for key, pattern in WARNINGS.items()},
            original_sha256=raw_hash, published_csv_sha256=digest(data), gzip_sha256=digest(archive),
            redacted_names=sorted(REDACT) if brand == "kfc" else [],
        )
        if brand == "kfc":
            directory, totals, report["cn_kfc"] = cn_directory(rows)
            write_table(output / "cn-kfc.csv", directory)
            write_table(output / "cn-kfc-regions.csv", totals)
    report["derived_sha256"] = {n: digest((output / n).read_bytes()) for n in ("cn-kfc.csv", "cn-kfc-regions.csv")}
    (output / "summary.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--originals", type=Path, help="Repack from the two manually downloaded, reviewed files")
    p.add_argument("--output", type=Path, default=HERE)
    args = p.parse_args()
    print(json.dumps(build(args.output, args.originals)["cn_kfc"], indent=2))
