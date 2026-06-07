from pathlib import Path
import runpy

TARGET = Path(__file__).resolve().parents[2] / "tools" / "loc_agent" / "swebench_verified" / "normalize_predictions.py"
runpy.run_path(str(TARGET), run_name="__main__")
