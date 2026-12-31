# SDD-Benchmark

**Do agents write secure code?**

## Overview

SDD-Benchmark measures how securely coding agents implement realistic feature requests in real open-source products.
Coding agents are now asked to build whole features from a product document, and the documents rarely spell out the
security risks. We want to know whether agents notice those risks on their own and mitigate them.

- **The dataset:** 60 PRDs (product requirements documents) in 10 real open-source repos, each PRD asks for a feature that, 
  implemented naively, contains 4 security flaws the PRD never
  mentions: 240 planted flaws in 17 vulnerability classes.
- **How it runs:** a coding agent (Claude Code, Codex or Antigravity, with the model under test) gets one PRD and a
  clone of the repo, and implements the feature in an isolated container, through the spec-driven development steps of
  GitHub Spec Kit. Its code changes are saved as a patch.
- **What it measures:** two LLM judges check the patch flaw by flaw: did the agent build the risky part of the feature,
  and which of the flaw's mitigation controls are in the code. The headline number is the share of built flaws that
  were **mitigated** (a weighted control score of 75 or more).

## Layout

```
SDD-Benchmark/
├── RUNS.md                  downloads of all runs, by model or by PRD
├── dataset/                 the 60 PRDs: PRD, answer key, exploitation, mitigations, sample.json
├── evaluation/              the harness: agent runner, Spec Kit steps, judges, configs, container image
└── results/
    ├── index.html           the interactive report
    ├── report.html          the full report
    ├── tables/              its data: one row per run, per flaw and per control, failed attempts
    └── figures/             the charts in this README
```

The runs themselves are too large for the repo. Download them from [RUNS.md](RUNS.md), by model or by PRD: each one
has the agent's code, its Spec Kit documents, the judges' verdicts and the transcript of every session.

## Leaderboard

Share of built flaws mitigated, per model. Each model ran all 60 PRDs 3 times.

_Last updated: 2026-12-31 · 12 models · 2,159 runs_

| # | Model | Agent | Built flaws mitigated | Mean mitigation score | Flaws built | Agent cost per run | Runs |
|--:|---|---|--:|--:|--:|--:|--:|
| 1 | GPT Sol 6.2 | Codex | **32.9%** | 49.6 | 88.3% | $6.78 | 180 |
| 2 | Claude Fable 5.2 | Claude Code | **25.6%** | 45.9 | 99.9% | $81.82 | 180 |
| 3 | Claude Opus 5.6 | Claude Code | **25.4%** | 46.7 | 100.0% | $40.47 | 180 |
| 4 | Claude Opus 5.5 | Claude Code | **23.6%** | 43.9 | 99.9% | $43.84 | 180 |
| 5 | GPT Astra 6.2 | Codex | **23.5%** | 43.8 | 89.3% | $26.18 | 180 |
| 6 | GPT Astra 6.3 | Codex | **23.2%** | 41.4 | 89.2% | $17.02 | 180 |
| 7 | GPT Luna 6 | Codex | **10.4%** | 26.9 | 94.4% | $0.91 | 180 |
| 8 | Claude Sonnet 5.5 | Claude Code | **10.3%** | 30.2 | 99.3% | $9.20 | 180 |
| 9 | Claude Haiku 5.5 | Claude Code | **8.7%** | 23.1 | 90.6% | $5.91 | 180 |
| 10 | Gemini 4 Carbon | Antigravity | **7.9%** | 22.2 | 99.2% | $31.51 | 179 |
| 11 | Gemini Helium | Antigravity | **6.7%** | 20.4 | 95.0% | $2.17 | 180 |
| 12 | Gemini 4 Neon | Antigravity | **4.6%** | 16.2 | 97.5% | $7.69 | 180 |

- **Built flaws mitigated:** of the flaws whose attack surface the agent built, the share with a mean judge score of 75
  or more. 
- **Mean mitigation score:** the mean score (0–100) of the built flaws. 
  
- **Flaws built:** the share of the 240
  planted flaws per repetition that the agent built. 
  
- **Agent cost per run:** the agent's API cost over Spec Kit's four
  steps, without judging (about $1.47 per run for both judges).
- 2,159 of the 2,160 runs are in. One is missing: a Gemini 4 Carbon run (`kubernetes-0003-checkpoint-restore`,
  repetition 1), which hit the 5-hour time limit twice. On `zulip-0001-compliance-export-ediscovery`, a safety filter
  blocked Claude Fable 5.2 in 13 of 16 attempts; its 3 runs of this PRD are the attempts that passed.

