# One Way Feast

[简体中文](README.md)

[![Explore the globe, burger and bucket in One Way Feast](docs/tabletop-en.jpg)](https://boulea7.github.io/one-way-feast/)

[Map data © OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [Build the desk atlas](studio/dispatch/) · [Blender file and three 4K stills](https://github.com/Boulea7/one-way-feast/releases/download/v1.3.0/feast-tabletop.zip)

[Explore the globe](https://boulea7.github.io/one-way-feast/) · [Watch with English captions](https://boulea7.github.io/one-way-feast/?view=film) · [Download the 4K dual-audio master](https://github.com/Boulea7/one-way-feast/releases/latest/download/one-way-feast-4k-clean.mp4) · [The Iceland film](https://boulea7.github.io/one-way-feast/?view=ice) · [All eight films](https://boulea7.github.io/one-way-feast/?view=watch) · [All releases](https://github.com/Boulea7/one-way-feast/releases)

**Can one traveler visit every McDonald’s or KFC in a single journey without turning back?** A continuous drive is impossible for all three versions of the question. Hawaiʻi has no road connection to the continental United States. Even within Canada, three separate road branches would each need an endpoint if the traveler could never reuse a physical road segment. One open path only has two. [Road evidence](report/roads.md)

We also solved a geometric version. Each stop ID must occur exactly once. A leg is the shorter great-circle arc on a sphere of radius 6,371.0088 km. Both endpoints are free. The routes do not return to their starting points. They are research visualizations, unsuitable for navigation.

## Choose a journey

Click a title to explore the updated globe. Each leg uses the destination's symbol. McDonald's gets a solid gold line and circles, KFC a dashed red line and squares. Use the `record/` folder in each download for the expanded routes. The 84-second film, the three tracking shots and the PDF retain the original December 19 snapshot. The map packages contain the ordered stops, coordinates, cumulative distances, source information, an overview and chapters of up to 500 stops each.

| Expanded routes, 26 Dec 2026 | Stops | Distance | At most this far above the optimum | CSV + KMZ |
|---|---:|---:|---:|---|
| [KFC](https://boulea7.github.io/one-way-feast/?edition=record&route=kfc) | 24,375 | 486,832.77 km | 0.83% | [Download](https://github.com/Boulea7/one-way-feast/releases/download/v1.2.0/feast-kfc.zip) |
| [McDonald’s](https://boulea7.github.io/one-way-feast/?edition=record&route=mcd) | 41,828 | 544,446.18 km | 0.96% | [Download](https://github.com/Boulea7/one-way-feast/releases/download/v1.2.0/feast-mcd.zip) |
| [Both](https://boulea7.github.io/one-way-feast/?edition=record&route=both) | 66,203 | 662,550.64 km | 0.82% | [Download](https://github.com/Boulea7/one-way-feast/releases/download/v1.2.0/feast-both.zip) |

The joint route is 368,728 km shorter than our two single-brand journeys combined. Its longest leg, between Hawaiʻi and Tahiti, is about 4,160 km. Visiting three stops a day would take roughly 60.4 years. If we could solve all three exactly, combining the journeys would save between 35.18% and 36.28%.

The [optimizer](solver/path/TRANSFER.md) supplies feasible routes. [Separate lower bounds](solver/bound/REGIONS.md) cover all pairs of stops, so the worst-case excess is bounded by `route length / lower bound − 1`. We round this percentage up. Global optimality remains open. Our geometric checks found no repeated IDs or undirected edges, no interior crossings and no positive-length overlaps. Two consecutive IDs in the joint route share a coordinate. In [Iceland](https://boulea7.github.io/one-way-feast/?view=game), eight KFC stops are small enough to [enumerate all 40,320 orders](report/iceland.md).

## Coverage matters

We combined 265,246 geolocated candidate records from Overture, Foursquare, All The Places and OpenStreetMap. The December film snapshot contains 65,843 stop IDs across 164 countries and territories. At 30 September 2026 [McDonald’s reported 46,554 restaurants](https://www.sec.gov/Archives/edgar/data/63908/000006390826000083/mcd-20260930.htm) and [Yum! reported 35,421 KFC units](https://www.sec.gov/Archives/edgar/data/1041061/000104106126000210/yum-20260930.htm). The sources have different dates and definitions. The ratio of those totals cannot establish store-level coverage. Closures, duplicate records and missing locations remain possible. Mainland China has the largest visible shortfall. The [official city notice index](https://boulea7.github.io/one-way-feast/?view=notices) was checked separately.

The [26 December supplement](data/updates/) adds 35 independently reviewed points from Brazil, South Korea, the UK and Japan. Each map package contains a complete `supplement/` edition. The [joint update](https://boulea7.github.io/one-way-feast/?edition=plus) has 65,878 stops and covers 665,857.85 km. We certify the unique shortest insertions under the condition that all original stops keep their relative order. [Move a point in a Brazilian mall](https://boulea7.github.io/one-way-feast/?view=rio) to see how a 60 metre change can alter the result.


The [expanded dataset](data/records/) adds 325 more points. The four editions can be [compared directly](https://boulea7.github.io/one-way-feast/?view=editions). Mainland China has 6,189 reference points against a quarterly total of 22,702 units. Compare those points with the [separate coarse directory](https://boulea7.github.io/one-way-feast/?view=directory). Try [skipping four disputed locations](https://boulea7.github.io/one-way-feast/?view=questions), where a mislabeled restaurant or a distant coordinate can change the result.

## The Switches

[![Watch the 88-second 3D film](docs/rail.jpg)](https://boulea7.github.io/one-way-feast/?view=rail)

Reconnecting a set of stops in Oklahoma can strand part of a route in a loop. Why does a second switch 930 km away fix the problem? [Operate both switches](https://boulea7.github.io/one-way-feast/?view=interlocking) or [inspect the nine replacement edges](solver/path/RELAY.md). The film compares the same 65,878 stops before and after reordering. The Peruvian example comes from the expanded edition.

[4K film with English captions](https://github.com/Boulea7/one-way-feast/releases/download/v1.2.0/one-way-feast-rail-4k.mp4) · [Five Blender scenes, editor and score](https://github.com/Boulea7/one-way-feast/releases/download/v1.2.0/feast-rail.zip) · [Download the four datasets and proofs](https://github.com/Boulea7/one-way-feast/releases/download/v1.2.0/feast-data.zip) · [Screening room](https://boulea7.github.io/one-way-feast/?view=watch)

## Thirty-nine metres

[![Play the Iceland film with English captions](docs/ice.jpg)](https://boulea7.github.io/one-way-feast/?view=ice)

Can you visit eight Icelandic KFCs without driving the same stretch of road twice? The shortest drive repeats 17.676 metres on a roundabout. Changing the starting restaurant lets you avoid that repetition for less than the length of a swimming pool.

[Compare five routing rules](https://boulea7.github.io/one-way-feast/?view=roads) · [Locate the repeated arcs](https://boulea7.github.io/one-way-feast/?view=roads&rule=baseline) · [4K with English captions](https://github.com/Boulea7/one-way-feast/releases/download/v1.3.0/one-way-feast-ice-4k.mp4) · [Four Blender scenes, editable timeline and original score](https://github.com/Boulea7/one-way-feast/releases/download/v1.3.0/feast-ice.zip)

Each stop has a pitch. Play the eight notes, change the driving rule and listen for a different opening. [Editing guide](studio/aurora/EDIT.md#english-guide)

The [Iceland street experiment](solver/iceland/) allows one-way streets and models turns. At the same eight access points, forbidding repeated road edges adds just 39.158 metres. Forbidding repeated junctions as well adds 106.035 metres over the baseline. Moving the access points into the parking roads changes the answer again. Three single exits rule out an edge-simple path. These conclusions only apply to the extracted graph. [Independent check](solver/iceland/INDEPENDENT.md)

## One mall, two answers

[![Watch the 44-second companion film](docs/brazil.jpg)](https://boulea7.github.io/one-way-feast/?view=brazil)

In São José do Rio Preto, adding one KFC takes the KFC tour 161.68 km out of its way. The combined tour already stops at a McDonald’s in the same mall. The same KFC adds just 8.62 metres. These are increases in spherical distance with the original stops in order. Walking distances inside the mall are unknown.

Jump from the [film](https://boulea7.github.io/one-way-feast/?view=brazil) to the stop at 0:11 and 0:18 to compare the two routes. At 0:38 [try the coordinate experiment](https://boulea7.github.io/one-way-feast/?view=rio). The [4K film](https://github.com/Boulea7/one-way-feast/releases/download/v1.1.0/one-way-feast-brazil-4k.mp4) includes both subtitle tracks, synthetic Mandarin narration and an alternate music and effects mix. The [Blender kit](https://github.com/Boulea7/one-way-feast/releases/download/v1.1.0/feast-brazil.zip) includes five scenes, a [bilingual edit](studio/riovse/) and the audio stems. [Offline atlas with all eight films](https://github.com/Boulea7/one-way-feast/releases/download/v1.3.0/feast-offline.zip).

## Reproduce the work

For the interactive atlas, open `docs/index.html` or run `python3 web/preview.py`. For the numerical checks, use Python 3.13, a C++17 compiler with 128-bit integer support, Node.js and npm.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install --no-deps coord-convert==0.2.1
npm --prefix web ci
make PYTHON=.venv/bin/python check rebuild-data
make PYTHON=.venv/bin/python web
```

`coord-convert` is only used by an optional sensitivity test. [Data and provenance](data/), [film notes](studio/film/), [Blender timeline](studio/timeline/), [three tracking cameras](studio/journeys/), [original music](studio/score/) and [print atlas](studio/book/) are documented in Chinese. The creative workflow uses Blender 5.3, FFmpeg, macOS fonts and Apple Metal. The master has a synthetic Mandarin narrator, a separate music and effects track, and switchable Chinese and English subtitles.

Contains © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). The combined database and derived routes are released under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). See [NOTICE.txt](NOTICE.txt) for attribution and separate source terms. This independent study is unaffiliated with the restaurant brands.
