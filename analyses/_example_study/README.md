# _example_study analysis pipeline

## Order

1. Pull + tidy data:
   ```
   snakemake studies/_example_study/data/trial.csv
   ```
2. Render the chapter (fits run inline via brms's `file=` cache; first render is slow, subsequent renders load the rds):
   ```
   uv run quarto render _example_study.qmd
   ```
   Or render the whole book: `make render` from the project root.

For an expensive fit you'd rather run separately (e.g., on Sherlock), use the sidecar:

```
# locally
Rscript analyses/_example_study/fit_brms.R

# on Sherlock (via Snakemake — dispatches to SLURM with the rule's resources block)
make sync-up
ssh sherlock 'cd ~/projects/<project> && snakemake analyses/_example_study/_cache/brms_main_effect.rds --executor slurm'
make sync-down REMOTE=sherlock:~/projects/<project>/analyses/_example_study/_cache/ LOCAL=analyses/_example_study/_cache/
```

The chapter's brms chunk uses the same cache path, so after the sidecar fit completes, re-rendering the chapter loads the rds (no re-fit).

## Dependencies

- `shared/lib/theme.R` — ggplot theme + palette (sourced in the chapter setup chunk)
- `here::here()` — for project-relative paths in R
- R packages: `tidyverse`, `brms`, `here`, `RcppTOML`, `arrow` (the last for reading parquet generative-model fits if any). All pinned in `renv.lock`.
- `studies/_example_study/data/trial.csv` — tidy behavioral data
- (optional) `studies/_example_study/fits/<model>.parquet` — generative-model predictions, if any
