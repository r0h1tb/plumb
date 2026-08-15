# Plumb — development tasks.
#
# `make check` is the one that matters: it runs exactly what CI runs.

.DEFAULT_GOAL := help
PY ?= $(shell [ -x .venv/bin/python ] && echo .venv/bin/python || echo python3)
# Absolute path to the same interpreter, for the one target that has to `cd`.
# Asking Python for sys.executable is the only form that works for both a
# relative venv path and a bare `python3` resolved from PATH — `abspath` on the
# latter yields $(CURDIR)/python3, which does not exist.
PY_ABS := $(shell "$(PY)" -c 'import sys; print(sys.executable)' 2>/dev/null || echo "$(PY)")

.PHONY: help
help: ## Show this help
	@grep -hE '^[a-z-]+:.*?## ' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

.PHONY: setup
setup: ## Create .venv and install with dev extras
	python3 -m venv .venv
	.venv/bin/pip install --upgrade pip
	.venv/bin/pip install -e ".[dev]"
	@echo "Done. Optional: .venv/bin/pre-commit install"

.PHONY: check
check: lint types test build ## Everything CI runs

.PHONY: lint
lint: ## ruff check + format --check
	$(PY) -m ruff check src tests
	$(PY) -m ruff format --check src tests

.PHONY: types
types: ## Strict type check (package, then the hook tree separately)
	$(PY) -m mypy
	@# Hooks are not importable as plumb.assets.hooks.*, so they are checked from
	@# inside their own directory — the same way they resolve imports at runtime.
	@# Quoted throughout: a checkout path containing spaces is not exotic.
	cd src/plumb/assets/hooks && MYPYPATH=. "$(PY_ABS)" -m mypy . \
		--ignore-missing-imports --explicit-package-bases --namespace-packages

.PHONY: fmt
fmt: ## Fix what can be fixed automatically
	$(PY) -m ruff check --fix src tests
	$(PY) -m ruff format src tests

.PHONY: test
test: ## Run the test suite
	$(PY) -m pytest tests/ -q

.PHONY: cov
cov: ## Tests with a coverage report
	$(PY) -m pytest tests/ --cov=plumb --cov-report=term-missing --cov-report=html
	@echo "HTML report: htmlcov/index.html"

.PHONY: build
build: ## Compile and lint every skill
	$(PY) -m plumb.cli build

.PHONY: dist
dist: clean ## Build wheel and sdist, then verify no bytecode shipped
	$(PY) -m build
	@$(PY) -c "import glob, zipfile, sys; \
n = zipfile.ZipFile(glob.glob('dist/*.whl')[0]).namelist(); \
bad = [x for x in n if '.pyc' in x or '__pycache__' in x]; \
sys.exit('FAIL: bytecode in wheel: %s' % bad) if bad else print('wheel clean:', len(n), 'entries')"

.PHONY: roundtrip
roundtrip: ## Prove install/uninstall leaves a config dir intact (same check as CI)
	@tmp=$$(mktemp -d); \
	printf '{"model":"opus","permissions":{"defaultMode":"acceptEdits"}}\n' > $$tmp/settings.json; \
	printf '# My notes\n\nkeep me\n' > $$tmp/CLAUDE.md; \
	cp $$tmp/settings.json $$tmp/.settings.before; \
	cp $$tmp/CLAUDE.md $$tmp/.memory.before; \
	$(PY) -m plumb.cli install   --config-dir $$tmp >/dev/null; \
	$(PY) -m plumb.cli install   --config-dir $$tmp >/dev/null; \
	$(PY) -m plumb.cli uninstall --config-dir $$tmp >/dev/null; \
	diff -u $$tmp/.memory.before $$tmp/CLAUDE.md || { echo "FAIL: CLAUDE.md changed"; exit 1; }; \
	$(PY) -c "import json,sys; \
b=json.load(open('$$tmp/.settings.before')); a=json.load(open('$$tmp/settings.json')); \
sys.exit('FAIL: settings.json changed\n  before: %s\n  after:  %s' % (b, a)) if b != a else None; \
sys.exit('FAIL: settings.json key order changed') if list(b) != list(a) else None" || exit 1; \
	[ ! -d $$tmp/plumb ] || { echo "FAIL: residue left in $$tmp/plumb"; exit 1; }; \
	[ ! -f $$tmp/.plumb-manifest.json ] || { echo "FAIL: manifest left behind"; exit 1; }; \
	echo "round trip clean — CLAUDE.md byte-identical, settings.json values preserved"; \
	rm -rf $$tmp

.PHONY: install
install: ## Install into your real Claude config dir
	$(PY) -m plumb.cli install

.PHONY: dry-run
dry-run: ## Show what install would change, write nothing
	$(PY) -m plumb.cli install --dry-run

.PHONY: uninstall
uninstall: ## Remove Plumb from your Claude config dir
	$(PY) -m plumb.cli uninstall

.PHONY: clean
clean: ## Remove build artefacts and caches
	rm -rf dist build htmlcov .coverage .pytest_cache .ruff_cache
	rm -rf src/*.egg-info
	find . -path ./.venv -prune -o -name __pycache__ -type d -print0 | xargs -0 rm -rf
