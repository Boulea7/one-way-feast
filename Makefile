PYTHON ?= python3
OUT ?= .local/deliverables
ART ?= $(HOME)/.cache/one-way-feast/art
export OPENBLAS_NUM_THREADS = 1
export OMP_NUM_THREADS = 1
export VECLIB_MAXIMUM_THREADS = 1

.PHONY: verify test check rebuild-data trips web web-check preview pack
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

check: verify test web-check

rebuild-data:
	$(PYTHON) tools/resolve.py --output .local/replay
	@for f in stores.csv lineage.csv.gz markets.csv review.csv.gz selection.json unlocated.csv; do \
		cmp data/$$f .local/replay/$$f || exit 1; done

trips:
	$(PYTHON) tools/export_trips.py --output "$(OUT)"
	$(PYTHON) tools/check_trips.py --output "$(OUT)"

web:
	$(PYTHON) tools/package_web.py
	cd web && npm run build

web-check:
	cd web && npm run check && npm test

preview:
	$(PYTHON) web/preview.py

pack: trips
	$(PYTHON) tools/package_release.py --art "$(ART)" --output "$(OUT)"
