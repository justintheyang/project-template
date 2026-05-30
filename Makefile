# Override REMOTE to specify what to pull when running `make sync-down REMOTE=<path>`.
# Default pulls the example study's fits/ — adjust to your study slug.
REMOTE ?= sherlock:~/projects/project_template/studies/_example_study/fits/
LOCAL  ?= studies/_example_study/fits/

.PHONY: help setup setup-python setup-r doctor book dashboards interactive sync-up sync-down render clean test

help:
	@echo "Setup (run on a fresh clone):"
	@echo "  make setup                         - one-shot bootstrap: python (uv) + R (renv)"
	@echo "  make setup-python                  - python env only (uv sync + editable install)"
	@echo "  make setup-r                       - R env only (renv::restore)"
	@echo "  make doctor                        - report which tools are installed + missing"
	@echo ""
	@echo "Day-to-day:"
	@echo "  make book                          - quarto preview the analyses/ book (auto-reloading)"
	@echo "  make dashboards                    - launch local dashboards (NOT configured by default)"
	@echo "  make interactive                   - dashboards + book preview in one command"
	@echo "  make sync-up                       - rsync project to Sherlock"
	@echo "  make sync-down REMOTE=... LOCAL=.. - rsync results from Sherlock (defaults shown below)"
	@echo "                                       REMOTE=$(REMOTE)"
	@echo "                                       LOCAL=$(LOCAL)"
	@echo "  make render                        - quarto render the book to _book/"
	@echo "  make test                          - run pytest"
	@echo "  make clean                         - remove caches and build outputs"

# --- Setup -----------------------------------------------------------------

setup: setup-python setup-r
	@echo ""
	@echo "✓ Setup complete. Verify with: make test"

setup-python:
	@command -v uv >/dev/null || { \
	  echo "✗ uv not found. Install: curl -LsSf https://astral.sh/uv/install.sh | sh"; exit 1; \
	}
	uv sync --extra dev
	uv pip install -e .

setup-r:
	@command -v Rscript >/dev/null || { \
	  echo "⚠ R not installed locally — skipping R setup. Install R, then \`make setup-r\`."; \
	  exit 0; \
	}
	@# Bootstrap renv (writes .Rprofile + renv/activate.R), then either restore from a
	@# committed renv.lock or install the starter set + snapshot. Edit the c(...) list
	@# below as your project's R deps evolve.
	Rscript -e 'if (!"renv" %in% rownames(installed.packages())) install.packages("renv", repos = "https://cloud.r-project.org"); renv::activate(); if (file.exists("renv.lock")) { renv::restore(prompt = FALSE) } else { renv::install(c("tidyverse", "brms", "here", "RcppTOML", "arrow")); renv::snapshot(prompt = FALSE) }'

doctor:
	@printf "%-12s " "uv:";       command -v uv       >/dev/null && uv --version       || echo "✗ missing"
	@printf "%-12s " "python:";   command -v python3  >/dev/null && python3 --version  || echo "✗ missing"
	@printf "%-12s " "R:";        command -v R        >/dev/null && R --version | head -1 || echo "✗ missing (optional if you're not running analyses)"
	@printf "%-12s " "Rscript:";  command -v Rscript  >/dev/null && Rscript --version 2>&1 | head -1 || echo "✗ missing"
	@printf "%-12s " "quarto:";   command -v quarto   >/dev/null && quarto --version   || echo "✗ missing (needed for \`make book\` / \`make render\`)"
	@printf "%-12s " "snakemake:";command -v snakemake >/dev/null && snakemake --version || echo "✗ missing (\`uv tool install snakemake --with snakemake-executor-plugin-slurm\`)"
	@printf "%-12s " "make:";     command -v make     >/dev/null && make --version | head -1 || echo "✗ missing"

# --- Day-to-day ------------------------------------------------------------

book:
	cd analyses && uv run quarto preview --port 4444 --no-browser

# No-op by default. To add a dashboard, define a target above (e.g., one per
# study) that launches it in the background, and depend `dashboards` on it.
# Example for a Streamlit app:
#
#   _example_study_dashboard:
#   	uv run streamlit run analyses/_example_study/dashboard.py --server.port=8501 &
#
#   dashboards: _example_study_dashboard
dashboards:
	@:

interactive: dashboards
	@$(MAKE) book

render:
	cd analyses && uv run quarto render

sync-up:
	uv run python -m lib.cluster sync_up

sync-down:
	uv run python -m lib.cluster sync_down $(REMOTE) $(LOCAL)

test:
	uv run pytest

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name .ipynb_checkpoints -exec rm -rf {} +
	find . -type d -name .pytest_cache -exec rm -rf {} +
	rm -rf analyses/_book analyses/_freeze
