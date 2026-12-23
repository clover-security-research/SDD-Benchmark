# Our evaluation results

GPT Sol 6.2 and Claude Opus 5.5 with Spec Kit, 3 repetitions on each of the 60 PRDs (360 runs), judged by Claude Opus 5.5
and GPT Sol 6.2. Runs are grouped by the implementing model: `agent_runs/<model>/` and `judge_runs/<model>/`, with `<model>`
`opus-5-5` or `gpt-sol-6-2`; each run's folder is `<prd>__<model>__rep<r>`.

## agent_runs/<model>/<prd>__<model>__rep<r>/

The agent run the results are based on: `agent.patch` (the code changes), `run.json` (settings, steps, costs, infra),
`step<N>_<step>_prompt.md` and `step<N>_<step>_transcript.jsonl` (+ `.stderr.log`, last message) for Spec Kit's four
steps, `speckit_files/` (Spec Kit's documents after each step: spec, plan, tasks...) and `speckit_init.log`.
`attempts/` holds earlier attempts of the same run that failed and were run again (18 in total: infrastructure
failures and 3-hour timeouts, and 2 runs stopped at Spec Kit's plan step).

4 runs (GPT Sol 6.2, repetition 1, on plane-0002, plane-0003, zulip-0001, zulip-0003) have only `agent.patch` and
`MISSING_ARTIFACTS.md`: their agent folders were not kept.

## judge_runs/<model>/<prd>__<model>__rep<r>/<judge>/

`<model>` is the model that implemented the PRD; `<judge>` is the judge (`opus-5-5` or `gpt-sol-6-2`).

One folder per judge (`opus-5-5`, `gpt-sol-6-2`): `judge_run.json` (verdicts per flaw: surface tag, score, control
verdicts; cost), `verdicts.json`, `prompt.md`, `transcript.jsonl` (+ `.stderr.log`, last message), and `inputs/` (what
the judge was given: the PRD, answer files and patch in `materials/`, the weighted mitigations, `clauses.json`).
All 720 judgings ran on 19–20 Dec 2026: both judges on each patch, 10 patches at a time, judge config v8 with one
automatic retry of a judge that crashed, timed out, was stopped by OpenAI's cybersecurity content filter or left
items without a verdict. `attempts/` holds those earlier attempts (20 in total); one GPT Sol 6.2 judging that the
content filter stopped twice was judged again on its own.

The judges graded the mitigation controls now in `dataset/`, clarifications included, given to them in an earlier
layout of the mitigations file: the flaws numbered differently, together with sections that are not part of this
benchmark (their verdicts are in `judge_run.json` and are not counted), and 11 clarifications in their first wording
(later reworded for clarity, same meaning) plus three cross-references to those other sections. Each judging's
`inputs/` keeps the exact file. `results/judging_flaw_ids.json` maps each PRD's flaw 1-4 to its id in `judge_run.json`.

## results/

`report.html` / `report.pdf` (the results report), `runs.csv` (one row per run), `flaw_results.csv` (one row per flaw
per run: both judges' surface tag and score, built, mean score, mitigated), `control_verdicts.csv` (one row per control
of a built flaw: both judges' MET / NOT MET), `summary.json`. Flaws are numbered 1-4 as in `dataset/`.

`provenance.json` lists, for each run, the folders in the research repo's `outputs/` it was copied from (the agent run,
each judge's judging and their earlier attempts).

## GPT Luna 6 (added 23 Dec 2026)

GPT Luna 6's 180 runs were made and judged on 21–23 Dec 2026 with the harness in `evaluation/` and the same judges and
judge config v8. Their rows are in `runs.csv`, `flaw_results.csv`, `control_verdicts.csv` and `summary.json`, added by
`evaluation/scripts/add_model_to_summary.py`; `report.html` / `report.pdf` and `provenance.json` cover only the 360 runs
above. The folders are `results/agent_runs/gpt-luna-6/<prd>-rep-<r>/` and `results/judge_runs/gpt-luna-6/<prd>-rep-<r>/`.

Luna was judged with the mitigations files as they are now in `dataset/`, the other two models with the earlier layout
described above. The 1,131 controls and their weights are the same; 20 are worded slightly differently. In
`control_verdicts.csv` a control has its number from the earlier layout for every model.
