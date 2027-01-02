"""Local reproducibility check. Never a deployment approval or an evidence signature."""
import argparse
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SCHEDULES = [
    ("delivery.py", "delivery.txt"),
    ("joined.py", "joined.txt"),
    ("routes.py", "routes.txt"),
    ("verify.py", "results.txt"),
]


def run():
    for script, expected in SCHEDULES:
        result = subprocess.run([sys.executable, "-B", script], cwd=HERE, capture_output=True,
                                timeout=120, check=True)
        if result.stderr or result.stdout != (HERE / expected).read_bytes():
            raise RuntimeError(f"Review changed results for {script}")
        print(f"MATCH {script} -> {expected}")
    print("RESEARCH ONLY | U01-U10 unresolved | deployment evidence absent")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-release", action="store_true",
                        help="Return exit code 2 even after matching research tests")
    args = parser.parse_args()
    run()
    if args.check_release:
        sys.exit(2)
