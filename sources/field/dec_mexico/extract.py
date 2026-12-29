"""Reproduce the Mexico screen from the 32 DENUE 05/2026 mxcensus state files.

No network access by default. Use --fetch to retrieve missing files in a separate
cache. The only extracts written to the repository are the columns below.
"""
import argparse
from collections import Counter
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.field.dec_recheck.audit import rows
from tools.extra import csv_bytes, deliver
from tools.verify import expect

FOLDER = "https://huggingface.co/buckets/gperaza/mxcensus/resolve/"
PATTERN = ("KFC|KENT[AUO]?C*[KQ][IYE]|KENTU?C+Y|KENTU|M[AC]?C?D[AO]+N[AO][LR]|"
           "M[AC]?C?D[AO]+N[AE]|MCCAFE|MCCAFÉ|MCDON|MACDON")
FIELDS = ("id clee nom_estab codigo_act nom_vial numero_ext letra_ext numero_int letra_int nom_v_e_1 "
          "nom_v_e_2 nom_v_e_3 nom_CenCom num_local cod_postal cve_ent municipio "
          "ageb manzana latitud longitud fecha_alta").split()
SIGNALS = "id candidate codigo_act lat lon".split()
CROSS = {"6256246", "6795425", "6301913", "9404868", "6273251", "6309774", "6329039", "6329042"}


def classify(raw):
    """A name/sector filter. Neither the name nor a match adds a store."""
    latin = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode().upper()
    name = re.sub(r"[^A-Z0-9]+", " ", latin).strip()
    if re.search(r"POSTRE|HELADO|KIOSCO|(?<!LA )\bISLA\b|M[C ]+CAFE", name):
        return
    if re.search(r"(?:^| )MA?C ?DON(?:AL|AD|LAD)|^M\d{5} .*DONAL", name):
        return "mcd"
    if re.search(r"ESTILO|TIPO|ESTL|FUERZA|ESTIL|FRITURAS|KENTUCKY DERBY|EMPRESA|OFICINA|BODEGA|ESCUELA", name):
        return
    if re.search(r"(?:\b|\d)K ?F ?C\b|KENT[UO]C?[KH]Y FR(?:IEN(?:DS?)?|AY|IE|EI|Y|I|E)D? ?CHI", name):
        return "kfc"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def cached(state, cache, fetch):
    p = cache / state["file"]
    if fetch and not p.exists():
        cache.mkdir(parents=True, exist_ok=True)
        part = p.with_suffix(".part")
        # Only the public mirror is queried. Verify the pinned content before use.
        subprocess.run(["curl", "--proto", "=https", "--proto-redir", "=https", "--retry", "2",
                        "--connect-timeout", "18", "--max-time", "360", "-fsSL",
                        "-o", str(part), FOLDER+p.name], check=True)
        expect(digest(part) == state["sha256"], p.name)
        part.replace(p)
    expect(p.stat().st_size == int(state["size"]) and digest(p) == state["sha256"], p.name)
    return str(p)


def verify_states():
    data = list(rows(HERE/"states.csv"))
    expected = [f"denue_202605_{i:02d}.parquet" for i in range(1, 33)]
    expect([s["file"] for s in data] == expected and all(
        re.fullmatch("[a-f0-9]{64}", s["sha256"]) for s in data), "Incomplete DENUE states")
    expect(sum(int(s["count"]) for s in data) == 6_138_075
           and sum(int(s["candidates"]) for s in data) == 1791, "Wrong May 2026 counts")
    return data


def screen(cache, fetch=False, write=False):
    import duckdb
    selected = CROSS | {p["denue"] for name in ("review", "other", "duplicates") for p in rows(HERE/(name+".csv"))
                        if p["denue"]}
    evidence, signals = [], []
    query = (f"SELECT {','.join(FIELDS)}, raz_social = 'GRUPO XALAPA' AS grupo_xalapa "
             "FROM read_parquet(?) WHERE regexp_matches("
             "regexp_replace(upper(strip_accents(nom_estab)), '[^A-Z0-9]', '', 'g'), ?) ORDER BY id")
    with duckdb.connect(config={"threads": 1, "memory_limit": "480MB"}) as db:
        for state in verify_states():
            path = cached(state, cache, fetch)
            count, = db.execute("SELECT count(*) FROM read_parquet(?)", [path]).fetchone()
            result = db.execute(query, [path, PATTERN]).fetchall()
            expect(count == int(state["count"]) and len(result) == int(state["candidates"]), path)
            for raw in result:
                r = {k: "" if v is None else str(v).strip() for k, v in zip(FIELDS, raw)}
                brand = classify(r["nom_estab"])
                if not brand or not r["codigo_act"].startswith("72"):
                    continue
                signals.append(dict(id=r["id"], candidate=brand, codigo_act=r["codigo_act"],
                                    lat=r["latitud"], lon=r["longitud"]))
                if r["id"] in selected:
                    # Omit unrelated trade names and all contact data.
                    if r["id"] in {"2874259", "3983954", "10290140"}:
                        r["nom_estab"] = ""
                    if r["id"] in {"11786131", "12296890"}:
                        expect(raw[-1] is True, "Verify the two Veracruz operators again")
                    r["operator_check"] = "Grupo Xalapa" if raw[-1] else ""
                    evidence.append(r)
    expect({p["id"] for p in evidence} == selected and len(evidence) == len(selected), "Missing evidence")
    expect(Counter(p["candidate"] for p in signals) == {"kfc": 512, "mcd": 419}, "Filter changed")
    for name, columns, items in (("signals", SIGNALS, signals),
                                 ("observations", FIELDS+["operator_check"], evidence)):
        deliver(HERE/(name+".csv"), csv_bytes(columns, sorted(items, key=lambda x: int(x["id"]))), write)
    print(f"32 states, 6,138,075 rows, 1,791 broad matches, {len(signals)} leads, {len(evidence)} examined rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--write", action="store_true")
    screen(**vars(parser.parse_args()))
