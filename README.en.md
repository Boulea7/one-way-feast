# One Way Feast

[简体中文](README.md)

[![Watch Postmarked Moon, a three-minute journey through the reviewed register](docs/moon-en.jpg)](https://boulea7.github.io/one-way-feast/?view=moon&lang=en)

**[Watch with English captions](https://boulea7.github.io/one-way-feast/?view=moon&lang=en)** · [Explore the globe](https://boulea7.github.io/one-way-feast/) · [4K dual-audio master](https://github.com/Boulea7/one-way-feast/releases/download/v1.5.0/one-way-feast-moon-4k.mp4) · [Blender studio kit](https://github.com/Boulea7/one-way-feast/releases/download/v1.5.0/feast-moon.zip) · [All thirteen films](https://boulea7.github.io/one-way-feast/?view=watch) · [Offline atlas and films](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.2/feast-offline.zip) · [All releases](https://github.com/Boulea7/one-way-feast/releases)

[Map data © OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [Sources and data licences](NOTICE.txt)

**Can one traveler visit every McDonald’s or KFC in a single journey without turning back?** A continuous drive is impossible for all three versions of the question. Hawaiʻi has no road connection to the continental United States. Even within Canada, three separate road branches would each need an endpoint if the traveler could never reuse a physical road segment. One open path only has two. [Road evidence](report/roads.md)

We also solved a geometric version. Each stop ID must occur exactly once. A leg is the shorter great-circle arc on a sphere of radius 6,371.0088 km. Both endpoints are free. The routes do not return to their starting points. They are research visualizations, unsuitable for navigation.

## Choose a journey

Each leg takes the destination's symbol. McDonald’s gets gold lines and circles, KFC red dashes and squares. The [v1.9.2 register](data/fieldcheck/) has **67,666 stop IDs at 67,594 distinct coordinates**. All three presets are within 1% of their respective shortest possible lengths for those coordinates.

| Route | Stops | Distance | Maximum gap to optimum | Save |
|---|---:|---:|---:|---|
| [KFC](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=kfc) | 25,185 | 495,840.70 km | 0.46% | [Ticket](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=kfc&view=postcard) |
| [McDonald’s](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=mcd) | 42,481 | 555,406.07 km | 0.96% | [Ticket](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=mcd&view=postcard) |
| [Both](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=both) | 67,666 | 670,487.86 km | 0.70% | [Ticket](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=both&view=postcard) |

The combined route saves **380,758.91 km** (36.22%) compared with the two separate presets. It switches brands 30,802 times. The [longest leg](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=leg) runs 4,160 km from Pāhoa, Hawaiʻi to Arue, Tahiti. At three stops a day, that’s 61.6 years without travel time.

<p>
  <a href="https://boulea7.github.io/one-way-feast/?edition=fieldcheck&amp;route=both&amp;view=postcard"><img src="report/cards/both.png" width="32%" alt="Both"></a>
  <a href="https://boulea7.github.io/one-way-feast/?edition=fieldcheck&amp;route=mcd&amp;view=postcard"><img src="report/cards/mcd.png" width="32%" alt="McDonald’s"></a>
  <a href="https://boulea7.github.io/one-way-feast/?edition=fieldcheck&amp;route=kfc&amp;view=postcard"><img src="report/cards/kfc.png" width="32%" alt="KFC"></a>
</p>

[Print all three tickets on one A4 sheet](https://boulea7.github.io/one-way-feast/one-way-feast-tickets.pdf) in landscape at actual size. Flip on the short edge. Scan the front to open the route, or tap the map on the reverse for the longest leg. [Map sources and checks](studio/tickets/)

[All routes in CSV, KML and GPX](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.2/feast-routes.zip) · [Database and certificates](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.2/feast-data.zip) · [Compare six editions](https://boulea7.github.io/one-way-feast/?view=editions) · [Export guide](report/exports.md)

### How far is zero metres?

[![A burger and a bucket of chicken share a map pin. Play the 32-second film.](report/zero.jpg)](https://boulea7.github.io/one-way-feast/?view=zero&lang=en)

At [Wanda Plaza in Qinhuangdao](https://boulea7.github.io/one-way-feast/?view=zero&t=4&lang=en), one McDonald’s occupies units 1025 and 1026. KFC is in unit 1033. Three unit numbers, two restaurants, one point on the map. At [Siam Paragon in Bangkok](https://boulea7.github.io/one-way-feast/?view=zero&pair=TH261&t=12&lang=en), McDonald’s TH231 and TH261 are on different floors. The route records **0 m** between them. We have no measured indoor walking distance.

[Watch with English captions and explore 69 pairs](https://boulea7.github.io/one-way-feast/?view=zero&lang=en) · [คำบรรยายภาษาไทย](https://boulea7.github.io/one-way-feast/?view=zero&lang=th) · [4K with three subtitle tracks](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.0/one-way-feast-zero-4k.mp4) · [Blender scene and score](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.0/one-way-feast-zero-studio.zip) · [Rebuild all ten shots](studio/zero/)

The film keeps its original 49 pairs. The gallery adds 20 more and shows [site outlines](sources/field/dec_models/) for all 69. At [Siam Paragon](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=stop&stop=add-711076f5dd1f0), the brand's pin falls about **4.7 m** outside the mapped building. We kept the discrepancy visible.

### Two KFC stores, both in unit 101

In [Guangzhou](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=directory&case=GZ3159), the store cited as GZ3159 and the nearest stop to its directory grid point are **340 m** apart. Each has unit number 101, on different streets. Looking up the code and choosing the nearest stop lead to different restaurants in **55 of 600** [comparisons](sources/regional/citations.md). Open either stop to check the address.

The [v1.9.2 survey](data/fieldcheck/) adds **262** stops, including 241 in mainland China and 21 across Vietnam, India and the UAE. We set aside one unresolved record. Compared with [v1.9.0](https://github.com/Boulea7/one-way-feast/tree/v1.9.0/data/fieldcheck), the new journeys are **1,047.79 km** longer for KFC, **15.21 km** longer for McDonald’s and **705.53 km** longer for both. These differences include changes in visit order.

### Three McDonald’s markers under one roof

[Explore Guangzhou South](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=stop&stop=m-9cb00632c895a). Three McDonald’s markers and three KFC markers fall inside the station outline. The two same-name McDonald’s points sit 221 m apart. The one between them may duplicate a shop or identify a delivery site. The brand lists four ticket-gate restaurants and two kiosks. The [six disclosures](sources/field/dec_labels/) stay separate from the pins since there is no reliable one-to-one match.

Search now includes 253 OSM branch names and Chinese or English labels from 2,870 mapped areas. The original station names, cities and coordinates remain in the exports.

### Two outlets 316 m apart. What about two listings 99 m apart?

[![Watch the 24-second Mexico miniature film](report/mx.jpg)](https://boulea7.github.io/one-way-feast/?view=mexico&lang=en)

In [Mérida](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-a2fa8a247793f), the KFCs filmed at stops 61,300 and 61,301 are **316.34 m** apart on the sphere. The new itinerary visits McDonald’s in between. The two legs from stop 62,040 through 62,042 total **653.48 m**. Stores 1129 and 1397 have distinct locations on Calle 67 and Calle 65. In [Veracruz](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-9a83db287d504), a **99.04 m** dotted line compares two entries in Mexico’s national business directory. Both list the same operator and block. Just one entry identifies units A15 and A16, and we found only one store number, 1439. We count one stop for now.

[Watch in English](https://boulea7.github.io/one-way-feast/?view=mexico&lang=en) · [Ver en español](https://boulea7.github.io/one-way-feast/?view=mexico&lang=es) · [4K with three subtitle tracks](https://github.com/Boulea7/one-way-feast/releases/download/v1.8.1/one-way-feast-mexico-4k.mp4) · [Blender project and original score](https://github.com/Boulea7/one-way-feast/releases/download/v1.8.1/one-way-feast-mexico-studio.zip) · [Rebuild instructions](studio/mx/) · [Evidence](sources/field/dec_mexico/)

For v1.8.1 we cross-checked [Mexico’s May 2026 directory](https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2026/denue/DENUE2026_05.pdf) against brand, mall and delivery listings. We added **16** stops, moved **2**, merged **17** likely duplicates and set aside **2** more. The combined route lost three stops but gained **36.57 km**. The KFC route grew by **2.31 km**. The McDonald’s route became **23.91 km** shorter.

### The next stop is 45 metres away

[![A tape measure spans the two roadside stops in Satara. Play the 20-second film.](report/satara.jpg)](https://boulea7.github.io/one-way-feast/?view=satara&clip=1&lang=en)

The nearest McDonald’s in v1.7.1 was **65.15 km** from the one we added in Satara, India. The KFC next door is **45 m** away. On the combined trip, stop **19,352** is KFC, stop **19,353** is the new McDonald’s, and the next stop is a KFC in Khed Shivapur, 63.52 km away.

The addresses name different villages but share survey number **313/4**. [Check the two points](https://boulea7.github.io/one-way-feast/?view=satara) on the same side of the highway. The tape measures the great-circle distance between map references. The buildings are illustrative and the distance between counters is unknown.

[Film with English captions](https://boulea7.github.io/one-way-feast/?view=satara&clip=1&lang=en) · [4K with selectable subtitles](https://github.com/Boulea7/one-way-feast/releases/download/v1.8.0/one-way-feast-satara-4k.mp4) · [Blender scene and score](https://github.com/Boulea7/one-way-feast/releases/download/v1.8.0/one-way-feast-satara-studio.zip) · [Address evidence](sources/field/dec_satara/) · [Making the film](studio/satara/)

### How far did 81 more stops take us in v1.8.0?

Compared with [v1.7.1](https://github.com/Boulea7/one-way-feast/tree/v1.7.1/data/fieldcheck) we added 13 McDonald’s in [India](sources/field/dec_satara/), 26 KFCs in [Brazil](sources/field/dec_brazil/), and [23 McDonald’s](sources/field/dec_gallery_m/) and [19 KFCs](sources/field/dec_gallery_k/) in mainland China. The KFC itinerary grew by **893.56 km**, McDonald’s by **148.14 km**, and the combined trip by **65.89 km**. These differences include one position correction and changes in visit order.

Two stops share a mall in [Foz do Iguaçu](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-dc7faa8cc4326), just 7.43 m apart on the map. In [Teresina](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-ea4346bb7f30d), the nearest previous KFC point was 329 km away. In [Zhuhai](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=m-3828bbfff262b), matching unit numbers let us move a pin 528 m and keep its original ID. That edition included 81 additions, one move and [two city corrections](sources/field/dec_zhuhai/).

### Three stops on White Beach

[![A miniature of Boracay’s White Beach. Watch the 16-second film](docs/boracay.jpg)](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=boracay&clip=1)

A coarse shoreline put three restaurants in the sea. On the combined trip, stops 3,678–3,680 now link the Main Road McDonald’s to its beachfront neighbor **347 m** away, then to the KFC at the Peninsula Hotel another **100 m** away. These distances follow the shorter arcs between reference points. The model follows mapped roads, buildings and coastline, with illustrative heights.

[Watch the short](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=boracay&clip=1) · [Explore the map](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=boracay) · [Download in 4K](https://github.com/Boulea7/one-way-feast/releases/download/v1.7.0/one-way-feast-boracay-4k.mp4) · [Editable Blender kit](https://github.com/Boulea7/one-way-feast/releases/download/v1.7.0/feast-boracay.zip) · [Making of and credits](studio/boracay/)

**[How far out of the way is one more McDonald’s?](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=coverage&topic=sources)** We tried 109,777 insertion positions across two routes for a pending site in Linping. Between two KFC stops it adds **36.745 m** to the combined route. The best insertion on the McDonald’s route adds **221.80 m**. Both simulations preserve the existing order. The published routes stay unchanged. [Chongqing permits](sources/field/dec_cq/) · [Chinese mall locations](sources/field/dec_leads/) · [Indian state pages](sources/field/dec_india_followup/) · [Reproduce the experiment](sources/field/dec_linping/)

The [three-minute film](https://boulea7.github.io/one-way-feast/?view=moon&lang=en) uses the 66,415-stop [reviewed register](data/revised/). The [84-second original](https://boulea7.github.io/one-way-feast/?view=film), three tracking shots and [print atlas](https://boulea7.github.io/one-way-feast/?view=plates) retain the 65,843-stop December 19 snapshot.

The [optimizer](solver/refine_path/) supplies feasible paths. [Independently verified lower bounds](solver/followup/) cover the complete graph. We round `route length upper bound / lower bound − 1` upward to 0.01 percentage points. If all three paths were optimized exactly, the combined trip would save between 35.81% and 36.62% relative to the two optimal single-brand trips.

The [audit](data/fieldcheck/audit.jsonl) found no skipped or repeated IDs, repeated undirected edges, interior crossings or positive-length overlaps. At an angular tolerance of 2 × 10⁻¹⁰ radians, no leg passed through a third site. No single contiguous reversal improves any of the three trips. Of the 69 zero-length legs, 68 switch brands. Mainland China accounts for 67 of those and Poland for one. The remaining leg connects two McDonald’s counters on different floors at [Siam Paragon in Bangkok](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=stop&stop=add-711076f5dd1f0). Go to [stop 31,556](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=stop&stop=k-cbf7063415c64) in a Polish mall and advance once. The brand changes while the odometer stands still. These checks apply to the three published paths. Custom starts are estimates. In [Iceland](https://boulea7.github.io/one-way-feast/?view=game), eight KFC stops are small enough to [try all 40,320 orders](report/iceland.md).

## Coverage matters

We combined 265,246 geolocated candidate records from Overture, Foursquare, All The Places and OpenStreetMap. The original December 19 film snapshot contains 65,843 stop IDs across 164 countries and territories. At 30 September 2026 [McDonald’s reported 46,554 restaurants](https://www.sec.gov/Archives/edgar/data/63908/000006390826000083/mcd-20260930.htm) and [Yum! reported 35,421 KFC units](https://www.sec.gov/Archives/edgar/data/1041061/000104106126000210/yum-20260930.htm). The sources have different dates and definitions. The ratio of those totals cannot establish store-level coverage. Closures, duplicate records and missing locations remain possible. Mainland China has the largest visible shortfall. The [official city notice index](https://boulea7.github.io/one-way-feast/?view=notices) was checked separately.

The [26 December supplement](data/updates/) adds 35 independently reviewed points from Brazil, South Korea, the UK and Japan. The [joint update](https://boulea7.github.io/one-way-feast/?edition=plus) has 65,878 stops and covers 665,857.85 km. We certify the unique shortest insertions under the condition that all original stops keep their relative order. [Move a point in a Brazilian mall](https://boulea7.github.io/one-way-feast/?view=rio) to see how a 60 metre change can alter the result.


The [expanded dataset](data/records/) adds 325 more points. The six editions can be [compared directly](https://boulea7.github.io/one-way-feast/?view=editions). In that edition mainland China has 6,189 reference points against a quarterly total of 22,702 units. Compare those points with the [separate coarse directory](https://boulea7.github.io/one-way-feast/?view=directory). Try [skipping four disputed locations](https://boulea7.github.io/one-way-feast/?view=questions), where a mislabeled restaurant or a distant coordinate can change the result.

Compared with v1.6.1, v1.7.0 adds 205 stop IDs, corrects eight positions and sets aside 85 IDs, for a net gain of 120. See the [26 brand directories](sources/field/dec_stores/), [mainland venue checks](sources/field/dec_venues/), [Philippine KFC comparison](sources/field/dec_ph/) and [one-to-one matching experiment](sources/field/dec_assignment/).

[The address review](sources/field/dec_recheck/) added seven KFC and ten McDonald’s stops in v1.7.1. Compared with v1.7.0, the reoptimised journeys grew by 6.19 km for KFC, 9.40 km for McDonald’s and 8.20 km for both. These differences compare feasible itineraries. The added sites resolve to eight buildings and nine parcels. Compare [opposite street numbers in Nanning](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-f6d6eaed83ce9) and [two old pins for one store in Shijiazhuang](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-04f96e4ae10a8).

Relative to the three-minute film, the [field checks](data/fieldcheck/) add 1,335 IDs, update 38 descriptions, move 33 points and remove 292 IDs, including 176 probable duplicates. [Explore all 1,698 changes](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes) or [compare the original 134 groups sharing a street address](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=coverage&topic=addresses). KFC’s terms and the mall directory list one outlet in Milan, though its locator shows two records. In Buenos Aires, the Abasto directory lists three McDonald’s units. One is just 52.5 m from a previous stop. [Test what a 500 m automatic merge would miss](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=coverage&topic=radius&metres=500).

[Two restaurants 232 m apart](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-6832341395909) illustrate the risk of merging by distance. The Tribeca drive-through and food court occupy separate buildings. The [Mauritius comparison](sources/field/dec_mu/) matched 35 of 49 brand markers to earlier records and added 13 stops. One KFC marker in Goodlands could refer to either of two existing points. Both are flagged for review.

The new total is 14,517 below the brands’ reported 81,975. [Mainland China](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=coverage&scope=mainland) accounts for a larger shortfall of 15,567. We found 7,135 IDs locally against [8,395 McDonald’s restaurants](https://www.sec.gov/Archives/edgar/data/63908/000006390826000080/exhibit992-9302026.htm) and [14,307 KFC units](https://www.sec.gov/Archives/edgar/data/1673358/000119312526448295/yumc-20260930.htm). [Other markets](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=coverage&scope=outside_mainland) collectively exceed their reported count by 1,050. Neither difference measures exact coverage. The [mainland source table](sources/brand/mainland.csv) also links to Yum China's quarterly release.

**Can a visitor get in?** The [first entry on page 49 of McDonald’s Beijing notices](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E5%8C%97%E4%BA%AC%E5%B8%82&page=49) says the JD Campus 1 restaurant is for employees only. It has no linked stop in this edition. A public listing cannot guarantee access.

We checked 8,620 official McDonald’s notice rows across 314 mainland districts. [Search by full Chinese name](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=notices&scope=lookup) to find the source page. We linked 476 rows to 372 new and 104 existing IDs. The number of districts with a notice but no mapped McDonald’s fell from 103 to [52](sources/field/dec_city/), with 117 rows still in those districts.

## Postmarked Moon

What if you walked from KFC to McDonald’s and the odometer stayed at zero? Follow the two receipts across a Polish food court. Then jump to [KFC at 0:56](https://boulea7.github.io/one-way-feast/?view=moon&t=56&lang=en), [McDonald’s at 1:10](https://boulea7.github.io/one-way-feast/?view=moon&t=70&lang=en) or [both chains at 1:24](https://boulea7.github.io/one-way-feast/?view=moon&t=84&lang=en). The pin beneath the player opens the stop shown in that frame. Return to resume with the same captions.

In the film’s 66,415-stop edition, combining the trips saves **96.63%** of the [mean Earth–Moon distance](https://science.nasa.gov/moon/facts/). [Watch the ruler stop](https://boulea7.github.io/one-way-feast/?view=moon&t=132&lang=en). The film uses 66,415 reviewed stop IDs and revisits a historical insertion experiment in Brazil. The [production guide](studio/feature/#postmarked-moon) covers the twelve Blender sets, editable timeline, original score and five audio stems.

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

Jump from the [film](https://boulea7.github.io/one-way-feast/?view=brazil) to the stop at 0:11 and 0:18 to compare the two routes. At 0:38 [try the coordinate experiment](https://boulea7.github.io/one-way-feast/?view=rio). The [4K film](https://github.com/Boulea7/one-way-feast/releases/download/v1.1.0/one-way-feast-brazil-4k.mp4) includes both subtitle tracks, synthetic Mandarin narration and an alternate music and effects mix. The [Blender kit](https://github.com/Boulea7/one-way-feast/releases/download/v1.1.0/feast-brazil.zip) includes five scenes, a [bilingual edit](studio/riovse/) and the audio stems. [Offline atlas with all ten films](https://github.com/Boulea7/one-way-feast/releases/download/v1.7.1/feast-offline.zip).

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

The Blender street-study scene, generated score and 8-second review preview are in [studio/feature/corners192](studio/feature/corners192/). The geometry is explanatory and does not measure indoor walking distance or certify an entrance.
