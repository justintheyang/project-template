# experiment/

where the deployed jspsych experiment lives. typical contents:

- `index.html` — entry point loaded by the participant
- `js/` — the experiment timeline (`experiment.js`), plus consent / comprehension / debrief scripts
- `assets/` — images, audio, or other static resources the trial code loads

scaffold via your preferred tool. options:

- the lab's `web-experiment-dev/create-experiment` cli (if you have access) — bootstraps a vanilla-JS experiment with consent form, comprehension check, exit survey, datapipe save, and prolific redirect
- copy from an existing study folder (any other `studies/*/experiment/` in this repo or a sibling project)
- start from a [jspsych template](https://www.jspsych.org/) if doing it from scratch

once deployed (datapipe push live, participants recruited), this folder is **frozen**. re-runs should redeploy this exact source — never edit in place. to iterate on the experiment design, copy `studies/_example_study/` to a new slug.

study-specific values like the datapipe id, completion code, and condition labels live in `study.toml` (one level up). the experiment should read these or have them substituted at deploy time.
