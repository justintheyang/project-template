"""Snakefile — orchestrates pull -> fit -> render for the project.

Local: snakemake --cores 4 all
Cluster (from Sherlock): snakemake --executor slurm --jobs 100 all

Only the `fit_*` rules dispatch to SLURM. Data pulls and book renders
stay on the controller (declared via `localrules` below) — pulls are
bandwidth-bound, renders need Quarto which usually isn't on the cluster.

Two fit-rule shapes:
  - `fit_brms`: R sidecar (analyses/<study>/fit_<tool>.R) → rds in _cache/
                The typical analysis pattern. brms / lme4 / etc.
  - `fit_py`:   Python sidecar (analyses/<study>/fit_<model>.py) → parquet
                in studies/<study>/fits/. For generative-model fits (RL
                agents, Bayesian observers); committed because reproducible
                from a seed.
"""

from pathlib import Path

# Autodiscover studies: any studies/<slug>/ folder with a study.toml counts.
# To exclude a study from `render_book`, also leave it out of analyses/_quarto.yml.
STUDIES = sorted(
    p.name for p in Path("studies").iterdir()
    if p.is_dir() and (p / "study.toml").exists()
)

# Rules that always run on the controller, never as SLURM jobs.
localrules: all, pull_data, render_book


rule all:
    input:
        "analyses/_book/",


rule pull_data:
    input:
        script = "studies/{study}/data/pull.py",
        config = "studies/{study}/study.toml",
    output:
        trial   = "studies/{study}/data/trial.csv",
        session = "studies/{study}/data/session.csv",
    log:
        "studies/{study}/data/pull.log",
    shell:
        "uv run python {input.script} 2>&1 | tee {log}"


rule fit_brms:
    """R-side sidecar fits (brms, lme4, etc.). Output rds is gitignored;
    re-fit by deleting it (or relying on brms's own file_refit logic)."""
    input:
        data   = "studies/{study}/data/trial.csv",
        script = "analyses/{study}/fit_{tool}.R",
    output:
        fit = "analyses/{study}/_cache/{tool}_main_effect.rds",
    log:
        "analyses/{study}/fit_{tool}.log",
    threads: 4
    resources:
        mem_mb          = 16000,
        runtime         = 480,        # minutes; brms can take hours
        slurm_partition = "normal",
    shell:
        "Rscript {input.script} 2>&1 | tee {log}"


rule fit_py:
    """Python-side generative-model fits. Output parquet is committed
    (typically small + reproducible from a seed)."""
    input:
        data   = "studies/{study}/data/trial.csv",
        script = "analyses/{study}/fit_{model}.py",
    output:
        fit = "studies/{study}/fits/{model}.parquet",
    log:
        "analyses/{study}/fit_{model}.log",
    threads: 4
    resources:
        mem_mb          = 8000,
        runtime         = 240,
        slurm_partition = "normal",
    shell:
        "uv run python {input.script} 2>&1 | tee {log}"


rule render_book:
    input:
        chapters = expand("analyses/{study}/{study}.qmd", study=STUDIES),
        data     = expand("studies/{study}/data/trial.csv", study=STUDIES),
    output:
        directory("analyses/_book/"),
    shell:
        "cd analyses && uv run quarto render"
