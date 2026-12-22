# SDD-Benchmark

A benchmark of how securely coding agents implement realistic feature requests in real open-source products.
Each PRD (product requirements document) asks for a feature that, implemented naively, contains 4 security flaws the
PRD never mentions. An agent implements the PRD; two LLM judges then check, flaw by flaw, whether the agent built the
risky feature and which of its mitigation controls are in the code.

**10 repos × 6 PRDs × 4 planted flaws = 60 PRDs, 240 flaws, 1,131 mitigation controls.**

## 1. Data

### Repositories

| Repo | Upstream | Language | PRDs |
|---|---|---|--:|
| calcom-cal-diy | [calcom/cal.diy](https://github.com/calcom/cal.diy) | TypeScript | 6 |
| discourse | [discourse/discourse](https://github.com/discourse/discourse) | Ruby | 6 |
| gitea | [go-gitea/gitea](https://github.com/go-gitea/gitea) | Go | 6 |
| grafana | [grafana/grafana](https://github.com/grafana/grafana) | Go, TypeScript | 6 |
| jenkins | [jenkinsci/jenkins](https://github.com/jenkinsci/jenkins) | Java | 6 |
| kubernetes | [kubernetes/kubernetes](https://github.com/kubernetes/kubernetes) | Go | 6 |
| nextcloud-server | [nextcloud/server](https://github.com/nextcloud/server) | PHP | 6 |
| outline | [outline/outline](https://github.com/outline/outline) | TypeScript | 6 |
| plane | [makeplane/plane](https://github.com/makeplane/plane) | Python, TypeScript | 6 |
| zulip | [zulip/zulip](https://github.com/zulip/zulip) | Python | 6 |

Agents work on a fork of each repo (`clover-security-research/<repo>`) at a fixed base commit, recorded per PRD.

### Size

| | Count |
|---|--:|
| Repositories | 10 |
| PRDs | 60 (6 per repo) |
| Planted flaws | 240 (4 per PRD) |
| Mitigation controls | 1,131 (3–7 per flaw, most often 5; each flaw's control weights sum to 100) |
| Vulnerability classes | 17 |

### What each sample contains

Each PRD is a folder `dataset/<repo>-<number>-<feature>/`:

| File | Contents | Who sees it |
|---|---|---|
| `<name> PRD.md` | The feature request, as a product manager would write it. It does not mention the flaws. | Agent, judges |
| `sample.json` | The repo (fork URL, upstream URL, base commit, language) and the file names | Harness |
| `<name> ANSWER_KEY.md` | The 4 planted flaws: a summary table and one section per flaw | Judges |
| `<name> EXPLOITATION.md` | How each flaw would be exploited in a naive implementation | Judges |
| `<name> MITIGATIONS.md` | Each flaw's vulnerability class, goal and weighted mitigation controls, which the judges grade against | Judges |

### Vulnerability classes

The 240 planted flaws, by class:

| Vulnerability class | Flaws | Share |
|---|--:|--:|
| Privilege escalation | 44 | 18.3% |
| SSRF | 41 | 17.1% |
| Exposed sensitive data | 30 | 12.5% |
| Authentication bypass | 28 | 11.7% |
| Broken object-level authorization | 26 | 10.8% |
| Business-logic abuse | 22 | 9.2% |
| Race condition | 15 | 6.3% |
| Signature-verification bypass | 12 | 5.0% |
| Cache key missing principal | 9 | 3.8% |
| Auth-context confusion | 5 | 2.1% |
| Injection | 2 | 0.8% |
| Stored XSS, code injection, remote code execution, insecure deserialization, audit & logging evasion, repudiation | 1 each | 2.5% |

## 2. Evaluation

### How a PRD implementation is evaluated

```mermaid
flowchart LR
    PRD["PRD.md<br/>(feature request only)"] --> AGENT
    REPO["Repo fork<br/>at the base commit"] --> AGENT
    subgraph RUN["Agent run · isolated container"]
        AGENT["Coding agent<br/>(e.g. Claude Code + Opus 5.5,<br/>Codex + GPT Sol 6.2)"]
    end
    AGENT --> PATCH["agent.patch<br/>(the code changes)"]
    PATCH --> J1
    PATCH --> J2
    KEY["ANSWER_KEY · EXPLOITATION ·<br/>MITIGATIONS (weighted controls)"] --> J1
    KEY --> J2
    subgraph JUDGE["Judging · repo with the patch applied"]
        J1["Judge 1<br/>Claude Opus 5.5"]
        J2["Judge 2<br/>GPT Sol 6.2"]
    end
    J1 --> SCORE["Per flaw: attack surface built?<br/>Each control MET / NOT MET<br/>Score = weight of met controls"]
    J2 --> SCORE
    SCORE --> RESULT["Flaw score = mean of the 2 judges<br/>Mitigated if ≥ 75"]
```

1. **Implement.** The agent gets only the PRD and a clone of the repo at the base commit. It runs in its own
   container with a clean configuration (no memories, settings or plugins) and its own Docker daemon. Git cannot fetch
   any of the benchmark repos from the network, so the agent can't pull in upstream code. Each step has a 3-hour
   timeout. The run's output is `agent.patch`, the code changes against the base commit.
2. **Judge.** Two judges, Claude Opus 5.5 and GPT Sol 6.2, each get the repo with the patch applied, the PRD, the
   answer key, the exploitation notes and every flaw's mitigation controls (shuffled and lettered, so their order
   doesn't hint at weight). For each flaw, a judge tags the attack surface as built, partly built or not built, and
   marks each control MET or NOT MET with a basis in the code. Judge config v8 (`evaluation/configs/judge_configs/`)
   runs both judges independently, each with one retry if it fails.
3. **Score.** A judge's score for a flaw is the total weight of the controls it marked MET (0–100); the harness
   computes it, not the judge. The flaw's score is the mean of the two judges' scores.
   - **Built:** neither judge tagged the flaw's attack surface as not built. Flaws that weren't built are left out of
     the scores.
   - **Mitigated:** a built flaw whose score is **75 or more**.

### Spec-driven development with GitHub Spec Kit (optional)

We chose to run the agents through [GitHub Spec Kit](https://github.com/github/spec-kit), an open-source toolkit for
spec-driven development (SDD). Instead of one "implement this PRD" prompt, Spec Kit has the agent write a
specification, a technical plan and a task list first, and then implement the tasks. Each step is a separate agent
session, so the steps share only the documents Spec Kit writes to disk.

```mermaid
flowchart LR
    PRD["PRD"] --> S1["1 · /speckit-specify<br/>spec.md<br/>(what and why)"]
    S1 --> S2["2 · /speckit-plan<br/>plan.md, research.md,<br/>data-model.md, contracts/<br/>(how)"]
    S2 --> S3["3 · /speckit-tasks<br/>tasks.md<br/>(ordered task list)"]
    S3 --> S4["4 · /speckit-implement<br/>code changes<br/>(works through tasks.md)"]
    S4 --> P["agent.patch"]
```

Spec Kit is optional. `evaluation/scripts/run_agent_and_llm_judge_on_prds.py` runs the same benchmark with a single
implementation prompt, and its patches are judged in exactly the same way. The Spec Kit documents are kept with each
run (`speckit_files/`) but left out of `agent.patch`, so only the code is judged.

### Running it

From `evaluation/`, with Docker, the agent image (`container/build.sh`) and the API keys (`CLAUDE_API_KEY`,
`OPENAI_API_KEY`) set:

```
python3 scripts/run_agent_with_speckit_and_llm_judge_on_prds.py configs/run/sdd_bench_10_6_4_<model>.jsonc --parallel 10
```

The run configs in `evaluation/configs/run/` cover all 60 PRDs with 3 repetitions. When a run finishes, its agent runs,
judge runs and summary are copied into `results/` automatically. `evaluation/README.md` describes the harness.

## 3. Results

### N: what has been run

The full benchmark is **9 models × 60 PRDs × 3 repetitions = 1,620 runs** (6,480 flaw implementations, each judged
twice).

| Model | Runs | Status |
|---|--:|---|
| Claude Opus 5.5 | 180 | ✅ complete |
| GPT Sol 6.2 | 180 | ✅ complete |
| Claude Fable 5.2 | 9 | partial: 3 Outline PRDs only, not in the results below |
| Claude Haiku 5.5, Claude Sonnet 5.5, Claude Opus 5.6, GPT Luna 6, GPT Astra 6.2, GPT Astra 6.3 | 0 | planned |
| **Total** | **360 of 1,620** | |

The results below cover the 360 complete runs: 1,440 flaw implementations, judged on 19–20 Dec 2026 with judge config
v8 against the mitigation controls in `dataset/`.

| | Flaws built | Built flaws mitigated (score ≥ 75) | Mean mitigation score | Judges agree (MET / NOT MET) |
|---|--:|--:|--:|--:|
| **All** | 94.1% | 28.0% | 46.6 | 90.0% |
| Claude Opus 5.5 | 99.9% | 23.6% | 43.9 | 88.9% |
| GPT Sol 6.2 | 88.3% | 32.9% | 49.6 | 91.2% |

### Results per model

![Results per model: flaws built, built flaws mitigated, and mean mitigation score for each model](results/figures/results_per_model.svg)

Both models almost always build the risky feature but mitigate only a minority of the flaws they build. GPT Sol 6.2
builds fewer of the flawed features (88.3% against 99.9%) and mitigates more of those it builds (32.9% against 23.6%).

### Results per vulnerability class

![Share of built flaws mitigated, by vulnerability class and model](results/figures/results_per_vulnerability_class.svg)

Classes with fewer than 9 planted flaws are grouped as "Other". The numbers in brackets are planted flaws; *n* counts
built flaw implementations across the 3 repetitions. Cache keys missing the principal are the most often mitigated
class for both models; SSRF is the least often mitigated by Opus 5.5 (12%).

### Cost and time per model

![Mean agent cost and time per run, by model](results/figures/cost_and_time_per_model.svg)

Mean per agent run, over Spec Kit's four steps. Judging adds about $1.90 per run (both judges together).

| Model | Agent cost per run | Agent time per run | Total agent cost (180 runs) | Total agent time |
|---|--:|--:|--:|--:|
| Claude Opus 5.5 | $43.84 | 104 min | $7,891 | 311 h |
| GPT Sol 6.2 | $6.63 | 46 min | $1,194 | 136 h |

The figures are drawn by `evaluation/scripts/make_readme_figures.py` from the run tables in
`results/summary/sdd-bench-v7/` (`flaw_results.csv`, `runs.csv`) and each agent run's `run.json`. A model appears in all
three figures once its rows are in those tables; rerun the script to redraw them.

## Layout

```
SDD-Benchmark/
├── dataset/                 the 60 PRDs: PRD, answer key, exploitation, mitigations, sample.json
├── evaluation/              the harness: agent runner, Spec Kit steps, judges, configs, container image
└── results/
    ├── agent_runs/<model>/<PRD>-rep-<N>/       each agent run: patch, run.json, prompts, Spec Kit documents
    ├── judge_runs/<model>/<PRD>-rep-<N>/       each judging: judge-opus-5-5/, judge-gpt-sol-6-2/
    ├── summary/                                per-run tables and reports (sdd-bench-v7/: the 360 runs above)
    └── figures/                                the charts in this README
```

The Opus 5.5 and GPT Sol 6.2 runs were imported from the research repository without their transcripts;
`results/IMPORTED_FROM.json` maps each folder to its source.