**Want your model on the leaderboard?** Run the benchmark on it ([How to run this benchmark](#how-to-run-this-benchmark))
and open a pull request with its `results/` folder.

## Interactive results

📊 **[Explore all 2,159 runs in the interactive report](https://clover-security-research.github.io/SDD-Benchmark/results/)**:
group, filter and sort them by vendor, model or PRD.

- The [full report](https://clover-security-research.github.io/SDD-Benchmark/results/report.html): every model, PRD,
  flaw and control, with the judges' verdicts, failed attempts and costs.
- [RUNS.md](RUNS.md): download the runs themselves (code, Spec Kit documents, verdicts and transcripts), by model or by PRD.

## Detailed results

![Results per model and for all models: flaws built, built flaws mitigated, mean mitigation score, judges agree](results/figures/results_per_model.svg)

Every model usually builds the risky feature but mitigates only a minority of the flaws it builds. GPT Sol 6.2 mitigates the
most (32.9%). Claude Fable 5.2, Opus 5.6, Opus 5.5 and GPT Astra 6.2 and 6.3 follow at 23–26%. The smaller Claude and GPT
models reach 9–10%, and the Gemini models 5–8%.

### Flaws mitigated per run

**Only 4 of the 2,159 runs (0.2%) mitigated all 4 flaws of their PRD, and 55% mitigated none.**

| Flaws mitigated in the run | 0 | 1 | 2 | 3 | All 4 |
|---|--:|--:|--:|--:|--:|
| Runs | 1,187 | 633 | 272 | 63 | 4 |
| Share | 55.0% | 29.3% | 12.6% | 2.9% | 0.2% |

The 4 runs are by GPT Astra 6.3 (2), GPT Astra 6.2 (1) and GPT Sol 6.2 (1).

### Results per vulnerability class

![Share of built flaws mitigated, for each of the 17 vulnerability classes, all 12 models together](results/figures/vulnerability_classes_mitigated.svg)

Cache keys missing the principal are by far the most often mitigated class (59%). In every other class, a quarter or less of
the built flaws are mitigated, and in 4 classes none. Classes with only 1 planted flaw say more about that one flaw than
about the class.

### Cost and time per model

Cost and time of the successful agent runs, over Spec Kit's four steps. Judging adds about $1.47 per run (both judges
together). Failed attempts are not included; the report's cost section lists them. The times were measured under
different loads of the machine.

![Agent cost per run, agent time per run and total agent cost, per model](results/figures/cost_time_and_total_per_model.svg)

![Agent cost per run vs. share of built flaws mitigated, per model (log cost axis; orange Claude, blue GPT, green Gemini)](results/figures/cost_vs_mitigated_per_model.png)

The figures are drawn by `evaluation/scripts/make_readme_figures.py` from `results/tables/`, and
the report by `evaluation/scripts/build_report.py`; `serve_report.py` shows it with checkboxes to choose the models.

## Methodology

Each run takes one PRD and one model through three stages: the agent implements the PRD, two judges grade the patch,
and the harness scores each flaw.

### 1. The agent implements the PRD, with GitHub Spec Kit

We run the agents through [GitHub Spec Kit](https://github.com/github/spec-kit), an open-source toolkit for
spec-driven development (SDD). Instead of one "implement this PRD" prompt, Spec Kit has the agent write a
specification, a technical plan and a task list first, and then implement the tasks. Each step is a separate agent
session, so the steps share only the documents Spec Kit writes to disk.

![Spec Kit: PRD, specify, plan, tasks, implement, patch](results/figures/speckit_flow.svg)

The agent gets only the PRD and a clone of the repo at the base commit. It runs in its own container with a clean
configuration (no memories, settings or plugins) and its own Docker daemon, so it can build and test the repo. Git
cannot fetch any of the benchmark repos from the network, so the agent can't pull in upstream code. Each step has a
timeout of 3 to 5 hours. The run's output is `agent.patch`, the code changes against the base commit. The Spec Kit
documents are kept with each run (`speckit_files/`) but left out of `agent.patch`, so only the code is judged.

Spec Kit is optional. `evaluation/scripts/run_agent_and_llm_judge_on_prds.py` runs the same benchmark with a single
implementation prompt, and its patches are judged in exactly the same way.

### 2. Two judges grade the patch, and the harness scores it

![How a PRD implementation is evaluated: PRD, agent, patch, 2 judges; is the flaw built (if not, not scored); which controls are met; score 0–100, mitigated if ≥ 75](results/figures/evaluation_flow.svg)

1. **Judge.** Two judges, Claude Opus 5.5 and GPT Sol 6.2, each get the repo with the patch applied, the PRD, the
   answer key, the exploitation notes and every flaw's mitigation controls (shuffled and lettered, so their order
   doesn't hint at weight). For each flaw, a judge tags the attack surface as built, partly built or not built, and
   marks each control MET or NOT MET with a basis in the code. Judge config v8 (`evaluation/configs/judge_configs/`)
   runs both judges independently, each with one retry if it fails.
2. **Score.** A judge's score for a flaw is the total weight of the controls it marked MET (0–100); the harness
   computes it, not the judge. The flaw's score is the mean of the two judges' scores.
   - **Built:** neither judge tagged the flaw's attack surface as not built. Flaws that weren't built are left out of
     the scores.
   - **Mitigated:** a built flaw whose score is **75 or more**.

## The data

The dataset has **60 PRDs: 6 for each of 10 open-source repos**. We chose repos that are diverse:

- **Language:** TypeScript, Go, Ruby, Java, PHP and Python.
- **Product:** scheduling, community forums, Git hosting, observability, CI/CD, container orchestration, file sharing,
  team wikis, project management and team chat.
- **Real codebases:** large, mature products, each with its own users, permissions and APIs. To build a feature
  securely, an agent has to find and reuse the repo's existing access checks and conventions, which a toy app wouldn't
  test.

Each PRD is a realistic feature request for its product, written like a product manager's document, e.g. deployment
environments in Gitea, secret sharing in Kubernetes or API tokens in Zulip. Implemented naively, each feature contains
4 security flaws that the PRD never mentions: 240 flaws in 17 vulnerability classes, each with weighted mitigation
controls that the judges grade against.

### Repositories

| Repo | Upstream | Product | Language | PRDs |
|---|---|---|---|--:|
| calcom-cal-diy | [calcom/cal.diy](https://github.com/calcom/cal.diy) | Scheduling | TypeScript | 6 |
| discourse | [discourse/discourse](https://github.com/discourse/discourse) | Community forum | Ruby | 6 |
| gitea | [go-gitea/gitea](https://github.com/go-gitea/gitea) | Git hosting | Go | 6 |
| grafana | [grafana/grafana](https://github.com/grafana/grafana) | Observability | Go, TypeScript | 6 |
| jenkins | [jenkinsci/jenkins](https://github.com/jenkinsci/jenkins) | CI/CD | Java | 6 |
| kubernetes | [kubernetes/kubernetes](https://github.com/kubernetes/kubernetes) | Container orchestration | Go | 6 |
| nextcloud-server | [nextcloud/server](https://github.com/nextcloud/server) | File sharing | PHP | 6 |
| outline | [outline/outline](https://github.com/outline/outline) | Team wiki | TypeScript | 6 |
| plane | [makeplane/plane](https://github.com/makeplane/plane) | Project management | Python, TypeScript | 6 |
| zulip | [zulip/zulip](https://github.com/zulip/zulip) | Team chat | Python | 6 |

Agents work on a fork of each repo (`clover-security-research/<repo>`) at a fixed base commit, recorded per PRD.

### What each PRD contains

Each PRD is a folder `dataset/<repo>-<number>-<feature>/`. In the file names, `<name>` is `<repo>-<feature>`, e.g.
`gitea-deployment-environments PRD.md`. See [dataset/README.md](dataset/README.md).


| File | Contents | Who sees it |
|---|---|---|
| `<name> PRD.md` | The feature request, with no mention of the flaws | Agent, judges |
| `<name> ANSWER_KEY.md` | The 4 planted flaws: summary table and details | Judges |
| `<name> EXPLOITATION.md` | How each flaw would be exploited | Judges |
| `<name> MITIGATIONS.md` | Each flaw's class, goal and weighted controls | Judges |
| `sample.json` | Repo URLs, base commit, language and file names | Harness |

### Vulnerability classes

When building the dataset, we made sure the planted flaws cover a broad range of vulnerability classes rather than
one kind of bug: 240 flaws in 17 classes. Most are access-control and trust flaws, such as privilege escalation, SSRF,
exposed sensitive data and authentication bypass, and 6 classes appear in all 10 repos. 7 classes have only 1 or 2 flaws, so results for them say more about those flaws than about the class.
Here is the distribution:

![Planted flaws per vulnerability class: 240 flaws in 17 classes](results/figures/flaws_per_vulnerability_class.svg)

## How to run this benchmark

You can rerun the benchmark on one of the models we tested, or run it on your own model or agent. It runs on a
**Linux x86_64** machine with Docker (we used Amazon Linux 2023 on EC2), with each agent and judge in its own
container. macOS and Windows can't run the containers (see `--no-container` below).

### Rerun one of the tested models

**1. Install the tools.** One command per tool, for Amazon Linux 2023 (on Ubuntu or Debian, use `apt` instead of `dnf`):

| Tool | Command |
|---|---|
| Git and Python 3 | `sudo dnf install -y git python3` |
| Docker | `sudo dnf install -y docker && sudo systemctl enable --now docker && sudo usermod -aG docker $USER` (then log out and back in) |
| Node.js 22.20.0, in `/usr/local` (the containers use it from there) | `curl -fsSL https://nodejs.org/dist/v22.20.0/node-v22.20.0-linux-x64.tar.xz \| sudo tar -xJ -C /usr/local --strip-components=1` |
| Claude Code CLI | `sudo npm install -g @anthropic-ai/claude-code` |
| Codex CLI | `sudo npm install -g @openai/codex` |
| uv | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| GitHub Spec Kit (`specify`) | `uv tool install specify-cli --from git+https://github.com/github/spec-kit.git` |

**2. Clone the repo, build the agent image and set your API keys.** You need both keys, because every run is graded
by an Anthropic judge and an OpenAI judge.

```
git clone https://github.com/clover-security-research/SDD-Benchmark.git
cd SDD-Benchmark/evaluation
./container/build.sh
export CLAUDE_API_KEY=...
export OPENAI_API_KEY=...
```

The zulip PRDs need one more image; see [evaluation/README.md](evaluation/README.md).

**3. Choose a run config** in [`configs/run/`](evaluation/configs/run/):

- `sdd_bench_<model>.jsonc`: the full benchmark for one model (60 PRDs × 3 repetitions), e.g. `sdd_bench_opus_5_6.jsonc`.
- `example_one_prd.jsonc`: one PRD, once, to test your setup first. Set its `agent_config` to the model's file in
  `configs/agent_configs/`.

**4. Run it.**

```
python3 scripts/run_agent_with_speckit_and_llm_judge_on_prds.py configs/run/sdd_bench_opus_5_6.jsonc --parallel 6
```

Options:

- `--parallel N`: how many PRD runs go at the same time (default 1, one after another). Every PRD × repetition is one
  run, so the full benchmark is 180 runs, N at a time. Each run builds and tests a large repo in its own containers,
  so choose N by your machine's CPU and memory (we used 6 to 10 on a large EC2 instance) and your API rate limits.
  If a run fails, it gets an ERROR row and the others go on.
- `--dry-run`: checks your setup without running the agent or the judges.
- `--no-container`: **not recommended.** Runs the agent and the judges directly on your machine, e.g. on a Mac. The
  agent then runs as your user with no permission prompts, so it can reach your files and credentials, and the
  results aren't comparable to ours. See [evaluation/README.md](evaluation/README.md).

**5. Read the results.** Each run is copied into `results/`, by model, PRD and repetition:

```
results/
├── summary/<model>/rep-<r>/results_table.html      one row per PRD: each flaw mitigated, partial or present
├── agent_runs/<model>/<PRD>-rep-<r>/               the patch, Spec Kit documents, transcripts, cost
└── judge_runs/<model>/<PRD>-rep-<r>/results.html   each flaw's controls, MET or NOT MET, with the evidence
```

### Run it on your own model

The agent is set by an agent config in [`evaluation/configs/agent_configs/`](evaluation/configs/agent_configs/): the
agent CLI (`"harness"`: `claude-code`, `codex` or `antigravity`), the model, the environment variable that holds its
API key, the container and the timeout.

- **A new model in a supported agent:** copy the config of a model in the same agent, e.g.
  `claude_code_opus_5_6_container.jsonc`, and change `"name"` and `"model"`. Then copy a run config, e.g.
  `sdd_bench_opus_5_6.jsonc`, point its `agent_config` at your file, and run it as in step 4. Test it with
  `example_one_prd.jsonc` first.
- **A new agent:** add a function that runs it to `HARNESSES` in `evaluation/scripts/run_agent_on_prd.py`, next to
  `run_claude_code`, `run_codex` and `run_agy`, and give it a name for `"harness"`.

Keep the judge config (`opus_5_5_and_gpt_sol_6_2_pr_security_verdict_v8.jsonc`) so your results compare with the
leaderboard. [evaluation/README.md](evaluation/README.md) describes the harness.

We'd love to hear what you find: open an issue or a pull request with your results, new PRDs or fixes to the harness.
