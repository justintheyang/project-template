"""Pull raw data from OSF and produce tidy CSVs for _example_study.

This is the canonical example of a per-study data pull. The approach:

  1. Download every file from the study's OSF DataPipe component into a
     gitignored _raw/ cache.
  2. Load all of them into one DataFrame.
  3. Filter on metadata columns (recorded by the experiment), NOT on
     filenames.
  4. Apply per-study tidying (column selection, derived metrics).
  5. Write tidy CSVs at trial/session grain.
  6. Quality checks. Crash loudly if the data is wrong (use `raise`,
     not `assert` — assertions are stripped under `python -O`).

Usage:
    uv run python studies/_example_study/data/pull.py

Or via Snakemake (preferred):
    snakemake studies/_example_study/data/trial.csv
"""

from __future__ import annotations

import logging

import pandas as pd

from lib.osf_data_handler import OSFHandler
from lib.jspsych import load_all, expand_response_json
from lib.paths import study_data, study_config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger(__name__)


def main() -> None:
    cfg = study_config("_example_study")
    data_dir = study_data("_example_study")
    raw_dir = data_dir / "_raw"

    # 1. Pull every file from the DataPipe component.
    if cfg["osf_component_id"] == "FILL_ME_IN":
        raise ValueError(
            "osf_component_id is still the placeholder 'FILL_ME_IN'. "
            "Edit studies/_example_study/study.toml before running pull.py."
        )
    log.info("Downloading from OSF component %s ...", cfg["osf_component_id"])
    handler = OSFHandler(cfg["osf_component_id"])
    files = handler.download_all(raw_dir)
    log.info("Downloaded %d files", len(files))

    # 2. Load all of them into one DataFrame.
    df = load_all(raw_dir)
    log.info("Loaded %d raw rows", len(df))
    if df.empty:
        raise RuntimeError(
            f"No usable data found in {raw_dir}. Check the OSF component, "
            f"the iteration/completion_code filters, and that participants "
            f"have actually submitted via DataPipe."
        )

    # 3. Filter on metadata columns (NEVER on filenames).
    if "iteration" in df.columns:
        df = df[df.iteration == cfg["iteration"]]
        log.info("After iteration=%s filter: %d rows", cfg["iteration"], len(df))
    if "completion_code" in df.columns:
        df = df[df.completion_code == cfg["completion_code"]]
        log.info("After completion_code filter: %d rows", len(df))

    # 4. Per-study shaping.
    #    - Keep only experimental trials (not survey/instruction trials).
    #    - Project to canonical columns.
    if "trial_type" not in df.columns:
        raise RuntimeError(
            "Loaded data has no `trial_type` column. The jsPsych experiment "
            "didn't stamp trials, or the filters above removed every row."
        )
    trials = df[df.trial_type == "experimental"].copy()
    # Example derivation: RT in seconds.
    if "rt" in trials.columns:
        trials["rt_sec"] = trials.rt / 1000.0

    trial_cols = [c for c in ["subject_id", "trial_index", "rt", "rt_sec", "response", "condition"] if c in trials.columns]
    trial_csv = trials[trial_cols].reset_index(drop=True)

    # Session-level aggregate (only if we have subject_id and at least one trial).
    if "subject_id" in trials.columns and not trials.empty:
        session = (
            trials.groupby("subject_id", as_index=False)
            .agg(n_trials=("trial_index", "count"), median_rt=("rt", "median"))
        )
    else:
        session = pd.DataFrame(columns=["subject_id", "n_trials", "median_rt"])

    # 5. Write tidy outputs.
    data_dir.mkdir(parents=True, exist_ok=True)
    trial_csv.to_csv(data_dir / "trial.csv", index=False)
    session.to_csv(data_dir / "session.csv", index=False)
    log.info("Wrote trial.csv (%d rows) and session.csv (%d rows)",
             len(trial_csv), len(session))

    # 6. Quality checks — raise (not assert) so they aren't stripped under -O.
    #    Loosened to a warning during collection: bump to ValueError when the
    #    study is locked.
    if "subject_id" in trial_csv.columns:
        n_subjects = trial_csv.subject_id.nunique()
        if n_subjects < cfg["target_n"]:
            log.warning(
                "Only %d unique subjects; target_n in study.toml is %d. "
                "Acceptable mid-collection; before publication, this should match.",
                n_subjects, cfg["target_n"],
            )
    log.info("All quality checks passed.")


if __name__ == "__main__":
    main()
