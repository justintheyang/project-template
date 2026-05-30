# CICL Project Template — Design Spec

**Date:** 2026-05-20
**Status:** Approved design; ready for implementation
**Branch:** `justin`

## Purpose

A scaffold for new behavioral cognitive-science research projects at CICL (and broadly applicable beyond). Replaces the previous `cicl-stanford/project-template` which used a `code/{R,python,bash,experiments}` layout (language-partitioned, single-study assumed) with a structure that matches how the lab actually works: polyglot, multi-study, mixing behavioral experiments with computational modeling, with a Quarto-book-driven analysis report.

The template is more than empty folders. It ships:
- A Python library (`shared/lib/`) with the utilities every project re-implements (path resolution, OSF data pulling, jsPsych parsing, plot theming, cluster helpers, project constants).
- A `shared/models/` package as the home for cognitive-model definitions that can apply to multiple studies.
- Conventions for stimuli, data, preregistration, fits, analyses, writeups, presentations, figures, papers, notes.
- A Quarto book skeleton (`analyses/`) as the canonical container for analyses.
- A `Snakefile` at project root orchestrating the pull → fit → render DAG.
- A Sherlock-aware cluster workflow (uv-based, no conda, ControlMaster + rsync) with a separate `notes/sherlock.md` operational guide.
- A `CLAUDE.md` documenting the conventions so future Claude agents make the right choices.
- An MIT `LICENSE` at the repo root.

## Mental model

Three placement categories, derived from two axes (scope × execution frequency):

| | One-shot / frozen | Iterative |
|---|---|---|
| **Study-bound** | `studies/<slug>/` — the study record | (none; iterative study-bound work lives in `analyses/<slug>/`) |
| **Project-spanning** | `shared/` (library code) | `analyses/` (Quarto book + heavy script sidecars) |

**`studies/<slug>/`** = the baseline. Everything that, once a study has launched, is frozen as the artifact of that study: experiment code, stimuli + generator, the OSF data pull script + tidy CSVs it produces, the preregistration, study-specific config, generative-model outputs (when committed).

**`analyses/<slug>/`** = the iterative interpretation. Quarto chapter for the study + any heavy analysis scripts that sit alongside the chapter and feed into it.

**`shared/`** = cross-study infrastructure. Code, plugins, and style config that any study can use.

Raw data is **never committed** to the repo. Raw lives on OSF; the per-study `pull.py` downloads it into a gitignored `_raw/` cache and produces committed tidy CSVs in `studies/<slug>/data/`.

## Top-level structure

```
{{project_name}}/
├── shared/                              # cross-study infrastructure (polyglot siblings)
│   ├── lib/                             # Python utilities package (importable as `lib`)
│   ├── models/                          # Python cognitive-models package (importable as `models`)
│   ├── plugins/                         # jsPsych plugins (JS, 0+ npm packages)
│   └── style.toml                       # cross-language style config
├── studies/                             # baseline (frozen study artifacts)
│   └── _example_study/
├── analyses/                            # Quarto book + heavy script sidecars
│   ├── _quarto.yml
│   ├── index.qmd
│   └── <study>/
├── writeups/                            # papers/posters, unstructured
├── presentations/                       # slide decks, unstructured
├── figures/                             # polished final figures (Keynote/Illustrator + PDF)
├── papers/                              # incoming reading (PDFs committed) + references.bib
├── notes/                               # informal docs: meeting notes, design decisions
├── Snakefile                            # pull → fit → render orchestration
├── pyproject.toml + uv.lock             # Python (uv-managed)
├── (renv.lock, Project.toml, etc.)      # other languages as needed
├── README.md                            # description + CRediT statement
├── CLAUDE.md                            # agent conventions
├── notes/sherlock.md                          # cluster operational guide (referenced by CLAUDE.md)
├── LICENSE                              # MIT
└── .gitignore
```

## `shared/` — flat siblings, no language hierarchy

The four entries inside `shared/` are *peer siblings*, not a Python module with afterthoughts around it. Each has its own purpose:

```
shared/
├── lib/                          # Python utilities — `from lib import paths`
│   ├── __init__.py
│   ├── paths.py                  # PROJECT_ROOT + canonical paths
│   │                             # (add constants.py here if cross-study constants emerge)
│   ├── theme.py                  # reads ../style.toml, applies to matplotlib
│   ├── osf_data_handler.py       # OSF pull (folder-based, no filename regex)
│   ├── jspsych.py                # raw jsPsych JSON → tidy primitives
│   └── cluster.py                # Sherlock sync/submit (Python API)
├── models/                       # Python cognitive models — `from models import RLAgent`
│   ├── __init__.py
│   └── <model>.py
├── plugins/                      # jsPsych plugins (JS, each its own npm package)
│   └── jspsych-<plugin>/
└── style.toml                    # cross-language style values
```

### Python packaging

`lib` and `models` are two separate installable packages. `pyproject.toml`:
```toml
[project]
name = "{{project_name}}"
version = "0.1.0"
requires-python = ">=3.12"

[tool.hatch.build.targets.wheel]
packages = ["shared/lib", "shared/models"]
```

