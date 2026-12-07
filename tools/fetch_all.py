"""Snapshot the public numbers of the six channels into data/<date>/<handle>.json.

Usage: python3 tools/fetch_all.py <YYYY-MM-DD>
Writes data/<date>/status.json with "ok" or the error for each channel, so a
failed channel is reported instead of guessed. Exit 1 only when every channel failed.
"""
import json
import pathlib
import subprocess
import sys

HANDLES = ["QuizzlyTV-360", "QuizazoOficial", "QuizfuchsDE", "AtlasOwlQuiz", "riddleroo_official", "KhamPhaQuiz"]
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent


def fetch(handle, out):
    """'ok', or the last stderr line when the snapshot failed."""
    cmd = [sys.executable, "-I", str(HERE / "fetch.py"), f"https://www.youtube.com/@{handle}", str(out)]
    try:
        run = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=2400)
    except subprocess.TimeoutExpired:
        return "timed out after 2400s"
    if run.returncode == 0 and out.exists():
        return "ok"
    lines = (run.stderr or run.stdout).strip().splitlines()
    return lines[-1][:300] if lines else f"exit {run.returncode}"


def main(date):
    folder = ROOT / "data" / date
    folder.mkdir(parents=True, exist_ok=True)
    status = {h: fetch(h, folder / f"{h}.json") for h in HANDLES}
    (folder / "status.json").write_text(json.dumps(status, indent=1, ensure_ascii=False))
    for handle, result in status.items():
        print(f"{handle}: {result}")
    return 0 if any(v == "ok" for v in status.values()) else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
