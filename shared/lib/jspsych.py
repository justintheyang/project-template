"""Raw jsPsych output parsing primitives.

jsPsych can emit two formats:
  - JSON array: `[{...}, {...}]` — a single JSON document with one trial per element
  - JSON Lines: one trial per line, each line a self-contained JSON object

This module exposes:
  - load_raw(path): parse one file (auto-detects format)
  - load_all(dir): concatenate every JSON/JSONL file in a directory into one DataFrame
  - expand_response_json(df, col): flatten nested JSON responses (e.g., from surveys)
"""

from __future__ import annotations

import io
import json
import warnings
from pathlib import Path

import pandas as pd


def load_raw(json_path: Path) -> pd.DataFrame:
    """Load one participant's jsPsych output into a long DataFrame.

    Handles both JSON array (`[{...}, {...}]`) and JSON Lines formats.

    Raises:
        FileNotFoundError: if json_path does not exist.
        ValueError: if the file contents are not valid JSON / JSONL.

    Warns:
        UserWarning: if the file is empty (returns an empty DataFrame).
    """
    json_path = Path(json_path)
    if not json_path.exists():
        raise FileNotFoundError(json_path)
    text = json_path.read_text()
    if not text.strip():
        warnings.warn(f"Empty file: {json_path}", UserWarning)
        return pd.DataFrame()
    try:
        if text.lstrip().startswith("["):
            return pd.DataFrame(json.loads(text))
        return pd.read_json(io.StringIO(text), lines=True)
    except (json.JSONDecodeError, ValueError) as e:
        raise ValueError(f"Invalid JSON in {json_path}: {e}") from e


def load_all(raw_dir: Path) -> pd.DataFrame:
    """Concatenate every .json and .jsonl file in `raw_dir` into one DataFrame.

    Adds a `source_file` column with the originating file's name. Returns an
    empty DataFrame if the directory has no matching files (or only empty ones).
    """
    raw_dir = Path(raw_dir)
    paths = sorted([*raw_dir.glob("*.json"), *raw_dir.glob("*.jsonl")])
    frames: list[pd.DataFrame] = []
    for p in paths:
        df = load_raw(p)
        if df.empty:
            continue
        df = df.copy()
        df["source_file"] = p.name
        frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def expand_response_json(df: pd.DataFrame, col: str = "response") -> pd.DataFrame:
    """Flatten nested JSON responses (typical of jsPsych survey trials) into columns.

    Handles both string-encoded JSON (`response='{"q1":"a"}'`) and already-parsed
    dicts (`response={'q1': 'a'}`) — the latter arises when load_raw reads a
    JSON-array file and pandas already deserialised the nested object.

    Rows whose `col` value is neither a JSON string nor a dict get an empty
    expansion (NaN columns). The original `col` is dropped.
    """
    def _parse(x):
        if isinstance(x, str):
            try:
                return json.loads(x)
            except json.JSONDecodeError:
                return {}
        if isinstance(x, dict):
            return x
        return {}

    parsed = df[col].apply(_parse)
    expanded = pd.json_normalize(parsed)
    expanded.index = df.index
    return pd.concat([df.drop(columns=[col]), expanded], axis=1)
