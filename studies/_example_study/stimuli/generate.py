"""Stimulus generator for _example_study.

One-shot script. Produces stimulus files into studies/_example_study/stimuli/files/
and a stimulus-metadata CSV. Frozen after the study launches — to regenerate
stimuli for a new iteration, create a new study folder.

Usage:
    uv run python studies/_example_study/stimuli/generate.py
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from lib.paths import study_stimuli

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)


def main(seed: int = 42, n_stimuli: int = 32) -> None:
    rng = np.random.default_rng(seed)
    out_dir = study_stimuli("_example_study") / "files"
    out_dir.mkdir(parents=True, exist_ok=True)

    metadata = []
    for i in range(n_stimuli):
        condition = "cond_a" if i % 2 == 0 else "cond_b"
        difficulty = float(rng.uniform(0.1, 0.9))
        metadata.append({
            "stim_id": f"stim_{i:03d}",
            "condition": condition,
            "difficulty": difficulty,
        })
        # Replace this placeholder with real stimulus generation (image
        # rendering, audio synthesis, etc.).
        (out_dir / f"stim_{i:03d}.txt").write_text(
            f"stimulus {i} | condition={condition} | difficulty={difficulty:.3f}\n"
        )

    metadata_df = pd.DataFrame(metadata)
    metadata_df.to_csv(study_stimuli("_example_study") / "metadata.csv", index=False)
    log.info("Wrote %d stimuli to %s", n_stimuli, out_dir)


if __name__ == "__main__":
    main()
