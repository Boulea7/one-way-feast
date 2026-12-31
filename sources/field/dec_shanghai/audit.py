"""复算上海历史外卡商户与两个品牌目录的名称关联。只读本地快照，不输出店址。"""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from html import unescape
import io
import json
from pathlib import Path
import re
from subprocess import check_output
import sys
import unicodedata
import zlib

HERE = Path(__file__).resolve().parent
INDEX = "e2953038491d4bd2f626d3782235357f08b9dfde769b6a4ee6972246f5dbed0b"
DIGESTS = {
    "regional/cn-kfc.csv": "004e507902c34ce7b546ef73988cebaa16c96281a6050ed4c15b71bc86d5aa8b",
    "cn/notice-lookup.csv": "47a2d16a800a49dedadc5d9c1d5204417c8b596299155db586acd96ba4ca270c",
    "field/dec_bank/screen.csv": "3e625605b4c9e4f3573dbbe4acb4a0f91e9c3a8dc6a58ddaab75834cf13f4ee1",
}
PAGES = {
    "22": ("giftcard-available-stores.html", "b8b4b48d1e78c82d7232382fe90d38cc908f8d293c996f76e63d35de5f5e5baa"),
    "23": ("20230629-LBS-Store.html", "2beb033f151140c2eb3f88be957756ea463fb4433d58484b6cac0110937cf1d0"),
}
# 人工核对的反例和四项补证。只记录表内序号，不转录地址。
BANK_HOLD = {"1626": 186, "4028": 48, "4031": 119, "7492": 34, "12296": 144}
M_HOLD = {"5451": 1922, "5455": 1937, "5459": 1945, "16218": 1886}
M_EXTRA = {
    "146": ("hyphen", "23", 1748),
    "152": ("case", "23", 1806),
    "1118": ("annotation", "22", 3932),
    "16225": ("annotation", "23", 2030),
}
K_HOLD = {"7506", "7509", "13499"}
TRANSFORMS = {"hyphen": lambda s: s.replace("-", ""), "case": str.upper,
              "annotation": lambda s: re.sub(r"\([^()]*\)", "", s)}
EXPECTED = {
    "kfc": dict(linked=257, short=188, unmatched=63, source_review=6, address_review=5, qualifier=3),
    "mcd": dict(linked=212, unmatched=188, short=26, source_review=25, address_review=4, source_alias=1),
}

PDF = 'bf4a674933cb72915d249bf4f370575f423fb270fc1091667213da526fd621c9'
WORD = re.compile(r'<word xMin="(.*?)" yMin="(.*?)" xMax="(.*?)" yMax="(.*?)">(.*?)</word>')
RULE = re.compile(rb'67\.519997 ([0-9.]+) m\n698\.559998 [0-9.]+ l')


# 只比对两种已知执照字符串的摘要，不在索引或源码转录执照。
KFC_LICENSE = "e418916e670037b42761eb0b2e8d6018d40e2836652e248dbd87ac478fc8bdae"
MCD_TRUNCATED = "3222189e33fcc9938a8a1a0b6fa6bfdc415c44b94ad99bf2602ddf87381123fc"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def grids(data):
    # 从 PDF 打印指令恢复每行真实边界。续接流属于前页，按新页变换矩阵分组。
    pages = []
    for m in re.finditer(rb'\nstream\r?\n', data):
        try:
            stream = zlib.decompress(data[m.end():m.end() + 300000])
        except zlib.error:
            continue
        if b'BT' not in stream or b'Tf' not in stream:
            continue
        if stream.startswith(b'0.750000 '):
            pages.append([])
        for y in RULE.findall(stream):
            pages[-1].append(round(float(y) * 0.75 + 0.24, 2))
    return [sorted(set(ys)) for ys in pages]


