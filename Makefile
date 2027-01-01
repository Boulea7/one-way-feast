PYTHON ?= python3
OUT ?= .local/deliverables
ART ?= $(HOME)/.cache/one-way-feast/art
export OPENBLAS_NUM_THREADS = 1
export OMP_NUM_THREADS = 1
export VECLIB_MAXIMUM_THREADS = 1

.PHONY: verify test check records reviewed rebuild-data trips web web-check preview pack
verify:
	$(PYTHON) tools/verify.py
	$(PYTHON) tools/audit.py --savings

test:
	$(PYTHON) -m pytest -q tests sources/fsq/test_names.py sources/regional/test_directory.py
	$(PYTHON) solver/path/test_path.py
	$(PYTHON) solver/path/test_patch.py
	$(PYTHON) solver/bound/test_bound.py
	$(PYTHON) solver/switch/test_switches.py
	$(PYTHON) solver/switch/switches.py | diff -u solver/switch/result.json -
	$(PYTHON) solver/switch/supports.py --check
	$(PYTHON) solver/insert/test_plan.py
	$(PYTHON) tools/update_routes.py
	$(PYTHON) tools/detours.py
	$(PYTHON) tools/iguatemi.py
	$(PYTHON) sources/jp/audit.py
	$(PYTHON) sources/br/audit.py
	$(PYTHON) sources/brand/benchmark.py
	$(PYTHON) sources/locators/kfc/check.py
	$(PYTHON) sources/locators/mcd/verify.py
	$(PYTHON) sources/regional/blindspots.py | diff -u sources/regional/blindspots.csv -
	$(PYTHON) tools/journey.py

records:
	$(PYTHON) -m pytest -q solver/iceland sources/field/amazon sources/field/remote
	$(PYTHON) solver/iceland/roads.py
	$(PYTHON) solver/iceland/independent.py
	$(PYTHON) sources/conflicts/world/check.py
	$(PYTHON) sources/conflicts/china/check.py
	$(PYTHON) solver/path/test_relay.py
	$(PYTHON) solver/path/test_portfolio.py
	$(PYTHON) solver/path/test_transfer.py
	$(PYTHON) solver/bound/test_regions.py
	$(PYTHON) solver/bound/test_local.py
	$(PYTHON) solver/bound/test_expanded.py
	$(PYTHON) -m solver.insert.test_scaled
	$(PYTHON) sources/academic/audit.py --candidates
	$(PYTHON) sources/regional/dti.py
	@for f in cnroad india vietnam colombia field/ae field/andes field/chinak field/chinam field/levant field/southasia field/amazon field/remote; do \
		echo "sources/$$f"; $(PYTHON) sources/$$f/audit.py || exit 1; done
	$(PYTHON) sources/districts/verify.py
	$(PYTHON) sources/cnmalls/audit.py
	$(PYTHON) sources/questions/check.py
	$(PYTHON) tools/record_points.py
	$(PYTHON) tools/editions.py
	$(PYTHON) -m solver.insert.records_insert --verify data/records/fixed-order.json --compare | diff -u data/records/comparison.json -
	$(PYTHON) solver/path/audit_relay.py --extra data/updates/extra.csv --seed-folder data/updates --folder data/records/control
	$(PYTHON) solver/path/audit_relay.py --extra data/updates/extra.csv --extra data/records/extra.csv --seed-folder data/updates --folder data/records

reviewed:
	@for f in cnextra cnrail eurasia harbour highway hkcoords hkmcd indiak jpfood krfood pkextra second trfood wdbrand westafrica; do \
		echo "sources/field/$$f"; $(PYTHON) sources/field/$$f/audit.py || exit 1; done
	$(PYTHON) sources/field/eurasia/check_legacy.py
	$(PYTHON) sources/field/krfood/check_matches.py
	$(PYTHON) sources/field/trfood/check_previous.py
	$(PYTHON) tools/revised_points.py --check
	$(PYTHON) tools/revised_summary.py
	$(PYTHON) solver/revised_path/run.py --changes data/revised --output data/revised --verify | diff -u data/revised/audit.jsonl -
	$(PYTHON) -m pytest -q solver/revised_path solver/refine_path solver/revised_dual
	$(PYTHON) solver/refine_bound/test_refine.py
	$(PYTHON) solver/refine_bound/refine.py --changes data/revised --routes data/revised --verify data/revised/bounds | diff -u data/revised/bounds.json -

