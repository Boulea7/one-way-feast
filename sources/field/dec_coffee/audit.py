"""离线核对麦咖啡三份历史活动表。只读，不下载或输出原始名址。"""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
from subprocess import check_output
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
LOOKUP = HERE.parents[1] / "cn" / "notice-lookup.csv"
LOOKUP_SHA = "47a2d16a800a49dedadc5d9c1d5204417c8b596299155db586acd96ba4ca270c"
INDEX_SHA = "8d70a73c3a41f3bb35c94da13c2ba62a5319896b5a64f6097fb987b30ab1bfb3"
# 原文件名、页数、数据行数、PDF 字节摘要。按官网附件顺序从 0 起算。
PDFS = (
    ("202512301843174628.pdf", 53, 1600, "abd605e8057a77b222046dfe83f11c2975522c5414dbec04ad8cf8e6e4f67378"),
    ("202512301421411085.pdf", 10, 288, "bf6275b15c0c289e2afb842f8d4b8c2da4fe7676659a0ebbbde978cb91e93d98"),
    ("202512301422581336.pdf", 1, 8, "c326af767c063a06dcf54253bc19ebc6f7bb937b1e41beeb8f425f215b72de71"),
)
SOURCE = "batch n page row city name_lines address_lines name_sha256 address_sha256 query_sha256".split()
FIELDS = SOURCE + "group status notice_page notice_row link_codes".split()
STATUS = ["linked", "link_conflict", "unmatched"]


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def read_locked(path, expected):
    raw = path.read_bytes()
    check(sha256(raw).hexdigest() == expected, f"文件摘要不符 {path}")
    return raw


