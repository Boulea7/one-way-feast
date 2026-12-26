# One Way Feast

[简体中文](README.md)

[![Watch the 84-second film with English captions](docs/cover.jpg)](https://boulea7.github.io/one-way-feast/?view=film)

[Explore the globe](https://boulea7.github.io/one-way-feast/) · [Watch with English captions](https://boulea7.github.io/one-way-feast/?view=film) · [Download the 4K dual-audio master](https://github.com/Boulea7/one-way-feast/releases/latest/download/one-way-feast-4k-clean.mp4) · [All releases](https://github.com/Boulea7/one-way-feast/releases)

**Can one traveler visit every McDonald’s or KFC in a single journey without turning back?** A continuous drive is impossible for all three versions of the question. Hawaiʻi has no road connection to the continental United States. Even within Canada, three separate road branches would each need an endpoint if the traveler could never reuse a physical road segment. One open path only has two. [Road evidence](report/roads.md)

We also solved a geometric version. Each stop ID must occur exactly once. A leg is the shorter great-circle arc on a sphere of radius 6,371.0088 km. Both endpoints are free. The routes do not return to their starting points. They are research visualizations, unsuitable for navigation.

## Choose a journey

Click a title for an unbroken flight. The map packages contain the ordered stops, coordinates, cumulative distances, source information, an overview and chapters of up to 500 stops each.

| Film snapshot, 19 Dec 2026 | Stops | Distance | At most this far above the optimum | CSV + KMZ |
|---|---:|---:|---:|---|
| [KFC](https://boulea7.github.io/one-way-feast/?view=flight&cut=kfc) | 24,126 | 486,205 km | 1.28% | [Download](https://github.com/Boulea7/one-way-feast/releases/latest/download/feast-kfc.zip) |
| [McDonald’s](https://boulea7.github.io/one-way-feast/?view=flight&cut=mcd) | 41,717 | 547,114 km | 1.72% | [Download](https://github.com/Boulea7/one-way-feast/releases/latest/download/feast-mcd.zip) |
| [Both](https://boulea7.github.io/one-way-feast/?view=flight&cut=both) | 65,843 | 665,807 km | 1.73% | [Download](https://github.com/Boulea7/one-way-feast/releases/latest/download/feast-both.zip) |

The joint route is 367,512 km shorter than our two single-brand journeys combined. Its longest leg, between Hawaiʻi and Tahiti, exceeds the length of the shortest 15,391 legs put together. Visiting three a day would take about 60 years.

The [optimizer](solver/path/) supplies feasible routes. [Separate lower bounds](solver/bound/) cover all pairs of stops, so the worst-case excess is bounded by `route length / lower bound − 1`. We round this percentage up. Global optimality remains open. Our geometric checks found no repeated IDs or undirected edges, no interior crossings and no positive-length overlaps. Two consecutive IDs in the joint route share a coordinate. In [Iceland](https://boulea7.github.io/one-way-feast/?view=game), eight KFC stops are small enough to [enumerate all 40,320 orders](report/iceland.md).

## Coverage matters

We combined 265,246 geolocated candidate records from Overture, Foursquare, All The Places and OpenStreetMap. The December film snapshot contains 65,843 stop IDs across 164 countries and territories. At 30 September 2026 [McDonald’s reported 46,554 restaurants](https://www.sec.gov/Archives/edgar/data/63908/000006390826000083/mcd-20260930.htm) and [Yum! reported 35,421 KFC units](https://www.sec.gov/Archives/edgar/data/1041061/000104106126000210/yum-20260930.htm). The sources have different dates and definitions. The ratio of those totals cannot establish store-level coverage. Closures, duplicate records and missing locations remain possible. Mainland China has the largest visible shortfall. The [official city notice index](https://boulea7.github.io/one-way-feast/?view=notices) was checked separately.

The [26 December supplement](data/updates/) adds 35 independently reviewed points from Brazil, South Korea, the UK and Japan. Each map package contains a complete `supplement/` edition. The [joint update](https://boulea7.github.io/one-way-feast/?edition=plus) has 65,878 stops and covers 665,857.85 km. We certify the unique shortest insertions under the condition that all original stops keep their relative order. [Move a point in a Brazilian mall](https://boulea7.github.io/one-way-feast/?view=rio) to see how a 60 metre change can alter the result.

## One mall, two answers

[![Watch the 44-second companion film](docs/brazil.jpg)](https://boulea7.github.io/one-way-feast/?view=brazil)

In São José do Rio Preto, adding one KFC takes the KFC tour 161.68 km out of its way. The combined tour already stops at a McDonald’s in the same mall. The same KFC adds just 8.62 metres. These are increases in spherical distance with the original stops in order. Walking distances inside the mall are unknown.

Jump from the [film](https://boulea7.github.io/one-way-feast/?view=brazil) to the stop at 0:11 and 0:18 to compare the two routes. At 0:38 [try the coordinate experiment](https://boulea7.github.io/one-way-feast/?view=rio). The [4K film](https://github.com/Boulea7/one-way-feast/releases/download/v1.1.0/one-way-feast-brazil-4k.mp4) includes both subtitle tracks, synthetic Mandarin narration and an alternate music and effects mix. The [Blender kit](https://github.com/Boulea7/one-way-feast/releases/download/v1.1.0/feast-brazil.zip) includes five scenes, a [bilingual edit](studio/riovse/) and the audio stems. [Offline atlas with both films](https://github.com/Boulea7/one-way-feast/releases/download/v1.1.0/feast-offline.zip).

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