Bootstrapping a project:
```bash
uv sync                    # creates .venv, installs deps
uv pip install -e .        # registers `lib` and `models` (editable)
```

After this, `from lib import paths` and `from models import RLAgent` work from any notebook, script, or REPL in the project — no `sys.path` tweaks, no `../../` relative imports.

`models` imports from `lib` (one-way arrow). `lib` does not import from `models`.

### `paths.py` — marker-file path resolution

Replaces brittle `Path(__file__).parents[N]` and `"../../"` with marker-file walking:

```python
# shared/lib/paths.py
from pathlib import Path

def _find_root() -> Path:
    p = Path(__file__).resolve()
    while p != p.parent:
        if (p / "pyproject.toml").exists():
            return p
        p = p.parent
    raise RuntimeError("Could not find project root")

PROJECT_ROOT = _find_root()
SHARED       = PROJECT_ROOT / "shared"
STUDIES      = PROJECT_ROOT / "studies"
ANALYSES     = PROJECT_ROOT / "analyses"
WRITEUPS     = PROJECT_ROOT / "writeups"
FIGURES      = PROJECT_ROOT / "figures"
PAPERS       = PROJECT_ROOT / "papers"

def study(slug: str) -> Path:
    return STUDIES / slug

def study_data(slug: str) -> Path:
    return STUDIES / slug / "data"

def study_fits(slug: str) -> Path:
    return STUDIES / slug / "fits"
```

R-side: use `here::here()` directly; no parallel `paths.R` module needed (each language uses its native idiom; the convention is marker-file resolution).

### Cross-study constants — eliminating magic numbers

Cross-study constants that would drift if duplicated:

```python
# shared/lib/constants.py
RT_MIN_MS = 100
RT_MAX_MS = 10_000
TARGET_N_PER_CONDITION = 50
ALPHA = 0.05
N_BOOTSTRAP = 10_000
CONDITION_LABELS = {"low_load": "Low load", "high_load": "High load"}
```

Used as: `from lib.constants import RT_MIN_MS, RT_MAX_MS`. **Not shipped with the template by default** — most "cross-study" values are actually study-specific (each study sets its own RT cutoffs based on the task), so they belong in `studies/<slug>/study.toml`. Add `shared/lib/constants.py` only when a real cross-study value emerges (e.g., a custom palette used in every chapter). For values that R/Snakemake also need to read, use `shared/<name>.toml` with a thin Python reader in `lib/`, mirroring the `shared/style.toml` + `lib/theme.py` pattern.

### `theme.py` + `style.toml` — consistent plot aesthetics

`shared/style.toml` holds the values (palette, fonts, sizes). `shared/lib/theme.py` reads it and applies to matplotlib:

```toml
# shared/style.toml
[colors]
primary = "#1f77b4"
secondary = "#ff7f0e"
neutral = "#7f7f7f"

[fonts]
family = "Helvetica"
size_body = 11
size_title = 14

[figure]
dpi = 300
width_inches = 4.5
```

```python
# shared/lib/theme.py
import tomllib
from pathlib import Path
import matplotlib.pyplot as plt

_STYLE_PATH = Path(__file__).parent.parent / "style.toml"
with open(_STYLE_PATH, "rb") as f:
    STYLE = tomllib.load(f)

PALETTE = STYLE["colors"]

def apply_theme():
    plt.rcParams.update({
        "font.family":     STYLE["fonts"]["family"],
        "font.size":       STYLE["fonts"]["size_body"],
        "axes.titlesize":  STYLE["fonts"]["size_title"],
        "figure.dpi":      STYLE["figure"]["dpi"],
        "figure.figsize":  (STYLE["figure"]["width_inches"], STYLE["figure"]["width_inches"] * 0.75),
    })
```

Usage: `from lib.theme import apply_theme, PALETTE; apply_theme()` at the top of each notebook/chapter.

**Scope**: `style.toml` is read by analysis code only. Plugins (in `shared/plugins/`) do **not** read it — they're standalone npm packages with their own theming, since they're published independently.