def read_cells(page, ys):
    # 用词框中心落到行列，按纵向行组与横坐标拼接，避免跨行文字错位。
    lines = [[[] for _ in range(6)] for _ in ys[:-1]]
    for x1, y1, x2, y2, raw in WORD.findall(page):
        x = (float(x1) + float(x2)) / 2
        y = (float(y1) + float(y2)) / 2
        i = bisect_right(ys, y) - 1
        if 0 <= i < len(lines):
            j = bisect_right((72.24, 99, 178.68, 248.4, 419.88), x)
            lines[i][j].append((y, float(x1), unescape(raw)))
    for row in lines:
        values = []
        for cell in row:
            chunks = []
            last = -10
            for y, x, text in sorted(cell):
                if y - last > 2:
                    chunks.append([])
                    last = y
                chunks[-1].append((x, text))
            values.append(''.join(t for line in chunks for _, t in sorted(line)))
        yield values


DISTRICTS = set('长宁区 浦东新区 杨浦区 徐汇区 松江区 青浦区 普陀区 闵行区 静安区 嘉定区 黄浦区 虹口区 金山区 奉贤区 宝山区 崇明区'.split())
OTHER = re.compile('麦咖|麦乐|甜品站|肯德|肯徳|肯得|肯.*基|德基|百胜|京饴|翌百|新彤|励煜|叶成乾|金色拱|金拱|麦.*劳|当劳|麦当|麥當|kentuc|mccaf|mcd|kfc')
HEADER = ['序号', '行政区', '商户品牌名称/门店名称', '商户营业执照名称', '商户地址', '可受理外卡种类']


def clean(s):
    return re.sub(r'\W', '', unicodedata.normalize('NFKC', s).lower())


def classify(name, company):
    identity = clean(name + company)
    k = re.search('肯[德徳得]基|kfc|kentuckyfriedchicken', identity)
    m = re.search('麦当劳|麥當勞|金拱门|mcdonald', identity)
    require(not (k and m), '品牌冲突')
    if k:
        require(clean(name).endswith('kfc') and digest(company) == KFC_LICENSE, '肯德基执照或名称变化')
        return 'kfc'
    if m:
        return 'mcd'
    # 新写法及已知运营企业需人工复核。
    require(not OTHER.search(identity), '疑似其他品牌写法')
    return ''


def extract(file):
    pdf = file.read_bytes()
    require(sha256(pdf).hexdigest() == PDF, 'PDF 快照不同，需先重新核验版式与规则。')
    gs = grids(pdf)
    bbox = check_output(['pdftotext', '-enc', 'UTF-8', '-bbox', str(file.resolve()), '-'])
    pages = bbox.decode('utf-8').split('<page')[1:]
    require(len(gs) == len(pages) == 366, '页数不符')
    layout = check_output(['pdftotext', '-enc', 'UTF-8', '-layout', str(file.resolve()), '-'])
    snapshot = layout.decode('utf-8').split('\f')
    rows = []
    index = 0
    for pg, (page, ys) in enumerate(zip(pages, gs), 1):
        require(ys[:2] == [80.16, 87.24] and min(b - a for a, b in zip(ys, ys[1:])) > 6, pg)
        letters = ''.join(unescape(m[4]) for m in WORD.findall(page))
        require(Counter(''.join(letters.split())) ==
                Counter(''.join(snapshot[pg - 1].split())), ('layout', pg))
        cells = read_cells(page, ys)
        hdr = next(cells)
        require(hdr == HEADER, (pg, hdr))
        for n, area, name, company, address, cards in cells:
            index += 1
            require(str(index) == n and all([name, area, company, address, cards]), (pg, n))
            brand = classify(name, company)
            if not brand:
                continue
            require(area in DISTRICTS and address.startswith('上海'), (pg, n))
            rows.append(dict(no=n, page=pg, district=area, brand=brand, name=name,
                             address=address, company=company))
    require(index == 16887, '原表序号不连续')
    require(Counter(r['brand'] for r in rows) == dict(kfc=522, mcd=456), '品牌行数不符')
    return rows


