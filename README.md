# Project name

(one-paragraph description of the project goes here -- replace this heading and paragraph with your project's name and summary)

## General points

- for folder and file names:
	+ don't use whitespace; use underscores
	+ (almost always) lowercase
	+ zero-pad sequential numbers so they sort: `figure-01.pdf`, not `figure-1.pdf`
	+ no hidden separators inside values — `iter-2`, not `iter_2_v3`
- never hardcode paths in your code
	+ import from `lib.paths` everywhere: `from lib.paths import STUDIES, study_data`
	+ no `../..`, no hand-counted `Path(__file__).parents[N]`
- no magic numbers
	+ study-specific config goes in `studies/<slug>/study.toml`
	+ if cross-study values emerge, add them to `shared/` — `.toml` if any non-python tool needs them, `.py` (e.g. `shared/lib/constants.py`) if they're python-only or derived
- some folders are empty except for a `.gitkeep` file
	+ feel free to delete it once you've added something else
- each study folder has a `README.md` describing its design and status — update it as the study progresses
- set up a slack channel for the project and link the github repo to it
- see the lab wiki for more help: <https://github.com/cicl-stanford/wiki/wiki>

## Quick start

after cloning:

```bash
make doctor      # check what's installed (uv, R, quarto, snakemake)
make setup       # bootstrap python (uv) + R (renv) envs in one go
```

then do the per-project renames:

- replace `project_template` in `pyproject.toml` with your project name; set author info
- update the title in `analyses/_quarto.yml`
- if you'll pull data from osf: get a personal access token at <https://osf.io/settings/tokens> and `export OSF_TOKEN=...` in your shell rc or a project-local `.env` (gitignored). see `CLAUDE.md` for scope details.

what `make setup` does under the hood:
- python: `uv sync --extra dev` + `uv pip install -e .` from `pyproject.toml`, generates `uv.lock`
- R: bootstraps renv (writes `.Rprofile` + `renv/`). if `renv.lock` exists, restores from it; otherwise installs the starter packages (tidyverse, brms, here, RcppTOML, arrow) and snapshots to a fresh `renv.lock`. first run is slow because brms compiles stan.

if R isn't installed, `make setup` skips the R half with a warning; run `make setup-r` after installing R to finish.

note: `uv.lock` and `renv.lock` are gitignored in the template by design — see the comment in `.gitignore` and remove those two lines to start committing them once your dep set has settled.

## Repository structure

```
project/
├── shared/                  # code that crosses studies
│   ├── lib/                 # python utilities (paths, theme, data handlers, ...)
│   ├── models/              # models
│   ├── plugins/             # jspsych plugins
│   └── style.toml           # palette, fonts, figure sizes
├── studies/<slug>/          # one folder per study
│   ├── README.md
│   ├── study.toml           # study-specific config (osf component id, datapipe id, target, ...)
│   ├── experiment/          # deployed jspsych code
│   ├── stimuli/             # stimulus generator + outputs
│   ├── data/                # osf puller + tidy CSVs
│   ├── fits/                # generative-model outputs (.parquet)
│   └── <slug>_preregistration.md
├── analyses/                # quarto book + heavy fit scripts
├── writeups/                # papers, posters, response letters
├── presentations/           # slide decks
├── figures/<fig_slug>/      # one folder per polished figure (see figures/README.md)
├── papers/                  # pdfs we've read + references.bib
├── notes/                   # informal docs + longer-form guides (incl. sherlock.md)
├── Snakefile                # orchestrates pull → fit → render
├── Makefile                 # convenience targets (run `make help`); R deps live here
└── pyproject.toml           # python deps (infrastructure layer)
```

### shared

cross-study infrastructure. `shared/lib/` has python utilities (paths, osf data handler, jspsych parsing, cluster sync) plus the matplotlib theme (`theme.py`) and ggplot theme (`theme.R`); both read palette/fonts from `shared/style.toml`. `shared/models/` holds importable cognitive-model definitions. `shared/plugins/` holds jspsych plugin source.

### studies

one folder per study. each contains the experiment code, stimuli (with their generator), data (with the osf puller), preregistration, and any committed fit outputs. study folders are meant to be frozen once a study has launched — iterate by cloning to a new slug instead of editing in place.

### analyses

quarto book of analyses, **primarily in R** (tidyverse / brms / ggplot). one chapter per scientific unit — typically one chapter per study, named for the study itself. confirmatory and exploratory analyses go as sections within the chapter.

most fits run inline as chapter chunks with brms's `file=` caching. for fits long enough to want sherlock offload, lift them into sidecar scripts (`analyses/<slug>/fit_<tool>.R` for brms/lme4, `analyses/<slug>/fit_<model>.py` for python generative models). snakemake orchestrates the pull → fit → render pipeline.

### writeups, presentations, figures

outgoing deliverables. writeups for papers and posters, presentations for slide decks, figures for polished publication figures.

`figures/` uses a per-folder convention: `figures/<fig_slug>/` holds the composer file (affinity designer / illustrator / keynote), a `source/` subfolder with linked panels generated by analyses chunks (`ggsave` to `figures/<fig_slug>/source/<panel>.pdf`), and final PDF + PNG exports. see `figures/README.md` for the linking + naming details.

### papers, notes

incoming reading (pdfs are committed; bibliography in `references.bib`) and internal docs (meeting notes, design decisions, longer-form guides — including `notes/sherlock.md` for cluster setup).

## The pipeline

three stages: **pull** raw data from osf → **fit** models → **render** the quarto book. snakemake wires them together by file dependencies; asking for any artifact triggers everything upstream of it. the makefile wraps a few common invocations.

### producing artifacts (snakemake)

```bash
# pull + tidy data for one study (downloads from osf, writes trial.csv / session.csv)
snakemake studies/<slug>/data/trial.csv

# fit a brms (or lme4, etc.) sidecar — analyses/<slug>/fit_<tool>.R → _cache/<tool>_main_effect.rds
snakemake analyses/<slug>/_cache/brms_main_effect.rds

# fit a python generative model — analyses/<slug>/fit_<model>.py → studies/<slug>/fits/<model>.parquet
snakemake studies/<slug>/fits/<model>.parquet

# everything: pull every study, render the book (which pulls in fits via brms's file= cache)
snakemake all
```

### iterating on prose / figures (quarto)

`snakemake` is one-shot. for live editing of `.qmd` chapters, use quarto's preview mode:

```bash
make book         # live preview at http://localhost:4444; re-renders on save
make render       # one-shot render to analyses/_book/ (no live preview)
```

these call `quarto preview` / `quarto render` directly and assume trial.csv + fits already exist (run `snakemake all` first if not).

### offloading expensive fits to sherlock

`fit_brms` (R sidecars) and `fit_py` (python sidecars) dispatch to slurm; `pull_data` and `render_book` stay on the controller (see `localrules` in the Snakefile).

```bash
make sync-up                                                     # rsync project to sherlock
ssh sherlock 'cd ~/projects/<project> && snakemake --executor slurm'
make sync-down                                                   # rsync results back
                                                                 # (override REMOTE/LOCAL — `make help`)
```

see `notes/sherlock.md` for one-time cluster setup (ssh config, uv, renv, gcc).

## Adding a new study

- `cp -r studies/_example_study studies/<new_slug>`
- rename `_example_study_preregistration.md` to `<new_slug>_preregistration.md`
- fill in `study.toml` (osf component id, datapipe id, target N, etc.) — Snakemake autodiscovers any `studies/<slug>/` containing a `study.toml`
- add `analyses/<new_slug>/` with a chapter `.qmd` and any sidecar `fit_<tool>.R` or `fit_<model>.py` scripts
- list the chapter in `analyses/_quarto.yml`

## CRediT author statement

each public repository should have a [credit author statement](https://www.elsevier.com/authors/policies-and-guidelines/credit-author-statement). Use [this template](https://docs.google.com/spreadsheets/d/1NViqDJMVOQzfRdhwYBe6z0uYzUQ7vTyjA7580LXMy_4/copy) to fill it in.