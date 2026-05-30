"""Sherlock cluster helpers — rsync sync and Snakemake submission.

Job submission itself is handled by Snakemake (`snakemake --executor slurm`).
This module is the rsync layer that gets code/inputs up and pulls
fits/results down. Plus convenience wrappers around `squeue` and `seff`.

CLI usage (via fire):
    python -m lib.cluster sync_up
    python -m lib.cluster sync_down studies/_example_study/fits/
    python -m lib.cluster run_snakemake
    python -m lib.cluster queue
    python -m lib.cluster seff 12345

Configure in your ~/.ssh/config (see notes/sherlock.md):
    Host sherlock
      HostName login.sherlock.stanford.edu
      User <your-sunet-id>
      ControlMaster auto
      ControlPath ~/.ssh/cm-%r@%h:%p
      ControlPersist 8h
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import fire

from lib.paths import PROJECT_ROOT

SHERLOCK_HOST = "sherlock"  # alias in ~/.ssh/config
REMOTE_ROOT_DEFAULT = "~/projects/project_template/"  # update per project


def sync_up(remote_root: str = REMOTE_ROOT_DEFAULT) -> None:
    """Push the local project to Sherlock, excluding caches/outputs."""
    subprocess.run(
        [
            "rsync", "-avz",
            "--exclude=.git/",
            "--exclude=.venv/",
            "--exclude=__pycache__/",
            "--exclude=.pytest_cache/",
            "--exclude=analyses/_book/",
            "--exclude=analyses/_freeze/",
            "--exclude=**/_cache/",
            f"{PROJECT_ROOT}/",
            f"{SHERLOCK_HOST}:{remote_root}",
        ],
        check=True,
    )


def sync_down(remote_path: str, local_path: str = ".") -> None:
    """Pull a path from Sherlock back to local."""
    subprocess.run(
        ["rsync", "-avz", f"{SHERLOCK_HOST}:{remote_path}", str(local_path)],
        check=True,
    )


def run_snakemake(target: str = "all", remote_root: str = REMOTE_ROOT_DEFAULT, jobs: int = 100) -> None:
    """SSH to Sherlock and run snakemake with the SLURM executor."""
    subprocess.run(
        [
            "ssh", SHERLOCK_HOST,
            f"cd {remote_root} && uv run snakemake --executor slurm --jobs {jobs} {target}",
        ],
        check=True,
    )


def queue() -> None:
    """Print your current Sherlock queue."""
    out = subprocess.run(
        ["ssh", SHERLOCK_HOST, "squeue -u $USER"],
        capture_output=True, text=True, check=True,
    )
    print(out.stdout)


def seff(jobid: str) -> None:
    """Report a completed job's CPU/memory efficiency."""
    out = subprocess.run(
        ["ssh", SHERLOCK_HOST, f"seff {jobid}"],
        capture_output=True, text=True, check=True,
    )
    print(out.stdout)


if __name__ == "__main__":
    fire.Fire({
        "sync_up": sync_up,
        "sync_down": sync_down,
        "run_snakemake": run_snakemake,
        "queue": queue,
        "seff": seff,
    })
