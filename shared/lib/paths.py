"""Canonical project paths.

Resolves PROJECT_ROOT by walking upward from this file until it finds a
directory containing pyproject.toml. Every other constant derives from it.
No hand-counted parents[N], no relative paths, no os.cwd() assumptions.

Usage:
    from lib.paths import PROJECT_ROOT, STUDIES, study, study_data, study_config
"""

from __future__ import annotations

import tomllib
from pathlib import Path


def _find_project_root() -> Path:
    """Walk upward from this file looking for pyproject.toml as the anchor."""
    p = Path(__file__).resolve()
    while p != p.parent:
        if (p / "pyproject.toml").exists():
            return p
        p = p.parent
    raise RuntimeError(
        "Could not find project root (no pyproject.toml found by walking up "
        f"from {Path(__file__).resolve()})"
    )


PROJECT_ROOT: Path = _find_project_root()

# Canonical top-level subdirs.
SHARED: Path = PROJECT_ROOT / "shared"
STUDIES: Path = PROJECT_ROOT / "studies"
ANALYSES: Path = PROJECT_ROOT / "analyses"
FIGURES: Path = PROJECT_ROOT / "figures"
PAPERS: Path = PROJECT_ROOT / "papers"
WRITEUPS: Path = PROJECT_ROOT / "writeups"
PRESENTATIONS: Path = PROJECT_ROOT / "presentations"
NOTES: Path = PROJECT_ROOT / "notes"


def study(slug: str) -> Path:
    """Path to a study's root folder: STUDIES / slug."""
    return STUDIES / slug


def study_data(slug: str) -> Path:
    """Path to a study's data folder: STUDIES / slug / 'data'."""
    return STUDIES / slug / "data"


def study_fits(slug: str) -> Path:
    """Path to a study's fits folder: STUDIES / slug / 'fits'."""
    return STUDIES / slug / "fits"


def study_stimuli(slug: str) -> Path:
    """Path to a study's stimuli folder: STUDIES / slug / 'stimuli'."""
    return STUDIES / slug / "stimuli"


def study_config(slug: str) -> dict:
    """Load a study's `study.toml` as a dict.

    Top-level keys map to their TOML values; nested tables (e.g.
    `[condition_labels]`) map to nested dicts.

    Usage:
        cfg = study_config("_example_study")
        component = cfg["osf_component_id"]
        labels = cfg["condition_labels"]    # nested dict
    """
    with open(STUDIES / slug / "study.toml", "rb") as f:
        return tomllib.load(f)
