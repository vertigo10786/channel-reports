# channel-reports

Weekly public-data reports for five YouTube quiz channels. `index.html` lists the weeks (GitHub Pages).

- `tools/fetch_all.py <date>`: snapshot public numbers into `data/<date>/`.
- `tools/stats.py <date>`: week-over-week numbers into `stats.json` and `titles.txt`.
- `tools/build.py`: build the report page from `stats.json` and `notes.json` and add it to `index.html`.
- `ROUTINE_PROMPT.md`: the prompt of the weekly scheduled routine.
