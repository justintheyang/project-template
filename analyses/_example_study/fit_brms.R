# Example heavy brms fit for _example_study.
#
# Use this pattern (sidecar .R script) when a fit is expensive enough that
# you want to run it outside the chapter — either to dispatch to Sherlock,
# or to avoid re-fitting on every local Quarto preview. For fits that
# complete in a few minutes, putting the brm() call directly in the chapter
# with `file=` caching is simpler.
#
# Usage:
#   Rscript analyses/_example_study/fit_brms.R          # local full fit
#   snakemake analyses/_example_study/_cache/brms_main_effect.rds  # via the pipeline
#
# Output:
#   analyses/_example_study/_cache/brms_main_effect.rds   (gitignored)

suppressPackageStartupMessages({
  library(brms)
  library(tidyverse)
  library(here)
})

trials_path <- here("studies/_example_study/data/trial.csv")
if (!file.exists(trials_path)) {
  stop(
    "trial.csv not found at ", trials_path, "\n",
    "Run `snakemake studies/_example_study/data/trial.csv` first."
  )
}
trials <- read_csv(trials_path, show_col_types = FALSE)
message(sprintf("Loaded %d trials from %s", nrow(trials), trials_path))

cache_dir <- here("analyses/_example_study/_cache")
dir.create(cache_dir, recursive = TRUE, showWarnings = FALSE)

# brms's `file=` (without .rds extension) saves the fit and reloads on next
# call. `file_refit = "on_change"` re-fits when the formula or data changes.
fit <- brm(
  rt ~ condition + (1 | subject_id),
  data        = trials,
  cores       = 4,
  chains      = 4,
  file        = file.path(cache_dir, "brms_main_effect"),
  file_refit  = "on_change"
)

message(sprintf("Wrote %s.rds", file.path(cache_dir, "brms_main_effect")))
