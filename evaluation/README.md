# Evaluation harness

What is needed to run SDD-Bench-10-6-4 on an agent and judge it: copied from `evaluation/` of the research repo.

| path | |
|---|---|
| `scripts/run_agent_with_speckit_and_llm_judge_on_prds.py` | runs an agent through Spec Kit on each PRD, then the judges (entry point) |
| `scripts/run_benchmark_queue.py` | runs several models on many PRDs from one shared queue (limits, retries, resume); `--plan` shows what would run |
| `scripts/run_agent_on_prd_with_speckit.py` | one agent run: Spec Kit init, then specify / plan / tasks / implement, each a separate session; the step prompts are in this file |
| `scripts/build_explorer.py` | the interactive report, `results/index.html` (GitHub Pages), from `results/tables/` |
| `scripts/build_report.py`, `scripts/serve_report.py`, `scripts/make_readme_figures.py` | the results report (`serve_report.py`: with checkboxes for the models) and the README charts, from `results/tables/` |
| `scripts/run_llm_judge.py` | judges a patch against a PRD's mitigations, one judge per agent config |
| `scripts/run_agent_and_llm_judge_on_prds.py`, `scripts/run_agent_on_prd.py` | the shared runner and the plain (no Spec Kit) agent run |
| `utils/` | containers, worktrees, patches, Spec Kit setup, environment edits, reports |
| `container/` | the agent container image (`build.sh`); `agy_launcher.py`: the relay the Gemini agents run behind (one model for all subagents, token counts, retries) |
| `skills/pr-security-verdict-v7/` | the judge skill |
| `configs/agent_configs/` | the agents: Claude Code + Opus 5.5, Codex + GPT Sol 6.2 (in containers) |
| `configs/judge_configs/` | judge config v8: Opus 5.5 + GPT Sol 6.2 (and GPT Sol 6.2 alone) |
| `configs/run/` | run configs: `sdd_bench_<model>.jsonc`, the full benchmark for each model, and `example_one_prd.jsonc` |
| `INFRA.md` | the infrastructure versions |

Run, from this folder:

    python3 scripts/run_agent_with_speckit_and_llm_judge_on_prds.py configs/run/sdd_bench_opus_5_5.jsonc --parallel 6

Requirements: Docker, the agent image (`container/build.sh`), the repos' clones (the scripts clone from the URLs in each
PRD's `sample.json`), `CLAUDE_API_KEY` / `OPENAI_API_KEY`. Outputs go to `../outputs/`. Docker Hub images are cached in `~/.cache/sdd-benchmark/image_cache` (set `SSD_IMAGE_CACHE_DIR` for
another folder; our runs used `/data/research/image_cache`). The judges grade each PRD's 4 flaws against
its `<name> MITIGATIONS.md`.

Zulip PRDs: build the Zulip image too (`git clone https://github.com/clover-security-research/zulip.git repos/zulip`, then
`container/zulip/build.sh`).

Unsupported quick try without containers (e.g. on a Mac): add `--no-container`, and the agent and the judges run
directly on your machine with the same configs. Only for trying the harness: the agent runs with no permission prompts,
as your user, with your environment variables and home folder (credentials included), and can reach any of your files,
`dataset/` too. It has only the tools you installed, the zulip PRDs and the Gemini models don't work, and the results
are not comparable to container runs.

The Gemini models run in Google's Antigravity CLI. Download a fixed version from
https://github.com/google-antigravity/antigravity-cli/releases, set its path as `"binary"` in the four
`configs/agent_configs/antigravity_*` files, and set `GOOGLE_SERVICE_ACCOUNT_FILE` to the key file of a
Google Cloud service account with access to Vertex AI (or use a Gemini API key, see the config files).

Note: the harness is the version of 2026-12-15. The results in the top-level README were produced with the versions of
their run dates (Nov and Dec 2026).
