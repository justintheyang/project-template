# sherlock notes

how to run this project on stanford's sherlock cluster. read before submitting any cluster work.

## One-time setup

### ssh config

add to `~/.ssh/config`:

```
Host sherlock
  HostName login.sherlock.stanford.edu
  User <your-sunet-id>
  ControlMaster auto
  ControlPath ~/.ssh/cm-%r@%h:%p
  ControlPersist 8h
```

`ControlMaster` reuses the ssh connection across calls, so you get one duo 2fa prompt per 8-hour session instead of one per command. biggest quality-of-life improvement available.

### uv on sherlock

per [sherlock's uv docs](https://www.sherlock.stanford.edu/docs/software/using/python/#using-uv):

```bash
# install uv (one-time)
curl -LsSf https://astral.sh/uv/install.sh | sh

# add to .bashrc (one-time)
cat >> ~/.bashrc <<'EOF'

# uv
export PATH=$HOME/.local/bin:$PATH
export UV_CACHE_DIR=$SCRATCH/uv-cache
EOF
source ~/.bashrc

# install python (one-time per python version) — uv-managed, gives you the latest 3.12.x
uv python install 3.12
```

no conda. uv handles python and packages; sherlock's python modules aren't needed.

### snakemake on sherlock (one-time)

snakemake pulls in C-extension deps (notably `greenlet` via `sqlalchemy`/`sqlmodel`) that don't ship wheels for sherlock's centos. you need a modern gcc to build them. the system gcc is 4.8.5 — too old.

heavy source builds (numpy, pandas, greenlet) are slow on the shared login node. **do this on a compute node**:

```bash
# grab an interactive dev session with 4 cores
sh_dev -c 4

# load gcc that can build greenlet (and friends)
module load gcc/14.2.0

# install snakemake + slurm executor as a uv tool
export MAKEFLAGS="-j4"     # parallel build
uv tool install snakemake --with snakemake-executor-plugin-slurm

# verify
snakemake --version          # should report 9.x
snakemake --executor slurm --help | head -5
```

the first install takes ~10 min because numpy/pandas/greenlet all build from source. subsequent project setups reuse the uv cache in `$SCRATCH/uv-cache`, so they're much faster.

### per-project setup

```bash
# clone the project into ~/projects/<project> (or rsync via `make sync-up` from local)
cd ~/projects/<project>

# venv in $SCRATCH (avoids $HOME 15GB quota; uv caches are also on scratch)
module load gcc/14.2.0        # required if any C-extension wheels need building
uv venv $SCRATCH/venvs/<project> --python 3.12
source $SCRATCH/venvs/<project>/bin/activate
uv sync --extra dev
uv pip install -e .
```

### R on sherlock (one-time)

R analyses use renv for environment management — parallel to uv on the python side.

```bash
# tell R to install packages to $SCRATCH (avoids the 15GB $HOME quota; brms +
# tidyverse easily exceeds it).
echo "R_LIBS=$SCRATCH/R_libs" >> ~/.Renviron
mkdir -p $SCRATCH/R_libs

# load r module (check `ml spider R` for the latest available — 4.4.2 at last check)
ml R/4.4.2
```

### r project deps (per project, one-time)

renv compiles brms + stan, which is slow on the login node. **do this on a compute node**:

```bash
sh_dev -c 4
ml R/4.4.2 gcc/14.2.0   # gcc only needed if a package fails compilation
cd ~/projects/<project>
Rscript -e 'install.packages("renv", repos = "https://cloud.r-project.org"); renv::restore()'
```

renv reads `renv.lock`, installs every pinned package to `$SCRATCH/R_libs`. brms install takes ~10-15 minutes the first time (stan compiles); subsequent restores reuse the cache and are much faster.

## Day-to-day workflow

```bash
# push local changes to sherlock
make sync-up

# run the pipeline
ssh sherlock 'cd ~/projects/<project> && source $SCRATCH/venvs/<project>/bin/activate && snakemake --executor slurm --jobs 100'

# pull outputs back
make sync-down
```

for interactive work on a compute node:

```bash
ssh sherlock
sh_dev -c 4                                    # or: srun --pty --partition=normal --mem=8G --time=01:00:00 bash
```

## Iteration discipline

- `--smoke` first
	+ every `analyses/<study>/fit_*.py` accepts `--smoke` to run on a 10-trial subset
	+ iterate locally with `--smoke` before paying cluster time
- `seff` after every job
	+ `python -m lib.cluster seff <jobid>` shows cpu/memory efficiency
	+ use the numbers to right-size the next rule's `resources:` block in the Snakefile
- match `OMP_NUM_THREADS` to allocated cores
	+ snakemake's slurm executor exports `SLURM_CPUS_PER_TASK`
	+ set `OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK` (and `MKL_NUM_THREADS=...`) to prevent numpy/mkl over-threading on shared nodes

## When things go wrong

- `error: command '/usr/bin/c++' failed with exit code 1` when installing python or R packages
	+ system gcc is 4.8.5 (too old). `module load gcc/14.2.0` before installing. R packages usually compile fine without this (R modules bundle a compatible gcc), but load it if a package errors out.
- `Error: package 'X' is not available` when running `renv::restore()`
	+ check `ml spider R` — the R module version may not match `renv.lock`'s pinned R version closely enough. Sherlock's modules lag CRAN; sometimes you need `renv::restore(prompt = FALSE)` or a manual `renv::install("X")` to recover.
- install hangs on `Building numpy==... Building pandas==...` on the login node
	+ heavy source builds (no wheels for sherlock's glibc). run on a compute node via `sh_dev -c 4` for parallel compile.
- `sbatch: error: invalid resource ...`
	+ check the snakemake rule's `resources:` block. sbatch passes them through; partitions reject what they don't support.
- `Module 'numpy' not found` inside a job
	+ the venv didn't activate. either source it explicitly in the rule's shell, or set `uv run` as the prefix.
- job killed for oom
	+ bump `mem_mb` in the rule. the previous `seff` output tells you how much you actually used.
- job hit walltime
	+ bump `runtime` (in minutes) in the rule.

## Things you can't avoid

- the first duo 2fa prompt per 8-hour ssh session
- sherlock filesystem latencies, especially on `$HOME` — put long-running outputs on `$SCRATCH`
- the initial ~10-minute compile of numpy/pandas/greenlet on first setup (centos manylinux wheels don't match sherlock's glibc; uv cache mitigates subsequent installs)

## References

- [sherlock docs](https://www.sherlock.stanford.edu/docs/)
- [connection setup](https://www.sherlock.stanford.edu/docs/advanced-topics/connection/)
- [uv on sherlock](https://www.sherlock.stanford.edu/docs/software/using/python/#using-uv)
- [R on sherlock](https://www.sherlock.stanford.edu/docs/software/using/R/) — modules, user-local libraries, parallel/MPI/GPU R
- [sh_dev](https://www.sherlock.stanford.edu/docs/user-guide/running-jobs/#interactive-jobs) — interactive compute-node sessions
