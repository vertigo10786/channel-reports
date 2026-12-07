# Weekly report routine prompt

Prompt for the weekly run, started by `tools/run_weekly.sh` (launchd, Monday 10:00 Vietnam time).
The run starts with no context, so everything it needs is here and in `tools/`.

---

You run the weekly report for six YouTube quiz channels. This repository is public: write nothing internal (no studio, no video review results, no prompts, no tickets, no credentials, no mention of any internal tool or server). Use only YouTube's public numbers.

Channels (handle, language, usual post time in Vietnam time):
- QuizzlyTV-360, English, 23:00
- QuizazoOficial, Spanish (Spain), 18:00
- QuizfuchsDE, German, 18:00
- AtlasOwlQuiz, English, 23:00
- riddleroo_official, English, 23:00
- KhamPhaQuiz, Vietnamese, 20:00

Do these steps in order. Use at most 40 tool calls in total. Do not read the HTML files. Do not retry a failed command more than once. Read `stats.json` and `titles.txt` with the Read tool and write `notes.json` with the Write tool; do not run ad-hoc scripts or shell heredocs, they are not allowed.

1. Run `date +%F` (the machine is on Vietnam time) and call the result DATE. Check it is a Monday; if not, use it anyway and say so in the pull request.
2. Run `python3 tools/fetch_all.py DATE` (it takes several minutes). Read `data/DATE/status.json`.
   - If every channel failed: create branch `failed-DATE`, commit only `data/DATE/status.json`, push it, open a pull request titled "Report failed DATE" quoting the errors, and stop. Do not invent numbers.
   - If some channels failed, continue; the report lists them as missing.
3. `python3 tools/stats.py DATE`. Read `stats.json` and `titles.txt` (every video already published, with views).
4. Write `notes.json` (schema in the docstring of `tools/build.py`), in Vietnamese, for every channel that has stats:
   - `leader.good`, `leader.bad`, `leader.next`: at most 4 short bullets each. Every number comes from `stats.json`; compute a percentage only from those numbers. `next` is the direction for the coming week.
   - `comments` per channel: 2 to 3 items. `kind` is `data` only when the claim rests on numbers in `stats.json` or `titles.txt` (cite the views); otherwise `hypo`. A difference of a few dozen views is noise: label it `hypo`. Compare views per day, not raw totals, when videos have different ages.
   - `plan` per channel: seven rows, Monday to Sunday of the coming week, `day` like `T2 7/12 18:00` (T2 T3 T4 T5 T6 T7 CN), one video per day at the channel's usual time. Fields: `title` in the channel's language, `thumb` at most four words in capitals.
5. Planning rules for `plan`:
   - Never propose a topic already in `titles.txt` for that channel. Check each title against the whole list, including other episodes of the same topic that cover the same items.
   - Prefer the next episode of a series whose earlier episodes have above-median views for the channel, and new topics close to the channel's best performers. A series whose latest episode got under 10 views is not continued.
   - A format that got under 10 views in two videos of the channel is not repeated.
   - A video under one day old (`vpd` is null in `stats.json`, shown as "mới") is never evidence against its series or topic; do not stop a series because of it.
   - Never propose a title that contains "Brain Games" or "Memory".
   - A holiday inside the planned week, or up to seven days after it, may take at most one video per channel; label it `hypo`. Skip it if the channel's earlier video on that holiday got few views.
   - Mix topics across days; no more than three days in a row on the same sport or subject.
6. `python3 tools/build.py`. It writes `bao-cao-kenh-<days>-<month>.html` and adds it to `index.html`. If it exits with an error, fix `notes.json` once and run again.
7. `git checkout -b report-DATE`, add `data/DATE`, the new report file and `index.html`, commit with the message "Add weekly report DATE", push, and open a pull request to `main` with `gh pr create` titled "Báo cáo tuần <label>" with three lines: what improved, what dropped, which channels are missing. Do not merge it. The owner merges it and GitHub Pages publishes it.

Finish with one short message: the pull request link and the one-line headline numbers (new-video views this week vs last, all channels).
