# _example_study

(one paragraph describing the research question and design — replace this and the heading when adapting the template to a real study)

## Status

- [ ] stimuli generated (`studies/_example_study/stimuli/generate.py`)
- [ ] preregistration finalized and submitted to osf
- [ ] experiment deployed via datapipe
- [ ] data collection complete
- [ ] data pulled and tidied (`studies/_example_study/data/pull.py`)

## Pipeline

snakemake drives the pipeline:

- `snakemake studies/_example_study/data/trial.csv` — pulls + tidies
- `snakemake studies/_example_study/fits/rl_agent.parquet` — fits the example model
- `snakemake analyses/_book/` — renders the quarto book

local iteration on the fit script:

```bash
uv run python analyses/_example_study/fit_rl_agent.py --smoke
```

## Key files

- `study.toml` — study-specific config (osf component id, datapipe id, target N, condition labels); loaded via `lib.paths.study_config(slug)`
- `_example_study_preregistration.md` — preregistration plan-of-record
- `experiment/` — jspsych source for the deployed experiment
- `stimuli/generate.py` + `stimuli/files/` — stimulus generation script + outputs
- `data/pull.py` + `data/trial.csv` — osf puller + tidy outputs
- `fits/` — generative-model outputs (`.parquet`, committed when small)

## Iteration log

every deployment of the experiment gets one entry below. include enough metadata that future-you (or a collaborator) can reproduce what was run. add new entries in reverse-chronological order (most recent at top).

### YYYY-MM-DD — short description of this iteration

- **project:** `project_name`
- **experiment:** `_example_study` (or sub-variant if conditions are split across deployments)
- **datapipe id:** `<datapipe-id>`
- **iteration name:** `<iteration-name>` (the value stamped on each row inside the data)
- **preregistration:** [osf.io/...](https://osf.io/...) or "none"
- **commit:** [`<sha>`](https://github.com/...)
- **repo:** [`<owner>/<repo>`](https://github.com/...) (optional; only when running from a fork)
- **notes:** what changed since the last iteration, any quirks worth remembering, links to demos, version pins for plugins, etc.

<!--

### YYYY-MM-DD — next iteration

- **project:**
- **experiment:**
- **datapipe id:**
- **iteration name:**
- **preregistration:**
- **commit:**
- **notes:**

-->
