"""Re-open the itinerary editions, checking ranks, sources, distances, footprints and every map."""
import csv
from html import escape
import io
import json
import math
import re
from zipfile import ZipFile
import xml.etree.ElementTree as ET

if __package__:
    from . import export_trips as trips
else:
    import export_trips as trips


def expect(ok, msg):
    if not ok:
        raise ValueError(msg)


def verify_data(archive, member, fields):
    blob = archive.read(member)
    expect(blob.startswith(b'\xef\xbb\xbf'), member)
    reader = csv.DictReader(io.StringIO(blob.decode("utf-8-sig"), newline=""), strict=True)
    expect(reader.fieldnames == fields, f"Wrong columns in {member}")
    result = []
    numeric = {"lat","lon","seq","leg_km","total_km"}
    for row in reader:
        expect(None not in row and None not in row.values(), member)
        for k, value in row.items():
            if k in numeric:
                expect(re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?",value)
                       and math.isfinite(float(value)), f"Non-numeric {k} in {member}")
            else:
                expect(trips.safe_text(value)==value, f"Unsafe text in {member}: {k}")
        result.append(row)
    return result


def kml(archive,item):
    with ZipFile(io.BytesIO(archive.read(item))) as z:
        expect(sorted(z.namelist()) == ["doc.kml","dot.png"], item)
        expect(z.read('dot.png').startswith(b'\x89PNG'), item)
        xml = ET.fromstring(z.read('doc.kml'))
    expect(all(i.text=="dot.png" for i in xml.findall(".//{*}href")), item)
    expect(trips.CREDIT in xml.findtext("{*}Document/{*}description",""), item)
    return xml


def paths(document):
    return [[tuple(map(float,p.split(','))) for p in tag.text.split()]
            for tag in document.findall('.//{*}LineString/{*}coordinates')]


def point(row):
    return float(row["lon"]), float(row["lat"])


def distance(a,b):
    """Great-circle kilometres from tabulated locations, independent of the KML."""
    x,y = map(math.radians,a)
    X,Y = map(math.radians,b)
    h = math.sin((Y-y)/2)**2 + math.cos(y)*math.cos(Y)*math.sin((X-x)/2)**2
    return 12742.0176*math.asin(min(1,math.sqrt(h)))


def check_points(document, chapter, endpoints=False, stores=None):
    markers = document.findall(".//{*}Placemark[{*}Point]")
    expect(len(markers)==len(chapter), "Point count")
    for i,(tag,s) in enumerate(zip(markers,chapter)):
        key = s["id"]
        coords = tuple(map(float,tag.findtext("{*}Point/{*}coordinates").split(",")))
        expect(coords==point(s), f"Point mismatch for {key}")
        q = s.get("question")
        icon = "question" if q else s["brand"]
        if endpoints and i < 2:
            icon = "start" if not i else "end"
        expect(tag.findtext("{*}styleUrl")=="#"+icon, f"Marker style for {key}")
        body = tag.findtext("{*}description")
        expect(key in body and tag.findtext("{*}name").endswith(
            s["seq"]+" · "+trips.MODES[s["brand"]]), f"Marker ID for {key}")
        if q:
            expect(tag.findtext("{*}name").startswith(f'待复核 · {q["city"]} · ') and
                   all(escape(v) in body for v in (trips.WARNING, q["tag"], q["info"])) and
                   all(f'href="{escape(v)}"' in body for v in (q["url"], q["history"]) if v) and
                   ('OSM 节点历史' in body) == bool(q["history"]) and
                   ("OSM name:en · " if q["history"] else "原始地址 · ") + escape(q["tag"]) in body,
                   f"Missing review details for {key}")
        if s.get("action"):
            raw = stores[key]
            label = trips.ACTIONS[s["action"]]
            expect(tag.findtext("{*}name").startswith(label + " · ")
                   and tag.findtext("{*}Point/{*}coordinates") == f'{raw["lon"]},{raw["lat"]}'
                   and all(escape(raw[k]) in body for k in ("name", "address", "flags", "reason", "basis",
                                                            "source_id", "note", "review_file"))
                   and (not raw["review_id"] or f'复核编号 · {escape(raw["review_id"])}' in body)
                   and (not raw["radius_m"] or f'轮廓最远顶点约 {raw["radius_m"]} 米' in body)
                   and all(f'href="{escape(raw[k])}"' in body for k in ("url", "second_url") if raw[k])
                   and trips.PRECISION[raw["precision"]] in body, f"Review details for {key}")
        if "atlas_url" in s:
            expect(f'href="{escape(s["atlas_url"])}"' in body, f"Atlas URL for {key}")
            if s["precision"] in ("block","building"):
                expect("非入口" in body, f"Missing precision note for {key}")