def encode(fields, rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def directory(path):
    raw = read_locked(path, LOOKUP_SHA)
    lookup = defaultdict(list)
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        lookup[r["city"], r["name_sha256"]].append(r)
    return lookup


def page_rows(page, xml, where):
    # 仅适用于这三份快照。边框由细长矩形绘出，原点已在左上角。
    rects = [tuple(map(float, line.split()[:-1]))
             for line in page.get_contents().get_data().decode("latin1").splitlines()
             if line.endswith(" re")]
    xs = sorted({round(x + w/2, 2) for x, y, w, h in rects if 0 < w < 2 and h > 50})
    ys = sorted({round(y + h/2, 2) for x, y, w, h in rects if 0 < h < 2 and w > 300})
    check(len(xs) == 4 and len(ys) >= 2, f"边框异常 {where}")
    cells = defaultdict(lambda: defaultdict(list))
    for word in xml.iterfind(".//{*}word"):
        left, top, right, bottom = (float(word.get(a)) for a in ("xMin", "yMin", "xMax", "yMax"))
        x, y = (left + right)/2, (top + bottom)/2
        col, row = bisect_right(xs, x)-1, bisect_right(ys, y)-1
        check(0 <= col < 3 and 0 <= row < len(ys)-1 and word.text, f"表外文字 {where}")
        # 允许城市文字伸出表格右缘，禁止跨内部列线或上下边框。
        check(xs[col] <= left and (col == 2 or right <= xs[col+1])
              and ys[row] <= top and bottom <= ys[row+1], f"疑似跨格 {where}/{row+1}")
        cells[row, col][round(y, 2)].append((left, word.text))

    rows = []
    for row in range(len(ys)-1):
        values, lines = [], []
        for col in range(3):
            cell = cells[row, col]
            value = "".join(text for y in sorted(cell) for _, text in sorted(cell[y]))
            check(value and not re.search(r"\s|\ufffd", value), f"空格或缺字 {where}/{row+1}")
            values.append(value)
            lines.append(len(cell))
        check(lines[2] == 1, f"城市断行 {where}/{row+1}")
        rows.append((values, lines))
    # 用另一个解析器的原始内容流校验整页字符和顺序，连表头也必须一致。
    actual = "".join(v for values, _ in rows for v in values)
    check(actual == "".join(page.extract_text().split()), f"双解析器字符序列不一致 {where}")
    return rows


def relaxed(name):
    # 仅作反证检查。复现 cnroad.accepted_name_hashes 的变体，绝不用来补匹配。
    for stem in (name, re.sub(r"[(（][^()（）]*[)）]", "", name)):
        for variant in (stem, stem.replace("分店", "餐厅")):
            yield digest("麦当劳" + variant.replace("麦当劳", ""))


def extract(folder, lookup):
    from pypdf import PdfReader

    for batch, (file, pages, count, checksum) in enumerate(PDFS):
        path = folder / f"coffee{batch}.pdf"
        if not path.exists():
            path = folder / file
        doc = PdfReader(io.BytesIO(read_locked(path, checksum)))
        raw = check_output(["pdftotext", "-bbox-layout", "-enc", "UTF-8", str(path.resolve()), "-"])
        xml = ET.fromstring(raw).findall(".//{*}page")
        check(len(xml) == len(doc.pages) == pages, f"页数不符 {path}")
        n = 0
        for pg, page in enumerate(doc.pages, 1):
            rows = page_rows(page, xml[pg-1], f"{batch}/{pg}")
            for row, (values, lines) in enumerate(rows, 1):
                if pg == row == 1:
                    check(values == ["餐厅" if batch == 2 else "餐厅名称", "地址", "城市"],
                          f"表头不符 {path}")
                    continue
                n += 1
                name, address, city = values
                query = digest("麦当劳" + name)
                check(all(h == query or (city, h) not in lookup for h in relaxed(name)),
                      f"宽松变体另有命中 {batch}/{n}")
                yield dict(zip(SOURCE, map(str, (batch, n, pg, row, city, *lines[:2],
                                                  digest(name), digest(address), query))))
        check(n == count, f"数据行数不符 {path}")


def render(rows, lookup):
    groups, targets, cities = {}, set(), defaultdict(Counter)
    membership = defaultdict(list)
    stats = []
    for batch, (file, pages, count, checksum) in enumerate(PDFS):
        stats.append(dict(batch=batch, file=file, pages=pages, rows=count, sha256=checksum,
                          wrapped_names=0, wrapped_addresses=0, **dict.fromkeys(STATUS, 0)))
    index = []
    previous = (-1, 0, 0, 0)
    for raw in rows:
        r = {k: raw[k] for k in SOURCE}
        batch, n, pg, row = (int(r[key]) for key in SOURCE[:4])
        last, seq, page, line = previous
        new_batch = last == -1 or seq == PDFS[last][2]
        expected = (last+1, 1) if new_batch else (last, seq+1)
        check((batch, n) == expected, f"表内次序异常 {batch}/{n}")
        positions = [(1, 2)] if new_batch else [(page, line+1), (page+1, 1)]
        check((pg, row) in positions, f"页内次序异常 {batch}/{n}")
        check(n != PDFS[batch][2] or pg == PDFS[batch][1], f"末页异常 {batch}")
        previous = batch, n, pg, row
        city = r["city"]
        key = city, r["name_sha256"], r["address_sha256"]
        group = groups.setdefault(key, len(groups)+1)
        check(batch not in membership[group], f"表内重复 {batch}/{n}")
        membership[group].append(batch)
        matches = lookup.get((city, r["query_sha256"]), [])
        check(len(matches) <= 1, f"同城多行 {group}")
        hit = matches[0] if matches else {}
        codes = hit.get("link_codes", "")
        status = ("linked" if codes == "1" else "link_conflict") if hit else "unmatched"
        r.update(group=group, status=status, notice_page=hit.get("page", ""),
                 notice_row=hit.get("row", ""), link_codes=codes)
        if len(membership[group]) == 1:
            if hit:
                target = city, hit["page"], hit["row"]
                check(target not in targets, f"同一公示关联多组 {target}")
                targets.add(target)
            cities[city][status] += 1
        stats[batch][status] += 1
        stats[batch]["wrapped_names"] += int(r["name_lines"]) > 1
        stats[batch]["wrapped_addresses"] += int(r["address_lines"]) > 1
        index.append(r)

    totals = sum(cities.values(), Counter())
    sets = Counter("+".join(map(str, v)) for v in membership.values())
    check(len(index) == 1896 and sets == {"0": 1312, "0+1": 281, "0+1+2": 7, "2": 1},
          "活动表交集不符")
    check(totals == dict(linked=1466, link_conflict=56, unmatched=79) and len(cities) == 70,
          "公示分布不符")
    city_rows = [dict(city=city, groups=sum(c.values()), **{k: c[k] for k in STATUS})
                 for city, c in sorted(cities.items())]
    summary = dict(raw_rows=len(index), groups=len(groups), cities=len(cities), membership=sets,
                   unique_notice_rows=len(targets), status=totals, batches=stats)
    return {
        "index.csv": encode(FIELDS, index),
        "cities.csv": encode(["city", "groups", *STATUS], city_rows),
        "summary.json": (json.dumps(summary, indent=2, ensure_ascii=False) + "\n").encode("utf-8"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lookup", type=Path, default=LOOKUP, help="指定公示索引路径")
    parser.add_argument("--pdf-dir", type=Path, help="从 coffee0.pdf 至 coffee2.pdf 复核原文")
    args = parser.parse_args()
    lookup = directory(args.lookup)
    raw = read_locked(HERE / "index.csv", INDEX_SHA)
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8")))
    if args.pdf_dir is not None:
        rows = extract(args.pdf_dir, lookup)
    for name, data in render(rows, lookup).items():
        check((HERE / name).read_bytes() == data, f"复算不符 {name}")
    print("PDF" if args.pdf_dir is not None else "CSV",
          "通过，1,896 行，1,601 组，1,466 单目录，56 多目录，79 无匹配。")


if __name__ == "__main__":
    main()
