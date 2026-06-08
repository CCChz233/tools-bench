from __future__ import annotations

import os
from pathlib import Path

from .paths import agent_home, bench_home


def load_secrets() -> None:
    """Load API secrets and endpoints. Tunables belong in profiles, not here."""
    for name in ("secrets.env", ".env"):
        path = agent_home() / "config" / name
        if not path.exists():
            continue
        for line in path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[len("export ") :]
            if "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip("'\"")
            if key:
                os.environ[key] = value


def setup_hf_cache() -> None:
    home = bench_home()
    hf_home = Path(os.environ.get("HF_HOME", home / "datasets" / "benchmarks" / "cache" / "hf"))
    os.environ.setdefault("HF_HOME", str(hf_home))
    os.environ.setdefault("HF_DATASETS_CACHE", str(hf_home / "datasets"))
    os.environ.setdefault("HUGGINGFACE_HUB_CACHE", str(hf_home / "hub"))