If R becomes prominent, add `theme.R` (location TBD — alongside `lib/theme.py` if there's an R analog of `lib`, or promote `style.toml` to a `style/` folder containing all readers).

### `osf_data_handler.py` — folder-based, no filename regex

A clean rewrite of the existing `osf_data_handler` that the lab uses, eliminating the brittle filename-regex pattern.

**Scoped to jsPsych DataPipe.** DataPipe creates a dedicated OSF component for each study and pushes one file per participant session into it, with auto-generated filenames. This is exactly the right shape for folder-based pulling: the component IS the study boundary, filenames are arbitrary DataPipe outputs that should never be treated as metadata.

**Principle**: filenames are presentation, not data. Metadata about iteration/version/condition lives in *columns inside the file* (recorded by the jsPsych experiment), not in the filename. The handler is a dumb pipe: point at the study's OSF component, download every file.

```python
# shared/lib/osf_data_handler.py
class OSFHandler:
    """Folder-based puller for a jsPsych DataPipe OSF component."""

    def __init__(self, component_id: str, token: str | None = None):
        """component_id is the OSF node ID of the study's DataPipe component."""

    def download_all(self, target_dir: Path) -> list[Path]:
        """Download every file in the study's DataPipe component. No filtering."""

    def list_files(self) -> list[str]:
        """Enumerate files in the component (returns names; caller does not parse them)."""

    def download_file(self, osf_filename: str, target: Path) -> Path:
        """Download one specific file by its DataPipe filename. Rare — only when you
        explicitly need a single file (e.g. spot-checking)."""

    def upload_file(self, local: Path, osf_filename: str) -> None:
        """Push a file back to the component (e.g. processed data, if you want OSF
        as the canonical store for tidy outputs)."""
```

What's **not** here: no `pattern=`, no `iteration=`, no `version=`. The handler doesn't filter.

**Workflow** in per-study `pull.py`:

```python
from lib.osf_data_handler import OSFHandler
from lib.jspsych import load_all
from lib.paths import study
from . import config as cfg

raw_dir = study("_example_study") / "data" / "_raw"

# 1. Pull every file in the study's DataPipe component.
OSFHandler(cfg.OSF_COMPONENT_ID).download_all(raw_dir)

# 2. Load everything into one DataFrame.
df = load_all(raw_dir)

# 3. Filter on METADATA COLUMNS (recorded by the jsPsych experiment), not filenames.
df = df[df.iteration == cfg.ITERATION]
df = df[df.completion_code == cfg.COMPLETION_CODE]

# 4. Per-study shaping.
trials = df.query("trial_type == 'experimental'")[
    ["subject_id", "trial_index", "rt", "response", "condition"]
]
trials.to_csv(study("_example_study") / "data" / "trial.csv", index=False)
```

**Contract with the experiment code**: jsPsych code must stamp every trial with the metadata you'll later want to filter on (iteration, completion_code, condition, etc.). The DataPipe OSF component is the only thing the handler depends on; filenames are arbitrary.

**Edge case** — backfilling metadata for old data: do it in `pull.py` after `load_all`, by inferring from the component. Never by parsing filenames.

**Future generalization** — when other data sources appear (Prolific direct exports, JATOS, raw S3 dumps), they get their own modules (`shared/lib/prolific_data_handler.py`, etc.). Each is scoped to its source's quirks. The DataFrame-after-filter pattern stays the same.

### `jspsych.py` — robust JSON parsing primitives

```python
# shared/lib/jspsych.py
import json
import warnings
from pathlib import Path
import pandas as pd

def load_raw(json_path: Path) -> pd.DataFrame:
    """Load one participant's jsPsych output.

    Handles both JSON array (`[{...}, {...}]`) and JSON Lines formats.
    Raises FileNotFoundError if missing; ValueError on malformed JSON.
    Warns and returns empty DataFrame on empty file.
    """
    if not json_path.exists():
        raise FileNotFoundError(json_path)
    text = json_path.read_text()
    if not text.strip():
        warnings.warn(f"Empty file: {json_path}")
        return pd.DataFrame()
    try:
        if text.strip().startswith("["):
            return pd.DataFrame(json.loads(text))
        return pd.read_json(text, lines=True)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in {json_path}: {e}") from e

def load_all(raw_dir: Path) -> pd.DataFrame:
    """Concatenate all participant files in a directory into one tidy frame."""
    frames = []
    for f in sorted(raw_dir.glob("*.json")):
        df = load_raw(f)
        if df.empty:
            continue
        df["source_file"] = f.name
        frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

def expand_response_json(df: pd.DataFrame, col: str = "response") -> pd.DataFrame:
    """jsPsych surveys nest responses as JSON strings; flatten to columns."""
    parsed = df[col].apply(lambda x: json.loads(x) if isinstance(x, str) else {})
    expanded = pd.json_normalize(parsed)
    return pd.concat([df.drop(columns=[col]), expanded.set_index(df.index)], axis=1)
```

Deliberately *not* included: a `filter_trial_type` wrapper. `df[df.trial_type == "experimental"]` is one line; a wrapper adds ceremony without value.

### `cluster.py` — Sherlock sync helpers

Python API for the local↔Sherlock file-sync workflow. Job submission itself is handled by Snakemake (`snakemake --executor slurm`); `cluster.py` is just the rsync layer that gets code and small inputs up, and pulls fits/results down.

```python
# shared/lib/cluster.py
import subprocess
from pathlib import Path
from lib.paths import PROJECT_ROOT

SHERLOCK_HOST = "sherlock"  # set in ~/.ssh/config

def sync_up(local_root: Path = None, remote_root: str = "~/projects/{{project_name}}/"):
    """rsync local project to Sherlock, excluding caches and outputs."""
    local_root = local_root or PROJECT_ROOT  # from lib.paths
    subprocess.run([
        "rsync", "-avz",
        "--exclude=.git/", "--exclude=_book/", "--exclude=__pycache__/",
        "--exclude=.venv/", "--exclude=*_cache/",
        f"{local_root}/", f"{SHERLOCK_HOST}:{remote_root}",
    ], check=True)

def sync_down(remote_path: str, local_path: Path):
    """Pull results back from Sherlock."""
    subprocess.run([
        "rsync", "-avz",
        f"{SHERLOCK_HOST}:{remote_path}", str(local_path),
    ], check=True)

def run_snakemake(remote_root: str = "~/projects/{{project_name}}/", target: str = "all"):
    """ssh to Sherlock and run snakemake with the SLURM executor."""
    subprocess.run([
        "ssh", SHERLOCK_HOST,
        f"cd {remote_root} && uv run snakemake --executor slurm --jobs 100 {target}",
    ], check=True)

def queue() -> str:
    """Show user's current Sherlock queue."""
    return subprocess.run(["ssh", SHERLOCK_HOST, "squeue -u $USER"],
                          capture_output=True, text=True, check=True).stdout

def seff(jobid: str) -> str:
    """Report a completed job's CPU/memory efficiency (informs next rule's resources)."""
    return subprocess.run(["ssh", SHERLOCK_HOST, f"seff {jobid}"],
                          capture_output=True, text=True, check=True).stdout
```

CLI entry: `lib/cluster.py` ends with a small `fire.Fire()` block so each function is callable as `python -m lib.cluster sync_up` / `python -m lib.cluster run_snakemake` / `python -m lib.cluster seff 12345`. No separate shell scripts needed.

**Sherlock workflow** documented in CLAUDE.md:
1. SSH ControlMaster set up in `~/.ssh/config` (one Duo prompt per 8h session).
2. `uv` for environment management (no conda; Sherlock-supported per their docs).
3. Sync up → submit → poll/notify → sync down. The Duo prompt is irreducible; everything else is one-line.

### `plugins/` — jsPsych plugins in-project

Each plugin is a self-contained npm package (TypeScript + Rollup). Scaffolded by `~/Code/personal/web-experiment-dev/create-plugin/` (outside the template). When ready, published to npm; experiments load via CDN.

Plugins are **not** project-locked: a plugin developed for project A may later be used by project B. The decision to live in `shared/plugins/` vs. extract to `~/Code/libraries/` is judgment-call (extract when it becomes lab-shared infrastructure).

## `studies/<slug>/` — the baseline

One folder per study. Self-contained: experiment, stimuli, data, fits, preregistration, study-specific config. No iterative analysis code lives here.

```
studies/_example_study/
├── README.md                          # study overview, design summary, status
├── study.toml                         # study-specific config (TOML; loaded via lib.paths.study_config)
├── experiment/                        # jsPsych code (scaffolded by create-experiment)
├── stimuli/
│   ├── generate.py                    # generation script (one-shot, frozen)
│   └── files/                         # actual stimulus assets
├── data/
│   ├── pull.py                        # OSF pull → tidy CSVs (uses lib/osf_data_handler)
│   ├── trial.csv                      # tidy trial-level (committed)
│   ├── session.csv                    # tidy session-level
│   └── block.csv                      # optional, when relevant
├── fits/                              # generative-model outputs (committed when small)
│   ├── rl_agent_predictions.parquet
│   └── bayesian_observer_choices.csv
└── {{study_slug}}_preregistration.md  # OSF template populated
```

### `study.toml`

Study-specific config in TOML. Loaded as a dict via `lib.paths.study_config(slug)`, or directly by Snakemake as `configfile: "studies/{slug}/study.toml"`. Chosen over `config.py` because:

- studies/ stays as data-shaped folders — no `__init__.py`, no `exec()`, no `sys.path` hacks
- language-agnostic: Python (`tomllib` stdlib), R (`RcppTOML`), Snakemake (built-in) all read it
- matches `shared/style.toml` — one parser, one mental model for config

```toml
# studies/_example_study/study.toml
osf_component_id = "abc12"        # OSF node ID of the study's DataPipe component
datapipe_id      = "xyz789"       # jsPsych DataPipe experiment ID
iteration        = "iter3"        # value stamped inside trials, used as post-load filter
completion_code  = "C1ABC2DE"
target_n         = 60

[condition_labels]
cond_a = "Condition A"
cond_b = "Condition B"
```

Usage in scripts:

```python
from lib.paths import study_config
cfg = study_config("_example_study")
component = cfg["osf_component_id"]
labels    = cfg["condition_labels"]    # nested dict
```

### `data/` — tidy behavioral data only

Three canonical aggregation levels (subset to what's relevant):
- `trial.csv` — one row per trial
- `session.csv` — one row per participant-session
- `block.csv` — one row per block within a session (when applicable)

These are *lightly processed*: shape (raw → tidy) and universal derivations (RT in ms, correct as boolean, condition labels resolved). Analytic aggregations (per-condition means, etc.) are computed on-the-fly by analyses, **not** persisted as additional CSVs. This eliminates csv proliferation.

Raw downloads land in a `_raw/` subfolder, gitignored:
```
studies/<slug>/data/
├── pull.py
├── _raw/                  # gitignored OSF cache, intermediate
├── trial.csv              # committed tidy
├── session.csv
└── block.csv
```

### `fits/` — generative-model outputs only

Outputs of *generative* models — cognitive models that, given parameters and a seed, produce predictions/simulations. These feed *into* analyses as inputs:
- RL agent's simulated trial-by-trial actions
- Bayesian observer's predicted choices
- Cached predictions used as covariates

**Not in `fits/`**: brms posteriors, lme4 results, regression outputs. These are *outputs of statistical analysis*, computed in chapter scripts and cached in `analyses/<study>/_cache/` (gitignored).

The contract: `fits/` is reproducible given (a) the model definition in `shared/models/`, (b) the fitting script in `analyses/<study>/fit_<model>.py`, and (c) a recorded seed.

**Default format: `.parquet`.** Faster to load than CSV (~9×), smaller on disk (~20% of CSV size), and `fits/` outputs are typically machine-only (no human grep). CSV remains the default for `studies/<slug>/data/*.csv` because tidy behavioral data benefits from git-diffability and ad-hoc inspection.

### Preregistration

One markdown file per study, filename `{{study_slug}}_preregistration.md`. Template: the OSF Preregistration template at `/Users/justyang/Downloads/OSF Preregistration.md` (copied into the template at scaffold time).

### Iteration log in `studies/<slug>/README.md`

The per-study `README.md` ends with an `## Iteration log` section, where every deployment of the experiment (pilot, prereg run, replication, patched re-run) is recorded as a dated entry. Each entry includes: project, experiment, DataPipe ID, iteration name (the value stamped inside each row of data), preregistration link (or "none"), commit SHA (linked), and free-form notes. Reverse-chronological; new entries on top.

This is the canonical record of "what we ran, when, with what code" — git log alone doesn't capture the binding between a commit and a particular deployment's data. Pattern inspired by environment_design's `experiments-readme.md` which logs all iterations across all experiments in one document; we put one log per study instead.

## `analyses/` — Quarto book + heavy script sidecars

The iterative interpretive work, organized as a Quarto book. Each chapter is a *scientific unit* (a study, a cross-study comparison, a synthesis), not a file-organization artifact.

```
analyses/
├── _quarto.yml                       # book config (chapters listed)
├── index.qmd                         # intro: project overview, study list, status
├── <study1_name>/
│   ├── README.md                     # ← pipeline / script order / dependencies
│   ├── <study1_name>.qmd             # the chapter (in the book)
│   ├── fit_<model>.py                # heavy script (referenced by Snakefile rule)
│   └── _cache/                       # gitignored brms/lme4 caches
├── <study2_name>/
├── <cross_topic>/                    # cross-study chapter + scripts
│   └── <cross_topic>.qmd
└── _book/                            # render output (gitignored)
```

`.sbatch` files do **not** live in `analyses/<study>/`. SLURM directives are declared as `resources:` blocks in the project-root `Snakefile`. Each `fit_<model>.py` is invoked by a Snakemake rule that submits it to SLURM with the right resources.

### Chapters are scientific units

Naming: `<study_name>.qmd`, `<cross_topic>.qmd`. Not `01_confirmatory.qmd`. The confirmatory/exploratory distinction lives as **sections inside** the chapter:

```markdown
# Study 1: Design Inference

## Background and design

## Confirmatory analyses

(pre-registered tests; mirrors {{study_slug}}_preregistration.md)

## Exploratory analyses

(post-data; clearly labeled)

## Modeling

(loads from studies/study1/fits/ + analyses/study1/_cache/)

## Summary
```

Reviewers can `grep` for "Confirmatory" to find what was preregistered.

### `_quarto.yml`

```yaml
project:
  type: book
book:
  title: "{{Project Title}}"
  chapters:
    - index.qmd
    - <study1_name>/<study1_name>.qmd
    - <study2_name>/<study2_name>.qmd
    - <cross_topic>/<cross_topic>.qmd
  bibliography: ../papers/references.bib
format:
  html: {theme: cosmo, code-fold: true, toc: true}
  pdf: {documentclass: scrreprt}
```

Only `.qmd` files listed are rendered as chapters. `.py`/`.sbatch`/non-listed `.qmd` files are ignored — they coexist in the folder as supporting infrastructure.

### Heavy scripts as sidecars

Cluster-bound model fits and other expensive computations are *not* in chapter chunks. They run out-of-band via Snakemake:

1. `analyses/<study>/fit_<model>.py` reads from `studies/<study>/data/`, fits the model, writes results to either `studies/<study>/fits/` (generative outputs, committed as `.parquet`) or `analyses/<study>/_cache/` (analytic outputs, gitignored).
2. A rule in the project-root `Snakefile` invokes this script. SLURM directives are declared as `resources:` / `threads:` blocks on the rule, not in a sibling `.sbatch` file.
3. `analyses/<study>/<study>.qmd` has small chunks that *load* the outputs and produce summary tables/figures. Sub-second renders.

**One script, two scales**: every heavy `.py` accepts a `--smoke` flag that runs on a small subset locally (for iteration). The Snakemake rule runs the full version. Workflow:
```bash
# Local iteration (fast)
python analyses/study1/fit_rl.py --smoke

# Push code to cluster + run the full DAG
python -m lib.cluster sync_up
ssh sherlock 'cd ~/projects/<project> && snakemake --executor slurm --jobs 100'
python -m lib.cluster sync_down studies/<study>/fits/ studies/<study>/fits/
```

### `README.md` per chapter folder

Each `analyses/<study>/` folder has a `README.md` documenting:
- Script execution order (which Snakemake rules to run, in what order, when invoked by name)
- Dependencies (which `studies/<slug>/data/` and `studies/<slug>/fits/` files are required by the chapter)
- How to render the chapter standalone (`quarto render <study>.qmd` or `quarto preview`)

Example:
```markdown
# Study1 analysis pipeline

## Order
1. `snakemake studies/study1/data/trial.csv` (re-pulls if config or pull.py changed)
2. `snakemake studies/study1/fits/rl_agent.parquet` (cluster-submits via --executor slurm)
3. `quarto render <study1>.qmd` (or just `snakemake analyses/_book/`)

## Dependencies
- shared/lib (paths, theme, constants)
- shared/models.RLAgent
- studies/study1/data/trial.csv
- studies/study1/fits/rl_agent.parquet
```

### Ad-hoc exploration

A `.qmd` not listed in `_quarto.yml` is invisible to the book render but renderable individually with `quarto render path.qmd`. Use for scratch work that hasn't earned chapter status.

### Interactive development mode

`quarto preview` is the canonical Quarto dev mode: watches the `.qmd` files, re-renders on save, serves the book on a local port with hot-reload. For full "interactive development" — book preview plus any local dashboards together — the template ships a `Makefile` with an `interactive` target:

```makefile
# Makefile
.PHONY: book dashboards interactive

book:
	cd analyses && uv run quarto preview --port 4444 --no-browser

dashboards:
	uv run streamlit run analyses/_example_study/dashboard.py --server.port=8501 &

interactive: dashboards
	@echo "Dashboards: http://localhost:8501"
	@echo "Book preview at http://localhost:4444"
	$(MAKE) book
```

`make interactive` from the project root: dashboards spin up in the background, then `quarto preview` runs in the foreground (auto-rerendering on `.qmd` edits). Chapter buttons pointing at `localhost:8501` now work because the dashboards are live. One command for the whole reading environment.

For just the book without dashboards: `make book`.

### Quarto book interactivity

Chapters can hold three flavors of interactivity, used appropriately:

1. **Inline widgets** (preferred for explorable visualizations) — `ojs` (Observable JS) chunks, Plotly figures from `{python}` chunks, htmlwidgets from `{r}` chunks. All client-side, no server, embedded directly in the rendered HTML book.

2. **Localhost dashboard link** (for Streamlit/Shiny/Panel apps that need a running server) — chapter has a `<a class="btn">` linking to `http://localhost:8501`; user starts the server via a documented `make` target (`make dashboard-<study>`). The button returns "connection refused" until the server is running. Acceptable friction: the user has a terminal open anyway.

3. **Deployed dashboard link** (when the dashboard lives at a stable URL) — button is a direct hyperlink, no Make step.

Text-only chapters are fine — a `methods.qmd` or `discussion.qmd` is just prose, possibly with embedded `<iframe>`s linking to live experiment demos hosted on GitHub Pages or DataPipe.

## `writeups/`, `presentations/`, `figures/`, `papers/`, `notes/`

Four top-level siblings for non-code work, with `figures/` as a peer for polished outputs. No umbrella `docs/` folder (rejected because manuscripts under "docs" misreads software docs convention).

### `writeups/` (unstructured)

Papers, posters, response letters. Organized as the project sees fit — most natural is per-venue subfolders (`writeups/cogsci2026/`, `writeups/cognition_revision/`), but not enforced.

### `presentations/` (unstructured)

Slide decks (Keynote source + PDF exports). Most natural: per-event subfolders.

### `figures/` (top-level)

Polished/final figures: Keynote/Illustrator source + PDF exports. The canonical home referenced by writeups and presentations. Code-generated figures (Quarto book outputs) live in `analyses/_book/` (gitignored) and don't pollute this folder.

The flow:
1. Chapter chunk produces `analyses/_book/figs/study1_fig2a.png`.
2. Figure migrates to `figures/fig2_main_result.pdf` (committed) after Illustrator polish.
3. `writeups/<venue>/manuscript.tex` references `../figures/fig2_main_result.pdf`.

### `papers/` (incoming reading)

PDFs of literature **committed** (not gitignored — readable by collaborators without re-downloading). `references.bib` is the canonical bibliography used by the Quarto book and any writeups.

### `notes/` (informal docs and guides)

A flexible space for any project documentation that isn't code. Includes:
- Meeting notes, design-decision logs, brainstorming, drafts that aren't going anywhere yet.
- **Longer-form conventions and guides** that don't fit naturally in `CLAUDE.md` or `notes/sherlock.md`. Examples: a project-specific onboarding doc, a "how we name our conditions" reference, a writeup of an analytic decision that future-you will need to remember.

The boundary with `CLAUDE.md` / `notes/sherlock.md`: those two are short, agent-discoverable, action-oriented (an agent reads them before doing something). `notes/` is human-discoverable, narrative, reference-style. When something gets long enough that inlining it in `CLAUDE.md` would bloat the agent context, it migrates to `notes/<topic>.md` and `CLAUDE.md` keeps a one-line pointer to it.

## Orchestration: `Snakefile` at project root

The pull → fit → render DAG is encoded as a Snakefile, not as standalone `.sbatch` files. Snakemake reruns only stale outputs, parallelizes independent rules, and integrates natively with SLURM (rules become cluster jobs via `--executor slurm`).

A starting `Snakefile`:

```python
configfile: "snakeconfig.yaml"
STUDIES = config["studies"]
MODELS  = config["models"]

rule all:
    input: "analyses/_book/index.html"

rule pull_data:
    input:  "studies/{study}/data/pull.py"
    output:
        "studies/{study}/data/trial.csv",
        "studies/{study}/data/session.csv",
    shell: "uv run python {input}"

rule fit_model:
    input:
        data   = "studies/{study}/data/trial.csv",
        script = "analyses/{study}/fit_{model}.py",
    output: "studies/{study}/fits/{model}.parquet"
    threads: 4
    resources:
        mem_mb        = 8000,
        runtime       = 240,
        slurm_partition = "normal",
    shell: "uv run python {input.script}"

rule render_book:
    input:
        expand("studies/{study}/data/trial.csv", study=STUDIES),
        expand("studies/{study}/fits/{model}.parquet", study=STUDIES, model=MODELS),
    output: directory("analyses/_book/")
    shell: "cd analyses && quarto render"
```

`snakeconfig.yaml` declares the studies and models:
```yaml
studies: [_example_study]
models:  [rl_agent]
```

**Execution**:
- Local: `snakemake --cores 4 all` — runs everything locally.
- Cluster: `snakemake --executor slurm --jobs 100` (from Sherlock after `sync_up`). Each rule's `resources:` and `threads:` blocks become `sbatch` directives automatically — no hand-written `.sbatch` files needed.

**What this replaces**: the `.sbatch` sidecar files in `analyses/<study>/` go away. Their SLURM directives become `resources:` blocks in the corresponding rules. The Snakefile *is* the cluster configuration plus the DAG.

**`--smoke` development pattern stays**: `python analyses/<study>/fit_rl.py --smoke` runs locally on a subset for iteration; the Snakemake rule runs the full version. Same script, two scales.

**Parametric sweeps**: use Snakemake wildcards rather than SLURM job arrays. The Snakefile is the single source of truth for what runs and at what scale.

## Tooling

### Python: `uv` (no conda)

`pyproject.toml` + `uv.lock` define the environment. `uv sync` reinstalls; `uv pip install -e .` registers `lib` + `models`.

Sherlock-compatible (per https://www.sherlock.stanford.edu/docs/software/using/python/#using-uv): install uv as a single binary; venvs in `$SCRATCH` to avoid `$HOME` quota; `module load python/3.12.x` + `source $SCRATCH/venvs/<project>/bin/activate` + `uv sync` inside SLURM jobs. The template pins Python 3.12 via `.python-version` and `requires-python = ">=3.12"`; uv automatically picks the latest 3.12 available.

### R / Julia / etc.

When R is used: `renv.lock` at project root. Use `here::here()` for paths.
When Julia: `Project.toml` + `Manifest.toml` at project root.
Each language manages its own deps at root level; no umbrella tool.

### Sherlock workflow

Operational details live in `notes/sherlock.md` (separate from `CLAUDE.md` to keep the agent-conventions file focused). `CLAUDE.md` points at `notes/sherlock.md` with a trigger phrase like "before submitting any cluster work, read notes/sherlock.md" so the agent loads it when relevant.

What goes in `notes/sherlock.md`:
- `~/.ssh/config` snippet with `ControlMaster auto` + `ControlPersist 8h` (one Duo prompt per session).
- uv-on-Sherlock setup (per [Sherlock's uv docs](https://www.sherlock.stanford.edu/docs/software/using/python/#using-uv)): set `UV_CACHE_DIR` outside `$HOME`; venvs in `$SCRATCH`.
- `python -m lib.cluster sync_up` / `sync_down` invocation.
- `snakemake --executor slurm` invocation pattern.
- `seff <jobid>` as the post-job efficiency check (informs the next rule's `resources:` block).
- `OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK` + `MKL_NUM_THREADS=$SLURM_CPUS_PER_TASK` in any Snakemake-generated job environment (preventing NumPy/MKL over-threading that degrades performance on shared nodes).
- The irreducible Duo 2FA prompt on first connection per session.

`CLAUDE.md` itself stays focused on cross-cutting project conventions — see the "Conventions summary" section below.

## Conventions summary

### Naming
- Lowercase, underscores. Study slugs: `<expN>_<short_name>` or just `<short_name>`.
- **Names should be machine-parseable.** No hidden underscores or dashes inside what would otherwise be a value (e.g. `iter-2` not `iter_2_v3`). Inspired by BIDS but without full BIDS adoption.
- **Zero-pad sequential numbers** so they sort lexically: `figure-01.pdf`, `figure-02.pdf`, ..., `figure-10.pdf` — never `figure-1.pdf`/`figure-10.pdf` (broken sort once you cross ten).

### Code conventions
- **Paths**: import from `lib.paths`. Never `../../`. Never hand-counted `Path(__file__).parents[N]`.
- **Constants**: per-study in `studies/<slug>/study.toml`. If cross-study values emerge, add them to `shared/` (TOML + reader for cross-language; Python module for Python-only/derived). No magic numbers inline.
- **Type hints**: required on `shared/lib/` and `shared/models/` public functions (annotate args + return type). Optional on study-specific scripts called once.
- **Logging**: use `logging` module (not `print`) for cluster-bound and long-running scripts — SLURM captures stdout, and `logging` provides automatic timestamps + severity tags so you can monitor progress. `print` is fine for short local scripts.
- **Assertions**: per-study `pull.py` ends with sanity checks on the tidy outputs (`assert df.subject_id.nunique() >= cfg.TARGET_N`, `assert df.rt.between(0, 60_000).all()`, etc.). Catches silent data corruption before it propagates into analyses.

### Project layout
- **Style**: `apply_theme()` at the top of analysis files. Plot colors from `lib.theme.PALETTE`.
- **OSF data**: pull entire DataPipe component via `OSFHandler.download_all`. Filter on metadata columns, never on filenames.
- **Fits**: generative outputs in `studies/<slug>/fits/` as `.parquet`; statistical analysis caches in `analyses/<study>/_cache/` (gitignored).
- **Chapters**: scientific names, not analysis-type names. Confirmatory/exploratory as sections within.

### Cluster work
- The Snakefile is the orchestrator. Don't hand-write `.sbatch` files; declare resources in Snakemake rules.
- One script, two scales (`--smoke` for local iteration, no flag for full runs invoked by Snakemake).
- `seff <jobid>` after every job; right-size the next rule's `resources:` block accordingly.
- `OMP_NUM_THREADS` matched to allocated cores (handled by notes/sherlock.md setup).

### Tests
- No top-level `tests/` ships in the template. Test infrastructure should grow organically.
- When `shared/lib/` or `shared/models/` accumulates non-trivial logic that warrants verification, add a top-level `tests/` directory and a pytest configuration in `pyproject.toml`.

## Implementation plan

The actual template scaffolding is the next step. Suggested order:
1. Create the top-level folder skeleton.
2. Write `shared/lib/{paths,constants,theme,jspsych,osf_data_handler,cluster}.py` with documented interfaces and type hints on public functions (full implementations can iterate).
3. Write `shared/style.toml` with default values.
4. Write `pyproject.toml`, `.gitignore`, `LICENSE` (MIT), `README.md`, `CLAUDE.md`, `notes/sherlock.md`.
5. Write the starting `Snakefile` + `snakeconfig.yaml` at root.
6. Build the `studies/_example_study/` working stub (with `pull.py` showing the canonical OSF→tidy flow, ending in study-specific assertions).
7. Build the `analyses/_quarto.yml` + `analyses/index.qmd` + one example chapter folder with a `README.md`, a `<study>.qmd`, and an example `fit_*.py` (no `.sbatch` — Snakemake handles SLURM).
8. Populate `papers/references.bib` as empty placeholder; copy OSF preregistration template into `_example_study/`.
9. (Deferred until needed) Smoke tests for `lib.paths` — added to a top-level `tests/` when `shared/` accumulates enough logic to warrant verification.

## Open questions / future considerations

- **R parity**: `theme.R` and an R-side path helper will be needed when R analysis grows. Decision deferred until the first R-heavy chapter.
- **Pluginization**: whether plugins should ultimately migrate from `shared/plugins/` to `~/Code/libraries/` (lab-shared) is project-by-project judgment.
- **Pixi for polyglot envs**: noted as an upgrade option but not adopted by default (uv + renv handle current cases).
- **Containers (Docker/Apptainer)** for full reproducibility: noted as the next reproducibility step beyond `uv.lock`. Adoption when a project needs to share with reviewers who don't have uv, or when system-library reproducibility matters.
- **Quarto manuscript type**: separate from Quarto book; if a project wants the manuscript also in Quarto (vs LaTeX), it goes in `writeups/<venue>/` as its own Quarto project.
- **Memory files** (PRD.md, PLANNING.md, TASKS.md, SCRATCHPAD.md per Russ Poldrack's parcelextract): considered and rejected. CLAUDE.md + Claude Code's built-in task tooling cover the same ground without proliferating top-level files.