def check_footprints(document, chapter, stores):
    tags = document.findall(".//{*}Placemark[{*}Polygon]")
    sites = []
    for s in chapter:
        if s.get("action"):
            if (s["sources"] == "osm" and s["precision"] in ("building", "block")
                    and s["ref"].startswith(("way/", "relation/"))):
                sites.append(s)
        elif s.get("precision") == "building":
            sites.append(s)
    expect(len(document.findall(".//{*}Polygon")) == len(tags) == len(sites), "Wrong reference footprint count")
    for s,tag in zip(sites,tags):
        expect("outline" in stores[s["id"]] and s["ref"] in tag.findtext("{*}description")
               and tag.findtext("{*}styleUrl") == "#reference"
               and tag.findtext("{*}name") == f'第 {s["seq"]} 站 · {trips.PRECISION[s["precision"]]}',
               f"Incorrect outline for {s['id']}")
        poly = tag.find("{*}Polygon")
        rings = re.findall(r"\(([^()]+)\)",stores[s["id"]]["outline"])
        expect(len(rings)==len(poly)>0, "Courtyard count")
        for i,(ring,kml_ring) in enumerate(zip(rings,poly)):
            boundary = "innerBoundaryIs" if i else "outerBoundaryIs"
            expect(kml_ring.tag.endswith("}"+boundary), f"Bad {boundary}")
            coords = kml_ring.findtext("{*}LinearRing/{*}coordinates")
            points = [tuple(map(float,p.split(","))) for p in coords.split()]
            raw = [tuple(round(float(x),7) for x in p.split()) for p in ring.split(",")]
            expect(points[0]==points[-1] and (points==raw or points==raw[::-1]),"Changed footprint")
            area = math.fsum(x*Y-y*X for (x,y),(X,Y) in zip(points,points[1:]))
            expect(area>0 if i==0 else area<0, "Incorrect KML ring winding")


def check_index(row, stops, before):
    first,last = stops[0],stops[-1]
    fields = dict(chapter=first["chapter"], start_seq=first["seq"], end_seq=last["seq"],
                  kfc=str(sum(s["brand"]=="kfc" for s in stops)),
                  mcd=str(sum(s["brand"]=="mcd" for s in stops)),
                  added=str(sum(not s["film_seq"] for s in stops)),
                  buildings=str(sum(s["precision"]=="building" for s in stops)),
                  country_codes="|".join(dict.fromkeys(s["country"] for s in stops)),
                  total_km=last["total_km"], first_id=first["id"], last_id=last["id"],
                  atlas_url=first["atlas_url"])
    expect(all(row[k]==v for k,v in fields.items()), f"Index issue in {row['chapter']}")
    expect(abs(float(row["km"])+before-float(row["total_km"])) < 1e-8, "Index mileage")


