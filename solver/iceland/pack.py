"""Strip Overpass results to the fields needed for the offline replay."""

import gzip
import hashlib
import json
import sys
from pathlib import Path


def main():
    source = {}
    for label, path in zip(("roads", "turns"), sys.argv[1:3], strict=True):
        raw = Path(path).read_bytes()
        data = json.loads(raw)
        if "remark" in data:
            raise ValueError(data["remark"])
        source[label + "_utc"] = data["osm3s"]["timestamp_osm_base"]
        source[label + "_sha256"] = hashlib.sha256(raw).hexdigest()
        source[label] = []
        for row in data["elements"]:
            tags = row["tags"]
            if label == "roads":
                fields = (
                    "highway",
                    "oneway",
                    "access",
                    "vehicle",
                    "motor_vehicle",
                    "motorcar",
                    "junction",
                    "area",
                    "service",
                )
                item = [
                    row["id"],
                    row["nodes"],
                    [[p["lon"], p["lat"]] for p in row["geometry"]],
                    {k: tags[k] for k in fields if k in tags},
                ]
            else:
                parts = row["members"]
                assert tags.get("except", "") in ("", "psv")
                ways = {m["role"]: m["ref"] for m in parts if m["type"] == "way"}
                via = [[m["type"], m["ref"]] for m in parts if m["role"] == "via"]
                item = [row["id"], tags["restriction"], ways.get("from"), via, ways.get("to")]
            source[label].append(item)
    source["attribution"] = (
        "© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright"
    )
    payload = json.dumps(source, separators=(",", ":"), ensure_ascii=False).encode()
    Path(sys.argv[3]).write_bytes(gzip.compress(payload, mtime=0))


if __name__ == "__main__":
    main()