def tag(rows):
    names = defaultdict(list)
    addresses = defaultdict(list)
    for r in rows:
        names[r['brand'], clean(r['name'])].append(r['no'])
        addresses[r['brand'], clean(r['address'])].append(r['no'])
    require([group for group in names.values() if len(group) > 1] == [['9314', '9323']], '重名集合变化')
    require([group for group in addresses.values() if len(group) > 1] ==
            [['9344', '9345', '9346', '9347', '9348']], '同址集合变化')
    for r in rows:
        addr, n = r['address'], r['no']
        flags = []
        if r['name'] == '#N/A':
            flags.append('company_only')
        if digest(r['company']) == MCD_TRUNCATED:
            flags.append('company_cut')
        if any(a != r['district'] and a in addr for a in DISTRICTS):
            flags.append('district_conflict')
        if len(names[r['brand'], clean(r['name'])]) > 1:
            flags.append('shared_name')
        if len(addresses[r['brand'], clean(addr)]) > 1:
            flags.append('shared_address')
        if n == '9314':
            flags.append('address_is_name')
        if n == '5414':
            flags.append('multiple_halls')
        if addr.endswith(('-', '号商')):
            flags.append('possible_cut')
        if addr.count('上海市') > 1:
            flags.append('repeated_city')
        if not re.search(r'\d', addr):
            flags.append('no_digit')
        if addr.count('（') + addr.count('(') != addr.count('）') + addr.count(')'):
            flags.append('parenthesis')
        r['flags'] = '|'.join(flags)
        r['match'] = ('alias' if n == '9314' else
                      'review' if set(flags) - {'company_cut', 'repeated_city'} else 'candidate')
        r['alias_of'] = '9323' if n == '9314' else ''


