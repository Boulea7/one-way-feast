"""Audit only the explicit decisions in duplicates.csv and conflicts.csv.

Street names do not identify a restaurant. Both coordinates are compared with
the locator and the national directory. Exceptions are tied to named cases.
"""
from collections import Counter
import re
import unicodedata

from tools.extra import csv_bytes, deliver
from tools.revised_points import REMOVE, evidence
from tools.verify import distance, expect

DIR = "sources/field/dec_mexico/"
LOCATOR = "https://kfc.com.mx/stores/"
# These entries use a side street or a different address format in DENUE.
STREETS = {
    "MX61": ("MIGUEL A. SALGADO", "622", "Constituyentes"),
    "MX93": ("CÉFIRO", "9", "Ocaso"),
    "MX174": ("HILARIO MEDINA", "2503", "VICENTE VALTIERRA"),
    "MX396": ("30 NORTE", "", "BENITO JUÁREZ"),
}
OTHER = {"k-2395b63a7822b", "k-0dc2f4086b7d5", "add-113ad27618280", "k-8ad7667e354d5"}


def canonical(text):
    ascii_name = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return " ".join(re.findall("[a-z0-9]+", ascii_name))


def gap(a, b):
    return 1000*distance(a, b)


def review(here, old, signals, obs, markers, pairs, conflict, write):
    checks, retired = [], []
    keep = {r["keep"] for r in pairs.values()}
    expect(len(pairs) == 17 and len(keep) == len({r["marker"] for r in pairs.values()}) == 16
           and len({r["denue"] for r in pairs.values()}) == 16 and not pairs.keys() & keep
           and OTHER <= old.keys() - pairs.keys(), "KFC Mexico retained stations")
    for sid, r in pairs.items():
        key, code, n = r["marker"], r["denue"], r["house"]
        saved, removed, pin, row, reg = old[r["keep"]], old[sid], markers[key], obs[code], signals[code]
        expect(all(p["country"] == "MX" and p["brand"] == "kfc" for p in [saved, removed])
               and reg["candidate"] == "kfc" and r["url"] == LOCATOR + pin["slug"], sid)
        street = canonical(r["street"])
        for address in (saved["address"], removed["address"], r["listed"]):
            expect(re.search(r"(?<!\d)" + n + r"(?!\d)", address), sid+" house")
            # The city also calls the Eduardo Molina avenue Eje 3 Oriente.
            name = "eje 3 ote" if key == "MX57" and address == r["listed"] else street
            expect(name in canonical(address), sid+" street")
        if key in STREETS:
            road, number, corner = STREETS[key]
            expect(row["nom_vial"] == road and row["numero_ext"] == number and
                   corner in {row[f"nom_v_e_{i}"] for i in range(1, 4)}, sid+" corner")
        else:
            expect(row["numero_ext"] == n and
                   ("camelinas" if key == "MX80" else street) in canonical(row["nom_vial"]), sid+" register")
        kp, kd, rp, rd = (gap(v, other) for v in (saved, removed) for other in (pin, reg))
        expect(kp < 30 and kd < (111 if key == "MX57" else 47) and min(rp, rd) > 390
               and gap(saved, removed) > 390, sid+" spatial evidence")
        expect(min((gap(p, pin), p["id"]) for p in old.values()
                   if p["brand"] == "kfc" and p["country"] == "MX")[1] == saved["id"], sid+" nearest")
        checks.append(dict(drop=sid, keep=saved["id"], marker=key, denue=code,
                           between_m=f"{gap(saved, removed):.2f}", keep_brand_m=f"{kp:.2f}",
                           drop_brand_m=f"{rp:.2f}", keep_denue_m=f"{kd:.2f}", drop_denue_m=f"{rd:.2f}"))
        retired.append(dict(id=sid, reason=r["reason"], url=r["url"], same_as=saved["id"],
                            action="omit", review_file=DIR+"duplicates.csv|"+DIR+"observations.csv",
                            second_url=r["support"]))

    # 7027: an erroneous city is established. An allocation to a particular
    # restaurant, kiosk or service counter in the mall is not established.
    expect(list(conflict) == ["m-da1edbf320eba"], "Acapulco conflict")
    r = next(iter(conflict.values()))
    wrong = old[r["id"]]
    expect(wrong["ref"] == r["ref"] == "7027" and wrong["city"].lower() == "acapulco"
           and wrong["country"] == "MX" and wrong["brand"] == "mcd", r["id"])
    compare = r["denue"].split("|")
    expect(compare == ["6329042", "6329039"] and gap(*[signals[k] for k in compare]) < 3,
           "La Gran Plaza registry points")
    for store, code, label in zip(r["other"].split("|"), compare, ["KAP", "027"], strict=True):
        p = old[store]
        expect(p["ref"] == label and "1632" in p["address"] and obs[code]["numero_ext"] == "1632"
               and label in obs[code]["nom_estab"] and gap(p, signals[code]) < 80
               and 563000 < gap(wrong, p) < 563500, "Acapulco references")
    retired.append(dict(id=r["id"], reason=r["reason"], url=r["url"], same_as="", action="omit",
                        review_file=DIR+"conflicts.csv|"+DIR+"observations.csv", second_url=r["support"]))
    for entry in retired:
        evidence(entry)
    expect(Counter(bool(r["same_as"]) for r in retired) == {True: 17, False: 1}, "Extra omissions")
    deliver(here/"distances.csv", csv_bytes(list(checks[0]), checks), write)
    deliver(here/"retired.csv", csv_bytes(REMOVE, retired), write)