def check_maps(archive,prefix,route,stores,members):
    total = len(route)
    width = trips.CHAPTER
    coords = [point(s) for s in route]
    overview = kml(archive,prefix+"overview.kmz")
    members.add(prefix+"overview.kmz")
    disputed = [s for s in route if s.get("question")]
    if disputed:
        member = prefix+"questions.csv"
        members.add(member)
        rows = verify_data(archive, member, trips.QUESTION_FIELDS)
        for row, stop in zip(rows, disputed, strict=True):
            q = stop["question"]
            history = f'https://www.openstreetmap.org/node/{q["osm"]}/history' if "osm" in q else ""
            expected = stop | q | {"history": history}
            expect(all(row[k] == trips.safe_text(expected[k]) if k not in ("lat","lon")
                       else row[k] == expected[k] for k in row), f"Wrong review for {stop['id']}")
    middle = route[1:-1]
    check_points(overview, [route[0], route[-1], *(s for s in middle if s.get("question")),
                            *(s for s in middle if s.get("action"))], endpoints=True, stores=stores)
    index = None
    if prefix in ("control/", "record/", "revised/"):
        index = verify_data(archive,prefix+"chapters.csv",trips.INDEX_FIELDS)
        members.add(prefix+"chapters.csv")
        expect(len(index)==math.ceil(total/width), "Incomplete chapter index")
    lines = []
    for i in range(0,total,width):
        part = route[i:i+width]
        relative = f"chapters/{i+1:05d}-{i+len(part):05d}.kmz"
        expect(all(s["chapter"]==relative for s in part), "Wrong chapter reference")
        name = prefix+relative
        members.add(name)
        document = kml(archive,name)
        check_points(document,part,stores=stores)
        check_footprints(document,part,stores)
        if index:
            check_index(index[i//width],part,float(route[i-1]["total_km"]) if i else 0.)
        paths_here = paths(document)
        expected = [[(round(x,7),round(y,7)) for x,y in line]
                    for line in trips.split_line(coords[max(0,i-1):i+width])]
        expect(paths_here==expected, f"Chapter arcs: {name}")
        for line in paths_here:
            for a,b in zip(line,line[1:]):
                expect(abs(a[0]-b[0])<=180.00001 and distance(a,b)<=math.pi*6371.0088/720+.0001,
                       f"Seam or step: {name}")
        lines.extend(paths_here)
    expect(paths(overview)==lines, "Overview does not match chapters")
    return math.ceil(total/width)


def check_stops(mode,route,source_file,stores,ranks):
    ids = [s["id"] for s in route]
    expected = {k for k,q in stores.items() if mode=="both" or q["brand"]==mode}
    expect(len(ids)==len(expected) and set(ids)==expected and ids[0]!=ids[-1], "Stop ID or brand coverage")
    if len(ranks)==1:
        expect([key for key in ids if key in ranks[0]]==list(ranks[0]),"Changed film order in supplement")
    questions = trips.questions()
    total = 0
    for i,(s,orig) in enumerate(zip(route,trips.rows(source_file),strict=True)):
        key = s["id"]
        src = stores[key]
        if key in questions and not src.get("action"):
            q = questions[key]
            expect(src["brand"] == q["brand"] and src["country"] == q["cc"]
                   and ("osm" in q or src["address"] == q["tag"]), f"Wrong disputed stop {key}")
            s["question"] = q
            src = dict(src, flags=(src["flags"]+"|question").strip("|"))
        expect(s["seq"]==str(i+1) and all(s[k]==orig[k] for k in trips.COLUMNS), f"Order or length at {key}")
        for k in ("lat","lon","name","address","city","region","country","evidence","brand","sources","ref","flags"):
            expect(s[k]==(src[k] if k in ("lat","lon") else trips.safe_text(src[k])), f"{key} {k}")
        length = distance(point(route[i-1]),point(s)) if i else 0.
        total += length
        expect(abs(float(s["leg_km"])-length)<1e-6 and abs(float(s["total_km"])-total)<1e-5,
               f"Geodesic mismatch at {key}")
        if len(ranks)>=2:
            edition = {2: "control", 3: "record", 4: "revised"}[len(ranks)]
            if edition == "revised":
                expect(s["record_seq"] == ranks[3].get(key, "") and s["action"] == src.get("action", ""),
                       f"Record rank or revision at {key}")
            expect(s["control_seq"] == (s["seq"] if edition=="control" else ranks[2].get(key,"")),
                   f"Bad control rank for {key}")
            expect(s["film_seq"]==ranks[0].get(key,"") and s["supplement_seq"]==ranks[1].get(key,""),
                   f"Bad rank for {key}")
            expect(s["atlas_url"]==f"{trips.ATLAS}?edition={edition}&route={mode}&view=stop&stop={key}",
                   f"Bad web link for {key}")
            expect(s["visited_on"]==s["notes"]=="" and s["precision"]==src.get("precision",""),
                   f"Checklist or precision at {key}")
    return {s["id"]:s["seq"] for s in route}


def verify_revised(archive, folder, mode, stores, ranks, members, readme):
    current, removed = trips.revised_stores(folder, stores)
    route = verify_data(archive, "revised/itinerary.csv", trips.REVISED_FIELDS)
    positions = check_stops(mode, route, folder/f"{mode}.csv", current, ranks)
    members.update({"revised/itinerary.csv", "revised/extra.csv", "revised/remove.csv", "revised/bounds.json"})
    extras = verify_data(archive, "revised/extra.csv", trips.REVISED_EXTRA)
    expected = (s for s in route if s["id"] not in ranks[0] or s["id"] in removed)
    for s, row in zip(expected, extras, strict=True):
        src = current[s["id"]]
        for k in trips.REVISED_EXTRA:
            value = s[k] if k in s else trips.safe_text(src.get(k, ""))
            expect(row[k] == value, f"Revised evidence {k} for {s['id']}")
    deleted = verify_data(archive, "revised/remove.csv", trips.REMOVED_FIELDS)
    old = (key for key in ranks[3] if key in removed)
    for key, row in zip(old, deleted, strict=True):
        src = dict(removed[key], record_seq=ranks[3][key], action=current.get(key, {}).get("action", "omit"),
                   revised_seq=positions.get(key, ""), atlas_url=trips.atlas(mode, key))
        for k, value in row.items():
            expect(value == (src[k] if k in ("lat", "lon") else trips.safe_text(src[k])),
                   f"Removal {k} for {key}")
    bounds = trips.revised_bounds(folder, mode, route)
    expect(json.loads(archive.read("revised/bounds.json")) == {mode: bounds}, "Changed bounds")
    summary = f"{len(route):,} 站 · {float(route[-1]['total_km']):,.2f} km"
    buildings = [s for s in route if s["precision"] == "building"]
    outlines = sum("outline" in current[s["id"]] for s in buildings)
    expect(all(k in readme for k in ("默认查看复核版", "revised/overview.kmz",
                                    trips.atlas(mode, edition="revised"), summary,
                                    f"复核版共 {len(buildings)} 个楼宇参考点，其中 {outlines} 个有楼宇轮廓",
                                    f"{bounds['lower_km']} km", f"{bounds['gap_ceiling_pct']}%",
                                    route[0]["id"], route[-1]["id"])), "Wrong revised summary")
    volumes = check_maps(archive, "revised/", route, current, members)
    print(mode, "revised", summary, volumes, "chapters checked", flush=True)


def verify_archive(file,data,mode,legacy=False,revised=None):
    with ZipFile(file) as archive:
        expect(archive.testzip() is None, file)
        members = {"README.txt", *trips.LICENSES}
        readme = archive.read("README.txt").decode()
        for name in trips.LICENSES:
            expect(archive.read(name)==(trips.ROOT/name).read_bytes(),name)
        stores, ranks = {}, []
        versions = [("", "routes",trips.rows(data/"stores.csv")),
                    ("supplement/","updates",trips.additions(data))]
        if not legacy:
            versions.extend([("control/","records/control",()), ("record/","records",trips.record_additions(data))])
            expect((revised or ("默认查看扩展版" in readme and "record/overview.kmz" in readme)) and
                   all(trips.atlas(mode, edition=e) in readme for e in ("record","control")), "Wrong default or URL")
        for prefix,source,entries in versions:
            for record in entries:
                expect(record["id"] not in stores and record["brand"] in ("kfc","mcd"), record["id"])
                stores[record["id"]] = record
            latest = source in ("records/control", "records")
            fields = trips.RECORD_FIELDS if latest else trips.FIELDS
            route = verify_data(archive,prefix+"itinerary.csv",fields)
            members.add(prefix+"itinerary.csv")
            ranks.append(check_stops(mode,route,data/source/(mode+".csv"),stores,ranks))
            if prefix:
                columns = trips.REVIEW_FIELDS if latest else trips.EXTRA_FIELDS
                added = verify_data(archive,prefix+"extra.csv",columns)
                members.add(prefix+"extra.csv")
                ordered = [q for q in route if q["id"] not in ranks[0]]
                for s,row in zip(ordered,added,strict=True):
                    raw = stores[s["id"]]
                    for k in columns:
                        value = s[k] if k in s else trips.safe_text(raw[k])
                        expect(row[k]==value, f"Evidence {k} for {s['id']}")
            volumes = check_maps(archive,prefix,route,stores,members)
            summary = f"{len(route):,} 站"
            length = f"{float(route[-1]['total_km']):,.2f} km"
            expect(summary in readme and length in readme, "Summary mismatch")
            if any(s.get("question") for s in route):
                expect(trips.WARNING in readme and "questions.csv" in readme, "Missing risk note")
            if source=="records":
                expect(all(s["id"] in readme for s in (route[0],route[-1])), "Endpoint mismatch")
            print(file.name,source,summary,length,volumes,"chapters checked",flush=True)
            del route
        if revised:
            verify_revised(archive, revised, mode, stores, ranks, members, readme)
        expect(sorted(members)==sorted(archive.namelist()),"Unexpected or duplicate file")


if __name__=="__main__":
    args = trips.trip_args(__doc__)
    for mode in trips.MODES:
        verify_archive(args.output/f"feast-{mode}.zip", args.folder, mode, args.legacy, args.revised)
