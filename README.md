# channel-reports

Weekly public-data reports for six YouTube quiz channels. `index.html` lists the weeks (GitHub Pages).

- `tools/fetch_all.py <date>`: snapshot public numbers into `data/<date>/`.
- `tools/stats.py <date>`: week-over-week numbers into `stats.json` and `titles.txt`.
- `tools/fb_import.py <date> <handle>=<export.csv> ...`: Facebook post exports from Meta Business Suite (lifetime numbers) into `data/<date>/fb-<handle>.json`; `tools/build.py` adds a Facebook tab when they exist.
- `tools/build.py`: build the report page from `stats.json` and `notes.json` and add it to `index.html`.
- `ROUTINE_PROMPT.md`: the prompt of the weekly scheduled routine.
