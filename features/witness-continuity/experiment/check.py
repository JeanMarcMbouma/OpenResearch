"""Replay the Phase 27 experiments and the unchanged Phase 26 comparison."""
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
old = here.parents[1] / "distributed-lab" / "experiment"
for directory, program, record in (
        (here, "model.py", "model.txt"),
        (here, "rolling.py", "rolling.txt"),
        (here, "seven.py", "seven.txt"),
        (here, "verify.py", "results.txt"),
        (old, "run.py", "results.txt")):
    result = subprocess.run([sys.executable, "-B", program], cwd=directory, check=True,
                            stdout=subprocess.PIPE, text=True, timeout=180)
    if result.stdout != (directory / record).read_text():
        raise SystemExit(f"Unexpected output in {program}\n{result.stdout}")
    print("MATCH", directory.parent.name, program, flush=True)
print("RESEARCH ONLY | no deployment approval")