FIELD_BATCHES = corners locator26 japan counter shopfront tianning coffee host shanghai shvenues centres models binjiang coast cross direct italia mexico_id near planet sites szm address andes assignment atp bank blank border brazil china co duplicates east extra first gallery_k gallery_m global id identity india kcn locator mexico mu mw north osm pairs ph recheck satara shakes small stores uk us venues west yellow zhuhai

.PHONY: fieldcheck field-areas field-export
fieldcheck:
	@for f in $(FIELD_BATCHES); do \
		echo "sources/field/dec_$$f"; $(PYTHON) sources/field/dec_$$f/audit.py || exit 1; done
	$(PYTHON) sources/field/dec_stores/map/island.py
	$(PYTHON) sources/field/dec_recheck/map/atlas.py
	$(PYTHON) sources/field/dec_mexico/map/atlas.py
	$(PYTHON) sources/field/dec_mexico/map/coast.py
	$(PYTHON) tools/field_sources.py
	$(PYTHON) sources/cn/lookup.py
	$(PYTHON) -m pytest -q solver/followup
	$(PYTHON) solver/followup/run.py --changes data/fieldcheck --output data/fieldcheck --verify
	$(PYTHON) tools/fieldcheck.py --check
	$(PYTHON) solver/followup/island.py
	$(PYTHON) sources/brand/quarter/compare.py
	$(PYTHON) sources/brand/quarter/compare.py --edition fieldcheck
	$(PYTHON) sources/regional/citations.py
	$(PYTHON) sources/field/dec_labels/audit.py
	$(PYTHON) sources/field/dec_cnbox/audit.py
	$(PYTHON) sources/field/dec_cnbox/audit.py --stops data/fieldcheck/stops.csv
	$(PYTHON) sources/field/dec_cq/audit.py
	$(PYTHON) sources/field/dec_leads/audit.py
	$(PYTHON) sources/field/dec_linping/audit.py
	$(PYTHON) sources/field/dec_india_followup/audit.py

# Optional. The city boundary check needs the pinned Overture Parquet cache.
FIELD_AREAS_CACHE ?= $(HOME)/.cache/one-way-feast/qa/proof16/city
field-areas:
	$(PYTHON) sources/field/dec_city/audit.py --cache "$(FIELD_AREAS_CACHE)" --fetch
	$(PYTHON) sources/field/dec_city/audit.py --cache "$(FIELD_AREAS_CACHE)" --stops data/fieldcheck/stops.csv
	$(PYTHON) sources/field/dec_labels/areas.py --cache "$(FIELD_AREAS_CACHE)"
	$(PYTHON) sources/field/dec_blank/audit.py --boundaries "$(FIELD_AREAS_CACHE)"
	$(PYTHON) sources/field/dec_shakes/audit.py --boundaries "$(FIELD_AREAS_CACHE)"
	$(PYTHON) sources/field/dec_venues/audit.py --boundaries "$(FIELD_AREAS_CACHE)"
	$(PYTHON) sources/field/dec_recheck/audit.py --boundaries "$(FIELD_AREAS_CACHE)"
	$(PYTHON) sources/field/dec_gallery_m/audit.py --boundaries "$(FIELD_AREAS_CACHE)"
	$(PYTHON) sources/field/dec_zhuhai/audit.py --boundaries "$(FIELD_AREAS_CACHE)"
	@for f in binjiang cross sites szm host shvenues; do \
		$(PYTHON) sources/field/dec_$$f/audit.py --boundaries "$(FIELD_AREAS_CACHE)" || exit 1; done
	FEAST_DIRECTORY_ALL=1 node --test web/tests/directory-gap.test.mjs

field-export:
	$(PYTHON) tools/package_fieldcheck.py --output "$(OUT)"
	$(PYTHON) tools/package_fieldcheck.py --output "$(OUT)" --check

check: verify test web-check records reviewed fieldcheck

rebuild-data:
	$(PYTHON) tools/resolve.py --output .local/replay
	@for f in stores.csv lineage.csv.gz markets.csv review.csv.gz selection.json unlocated.csv; do \
		cmp data/$$f .local/replay/$$f || exit 1; done

trips:
	$(PYTHON) tools/export_trips.py --output "$(OUT)" --revised
	$(PYTHON) tools/check_trips.py --output "$(OUT)" --revised

web:
	$(PYTHON) tools/package_web.py
	cd web && npm run build

web-check:
	cd web && npm run check && npm test

preview:
	$(PYTHON) web/preview.py

pack: trips
	$(PYTHON) tools/package_release.py --art "$(ART)" --output "$(OUT)"
