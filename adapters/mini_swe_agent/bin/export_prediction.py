from pathlib import Path
import json
import os
import subprocess


BENCH = Path(os.environ.get("BENCH_HOME", Path.home() / "bench")).expanduser().resolve()
INSTANCE_ID = "astropy__astropy-12907"
REPO_DIR = BENCH / "datasets" / "cache" / "repos" / "repos" / "astropy"
OUT = (
    BENCH
    / "evals"
    / "swebench_verified"
    / "my_agent"
    / "manual"
    / "manual-astropy-12907"
    / "predictions.jsonl"
)


diff = subprocess.check_output(
    ["git", "diff"],
    cwd=REPO_DIR,
    text=True,
)

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(
    json.dumps(
        {
            "instance_id": INSTANCE_ID,
            "model_name_or_path": "my-agent",
            "model_patch": diff,
        }
    )
    + "\n"
)

print(f"wrote: {OUT}")
print(f"patch chars: {len(diff)}")
