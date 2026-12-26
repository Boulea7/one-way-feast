"""Download the two public FEHD lists and their spatial reference layers. Use an empty cache."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import sleep
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


def get(url, dest):
    if dest.exists():
        raise FileExistsError(dest)
    sleep(1.5)
    request = Request(url, headers={"User-Agent":
        "One-Way-Feast/1.0 (geographical research, github.com/Boulea7/one-way-feast)"})
    with urlopen(request, timeout=90) as resp:
        body = resp.read()
    if dest.suffix == ".json":
        assert isinstance(json.loads(body)["features"], list)
    else:
        print(dest.name, ET.fromstring(body).findtext("GENERATION_DATE"))
    dest.write_bytes(body)
    print(sha256(body).hexdigest(), dest.name)
    return body


def collect(root):
    if root.exists() and any(root.iterdir()):
        raise ValueError("Use a new cache directory. Reference data may have changed.")
    root.mkdir(parents=True, exist_ok=True)
    for name, group, prefix, layer, table in (
        ("restaurants", "Restaurants", "public", "1630036390312_58893", "FEHD_RL"),
        ("other", "OtherFood", "other", "1630036111498_75446", "FEHD_FL"),
    ):
        get(f"https://www.fehd.gov.hk/tc_chi/licensing/license/text/LP_{group}_TC.XML",
            root / (name + ".xml"))
        wfs = (f"https://portal.csdi.gov.hk/server/services/common/fehd_rcd_{layer}/MapServer/"
               f"WFSServer?service=WFS&version=2.0.0&request=GetFeature&typeNames={table}"
               "&outputFormat=GeoJSON&srsName=EPSG:4326&count=1000&resultType=results&startIndex=")
        ids = set()
        for start in range(0, 100000, 1000):
            data = get(wfs + str(start), root / f"{prefix}_{start}.json")
            features = json.loads(data)["features"]
            for item in features:
                code = item["properties"]["SEARCH02_TC"]
                if not code or code in ids:
                    raise ValueError(f"Missing or duplicate licence in {table}")
                ids.add(code)
            if len(features) < 1000:
                print(table, len(ids), "licences")
                break
        else:
            raise RuntimeError("Unexpected pagination")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    collect(cli.parse_args().cache)