def cells(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")))


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def normalized(text):
    return unicodedata.normalize("NFKC", text).casefold().strip()


def regional_key(name):
    return re.sub(r"餐厅(?:\([^()]*\))?$", "", normalized(name))


def sources(root):
    def read(name):
        data = (root / "sources" / name).read_bytes()
        require(sha256(data).hexdigest() == DIGESTS[name], "目录快照变化 " + name)
        return cells(data)

    k = [r for r in read("regional/cn-kfc.csv") if r["region_zh"] == "上海"
         and r["city"] == "Shanghai" and r["decision"] == "restaurant_name"]
    notices = read("cn/notice-lookup.csv")
    all_names = Counter(r["name_sha256"] for r in notices)
    m = [r for r in notices if r["city"] == "上海市"]
    bank = {int(r["ordinal"]): r for r in read("field/dec_bank/screen.csv")
            if r["city"] == "Shanghai" and r["page"] == "shops"}
    require(len(k) == len({r["id"] for r in k}) == 681 and len(bank) == 510, "上海肯德基对照表")
    require(len(m) == 650 and sum(r["link_codes"] == "1" for r in m) == 640, "上海公示范围")
    return ({r["id"]: r for r in k}, {r["name_sha256"]: r for r in m}, all_names, bank)


def matches(row, by_stem, notices):
    name, no = row["name"], row["no"]
    found = {}
    if row["brand"] == "kfc":
        require(name.endswith("kfc"), no)
        base = stem = normalized(name[:-3])
        if base.endswith("店") and not base.endswith(("酒店", "商店", "饭店", "书店", "旅店")):
            stem = base[:-1]
        for key, rule in ((base, "k_stem"), (stem, "k_store_suffix")):
            for code in by_stem.get(key, []):
                found.setdefault(code, rule)
        return stem, found

    # 公示按品牌在前的完整名称核对。四条例外另留活动名单的行号。
    require(name.startswith("上海麦当劳") or name == "#N/A", no)
    title = "麦当劳" + name.replace("麦当劳", "")
    stem = re.sub(r"[-\s]|\([^()]*\)", "",
                  normalized(title.removeprefix("麦当劳上海").removesuffix("餐厅")))
    if digest(title) in notices:
        found[digest(title)] = "m_brand_first"
    if no in M_EXTRA:
        kind = M_EXTRA[no][0]
        key = digest(TRANSFORMS[kind](title))
        require(key in notices and key != digest(title), no)
        found[key] = "m_" + kind + "_address"
    return stem, found


def reference(no):
    if no in BANK_HOLD:
        return "shops/" + str(BANK_HOLD[no])
    if no in M_HOLD:
        return "23/" + str(M_HOLD[no])
    if no in M_EXTRA:
        _, year, pos = M_EXTRA[no]
        return year + "/" + str(pos)
    return ""


def crosswalk(local, lookup):
    kfc, notices, counts, bank = lookup
    by_stem = defaultdict(list)
    for code, row in kfc.items():
        by_stem[regional_key(row["name"])].append(code)
    pending = []
    names, targets, addresses = Counter(), Counter(), Counter()
    # 所有原始行都参与同名、同址和目标冲突检查，包括已标记待核的行。
    for row in local:
        brand = row["brand"]
        stem, found = matches(row, by_stem, notices)
        names[brand, stem] += 1
        addresses[brand, normalized(row["address"])] += 1
        targets.update((brand, code) for code in found)
        pending.append((row, stem, found))

    result = []
    for row, stem, found in pending:
        no, brand = row["no"], row["brand"]
        out = {k: row[k] for k in ("no", "page", "district", "brand", "flags", "match", "alias_of")}
        out.update(name_sha256=digest(row["name"]), address_sha256=digest(row["address"]),
                   status="", rule="", code="", notice_name_sha256="", notice_page="",
                   notice_row="", evidence=reference(no))
        if row["match"] != "candidate":
            status = "source_" + row["match"]
        elif names[brand, stem] != 1 or addresses[brand, normalized(row["address"])] != 1:
            status = "duplicate"
        elif len(stem) < 3:
            status = "short"
        elif not found:
            status = "unmatched"
        elif len(found) != 1:
            status = "ambiguous"
        else:
            key, rule = next(iter(found.items()))
            if targets[brand, key] != 1:
                status = "ambiguous"
            elif brand == "mcd" and (notices[key]["link_codes"] != "1" or counts[key] != 1):
                status = "ambiguous"
            elif no in K_HOLD:
                status = "qualifier"
            elif no in BANK_HOLD or no in M_HOLD:
                if no in BANK_HOLD:
                    b = bank[BANK_HOLD[no]]
                    require(b["regional_id"] == key and b["street_no"] not in row["address"], no)
                status = "address_review"
            else:
                status = "linked"
                out["rule"] = rule
                if brand == "kfc":
                    out["code"] = key
                else:
                    notice = notices[key]
                    out.update(notice_name_sha256=key, notice_page=notice["page"], notice_row=notice["row"])
        out["status"] = status
        result.append(out)
    return result


def historical(root, directory, local):
    # 可选的第三层核验。沿用本仓库的标准库解析器，不向远端发送请求。
    sys.path.insert(0, str(root))
    from sources.cn.audit import Table
    tables = {}
    for year, (file, expected) in PAGES.items():
        parser = Table()
        parser.feed((directory / file).read_text(encoding="utf-8-sig"))
        body = json.dumps(parser.rows[1:], ensure_ascii=False, separators=(",", ":"))
        require(digest(body) == expected, file)
        tables[year] = parser.rows
    by_no = {r["no"]: r for r in local}
    for no in M_HOLD.keys() | M_EXTRA.keys():
        row = by_no[no]
        if no in M_EXTRA:
            kind, year, pos = M_EXTRA[no]
            transform = TRANSFORMS[kind]
        else:
            year, pos = "23", M_HOLD[no]
            transform = str
        name, address = tables[year][pos][:2]
        require(transform(name.replace("麦当劳", "")) == transform(row["name"].replace("麦当劳", "")), no)
        street = re.search(r"[\u4e00-\u9fff]{1,2}(?:路|街|道)\d+(?:-\d+)?[号弄]", address)
        require(street and ((street[0] in row["address"]) == (no in M_EXTRA)), "历史门牌 " + no)


def verify(rows, lookup):
    kfc, notices, counts, bank = lookup
    require(len(rows) == len({r["no"] for r in rows}) == 978, "原表序号")
    for brand, expected in EXPECTED.items():
        require(Counter(r["status"] for r in rows if r["brand"] == brand) == expected, brand)
    seen = set()
    last, page = 0, 0
    for r in rows:
        no = r["no"]
        require(last < int(no) <= 16887 and max(1, page) <= int(r["page"]) <= 366, no)
        last, page = int(no), int(r["page"])
        require(r["district"] in DISTRICTS and r["evidence"] == reference(no), no)
        require(all(re.fullmatch(r"[a-f0-9]{64}", r[k]) for k in ("name_sha256", "address_sha256")), no)
        if no in BANK_HOLD:
            require(bank[BANK_HOLD[no]]["regional_id"] in kfc, no)
        if no in BANK_HOLD or no in M_HOLD:
            require(r["status"] == "address_review", no)
        if r["status"] != "linked":
            require(not any(r[k] for k in ("code", "notice_name_sha256", "notice_page",
                                          "notice_row", "rule")), no)
            continue
        key = r["code"] or r["notice_name_sha256"]
        require(key not in seen and r["match"] == "candidate" and not r["alias_of"], no)
        seen.add(key)
        if r["brand"] == "kfc":
            require(r["code"] in kfc and not (r["notice_name_sha256"] or r["notice_page"]
                                              or r["notice_row"]), no)
            require(r["rule"] in ("k_stem", "k_store_suffix") and
                    len(regional_key(kfc[key]["name"])) >= 3, no)
        else:
            require(not r["code"] and counts[key] == 1 and key in notices, no)
            ref = notices[key]
            require((ref["link_codes"], ref["page"], ref["row"]) ==
                    ("1", r["notice_page"], r["notice_row"]), no)
            expect = "m_" + M_EXTRA[no][0] + "_address" if no in M_EXTRA else "m_brand_first"
            require(r["rule"] == expect, no)
    require(len(seen) == 469, "唯一目标数量")


def render(rows):
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode("utf-8")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=HERE.parents[2], help="仓库根目录")
    cli.add_argument("--pdf", type=Path, help="上海市商务委 2023 年 11 月 PDF")
    cli.add_argument("--pages", type=Path, help="两张麦当劳历史网页的本地目录，须同时提供 --pdf")
    cli.add_argument("--write", action="store_true", help="核准 PDF 和索引摘要后重新输出 index.csv")
    args = cli.parse_args()
    if (args.write or args.pages) and not args.pdf:
        cli.error("--write 或 --pages 需要 --pdf")
    lookup = sources(args.root)
    target = HERE / "index.csv"
    if args.pdf:
        local = extract(args.pdf)
        tag(local)
        if args.pages:
            historical(args.root, args.pages, local)
        rows = crosswalk(local, lookup)
        data = render(rows)
    else:
        data = target.read_bytes()
        rows = cells(data)
    require(sha256(data).hexdigest() == INDEX, "索引摘要变化")
    verify(rows, lookup)
    if args.write:
        target.write_bytes(data)
    require(target.read_bytes() == data, "索引内容不符")
    steps = "离线索引" + ("、PDF 全量复算" if args.pdf else "") + ("、历史页面" if args.pages else "")
    print(f"{steps}通过。978 条历史记录，名称关联 469 条，肯德基 257 条，麦当劳 212 条。")


if __name__ == "__main__":
    main()
