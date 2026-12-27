# One Way Feast

[简体中文](README.md)

[![Watch Postmarked Moon, a three-minute journey through the reviewed register](docs/moon-en.jpg)](https://boulea7.github.io/one-way-feast/?view=moon&lang=en)

**[Watch with English captions](https://boulea7.github.io/one-way-feast/?view=moon&lang=en)** · [Explore the globe](https://boulea7.github.io/one-way-feast/) · [4K dual-audio master](https://github.com/Boulea7/one-way-feast/releases/download/v1.5.0/one-way-feast-moon-4k.mp4) · [Blender studio kit](https://github.com/Boulea7/one-way-feast/releases/download/v1.5.0/feast-moon.zip) · [All nine films](https://boulea7.github.io/one-way-feast/?view=watch) · [Offline atlas and films](https://github.com/Boulea7/one-way-feast/releases/download/v1.5.0/feast-offline.zip) · [All releases](https://github.com/Boulea7/one-way-feast/releases)

[Map data © OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [Sources and data licences](NOTICE.txt)

**Can one traveler visit every McDonald’s or KFC in a single journey without turning back?** A continuous drive is impossible for all three versions of the question. Hawaiʻi has no road connection to the continental United States. Even within Canada, three separate road branches would each need an endpoint if the traveler could never reuse a physical road segment. One open path only has two. [Road evidence](report/roads.md)

We also solved a geometric version. Each stop ID must occur exactly once. A leg is the shorter great-circle arc on a sphere of radius 6,371.0088 km. Both endpoints are free. The routes do not return to their starting points. They are research visualizations, unsuitable for navigation.

## Choose a journey

Click a title to explore the updated globe. Each leg uses the destination's symbol. McDonald's gets a solid gold line and circles, KFC a dashed red line and squares. Use the `revised/` folder in each download for the reviewed routes. The [84-second original](https://boulea7.github.io/one-way-feast/?view=film), the three tracking shots and the PDF retain the original December 19 snapshot. The map packages contain the ordered stops, coordinates, cumulative distances, source information, an overview and chapters of up to 500 stops each.

| Reviewed routes | Stops | Distance | At most this far above the optimum | CSV + KMZ |
|---|---:|---:|---:|---|
| [KFC](https://boulea7.github.io/one-way-feast/?edition=revised&route=kfc) | 24,548 | 490,082.51 km | 0.87% | [Download](https://github.com/Boulea7/one-way-feast/releases/download/v1.4.0/feast-kfc.zip) |
| [McDonald’s](https://boulea7.github.io/one-way-feast/?edition=revised&route=mcd) | 41,867 | 545,771.68 km | 0.96% | [Download](https://github.com/Boulea7/one-way-feast/releases/download/v1.4.0/feast-mcd.zip) |
| [Both](https://boulea7.github.io/one-way-feast/?edition=revised&route=both) | 66,415 | 664,393.39 km | 0.92% | [Download](https://github.com/Boulea7/one-way-feast/releases/download/v1.4.0/feast-both.zip) |

The combined route saves **371,461 km** (35.86%) and switches chains 29,975 times. Its [longest leg](https://boulea7.github.io/one-way-feast/?edition=revised&view=leg) connects Hawaiʻi to Tahiti, about 4,160 km. Three stops a day would take 60.6 years with no travel time. If all three journeys were optimized exactly, combining them would save [35.27% to 36.45%](data/revised/bounds.json).

The [optimizer](solver/refine_path/) supplies feasible routes. [Separate lower bounds](solver/refine_bound/) cover all pairs of stops, so the worst-case excess is bounded by `route length / lower bound − 1`. We round this percentage up. Global optimality remains open. Our geometric checks found no repeated IDs or undirected edges, no interior crossings and no positive-length overlaps. [Two counters](https://boulea7.github.io/one-way-feast/?edition=revised&view=stop&stop=k-cbf7063415c64) in the same Polish mall share a coordinate. Click the stop number above the timeline on the combined route, enter `30477`, and advance once. The brand changes while the odometer stays still. These checks apply to the three presets. The map can also estimate a route from a custom start. In [Iceland](https://boulea7.github.io/one-way-feast/?view=game), eight KFC stops are small enough to [enumerate all 40,320 orders](report/iceland.md).

## Coverage matters

We combined 265,246 geolocated candidate records from Overture, Foursquare, All The Places and OpenStreetMap. The original December 19 film snapshot contains 65,843 stop IDs across 164 countries and territories. At 30 September 2026 [McDonald’s reported 46,554 restaurants](https://www.sec.gov/Archives/edgar/data/63908/000006390826000083/mcd-20260930.htm) and [Yum! reported 35,421 KFC units](https://www.sec.gov/Archives/edgar/data/1041061/000104106126000210/yum-20260930.htm). The sources have different dates and definitions. The ratio of those totals cannot establish store-level coverage. Closures, duplicate records and missing locations remain possible. Mainland China has the largest visible shortfall. The [official city notice index](https://boulea7.github.io/one-way-feast/?view=notices) was checked separately.

The [26 December supplement](data/updates/) adds 35 independently reviewed points from Brazil, South Korea, the UK and Japan. Each map package contains a complete `supplement/` edition. The [joint update](https://boulea7.github.io/one-way-feast/?edition=plus) has 65,878 stops and covers 665,857.85 km. We certify the unique shortest insertions under the condition that all original stops keep their relative order. [Move a point in a Brazilian mall](https://boulea7.github.io/one-way-feast/?view=rio) to see how a 60 metre change can alter the result.


The [expanded dataset](data/records/) adds 325 more points. The five editions can be [compared directly](https://boulea7.github.io/one-way-feast/?view=editions). In that edition mainland China has 6,189 reference points against a quarterly total of 22,702 units. Compare those points with the [separate coarse directory](https://boulea7.github.io/one-way-feast/?view=directory). Try [skipping four disputed locations](https://boulea7.github.io/one-way-feast/?view=questions), where a mislabeled restaurant or a distant coordinate can change the result.

The [reviewed register](data/revised/) adds 271 IDs, removes 59, moves 80 and edits 11. [Read the 421 notes](https://boulea7.github.io/one-way-feast/?view=review) or [download the database](https://github.com/Boulea7/one-way-feast/releases/download/v1.4.0/feast-data.zip). The register lists 66,415 IDs, including 6,251 in mainland China. This is 15,560 fewer records worldwide than the disclosed restaurant count. A count difference cannot tell us exactly which outlets are missing.

## Postmarked Moon

What if you walked from KFC to McDonald’s and the odometer stayed at zero? Follow the two receipts across a Polish food court. Then jump to [KFC at 0:56](https://boulea7.github.io/one-way-feast/?view=moon&t=56&lang=en), [McDonald’s at 1:10](https://boulea7.github.io/one-way-feast/?view=moon&t=70&lang=en) or [both chains at 1:24](https://boulea7.github.io/one-way-feast/?view=moon&t=84&lang=en). The pin beneath the player opens the stop shown in that frame. Return to resume with the same captions.

Combining the trips saves **96.63%** of the [mean Earth–Moon distance](https://science.nasa.gov/moon/facts/). [Watch the ruler stop](https://boulea7.github.io/one-way-feast/?view=moon&t=132&lang=en). The film uses 66,415 reviewed stop IDs and revisits a historical insertion experiment in Brazil. The [production guide](studio/feature/#postmarked-moon) covers the twelve Blender sets, editable timeline, original score and five audio stems.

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

Jump from the [film](https://boulea7.github.io/one-way-feast/?view=brazil) to the stop at 0:11 and 0:18 to compare the two routes. At 0:38 [try the coordinate experiment](https://boulea7.github.io/one-way-feast/?view=rio). The [4K film](https://github.com/Boulea7/one-way-feast/releases/download/v1.1.0/one-way-feast-brazil-4k.mp4) includes both subtitle tracks, synthetic Mandarin narration and an alternate music and effects mix. The [Blender kit](https://github.com/Boulea7/one-way-feast/releases/download/v1.1.0/feast-brazil.zip) includes five scenes, a [bilingual edit](studio/riovse/) and the audio stems. [Offline atlas with all nine films](https://github.com/Boulea7/one-way-feast/releases/download/v1.5.0/feast-offline.zip).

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

`make check` requires `coord-convert` to check the [academic sample](sources/academic/). The [regional coordinate comparison](sources/regional/) uses it too. [Data and provenance](data/), [film notes](studio/film/), [Blender timeline](studio/timeline/), [three tracking cameras](studio/journeys/), [original music](studio/score/) and [print atlas](studio/book/) are documented in Chinese. The creative workflow uses Blender 5.3, FFmpeg, macOS fonts and Apple Metal. The master has a synthetic Mandarin narrator, a separate music and effects track, and switchable Chinese and English subtitles.

Contains © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). The combined database and derived routes are released under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). See [NOTICE.txt](NOTICE.txt) for attribution and separate source terms. This independent study is unaffiliated with the restaurant brands.
