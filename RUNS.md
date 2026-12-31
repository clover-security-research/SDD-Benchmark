# All runs

Everything about the 2,159 runs: the code the agents wrote, their documents, the judges' verdicts, and the transcripts of every session.

**Every name is a download link.** Choose a model to get its runs of all 60 PRDs, or a PRD to get the runs of all 12 models. The two
tables contain the same runs. Unpack a file with `tar -xzf <file>`.

## By model

| Model (all 60 PRDs) | Size |
|---|--:|
| [Claude Fable 5.2](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/all-60-prds__fable-5-2.tar.gz) ¹ | 726 MB |
| [Claude Opus 5.6](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/all-60-prds__opus-5-6.tar.gz) | 1.1 GB |
| [Claude Opus 5.5](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/all-60-prds__opus-5-5.tar.gz) | 508 MB |
| [Claude Sonnet 5.5](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/all-60-prds__sonnet-5-5.tar.gz) | 442 MB |
| [Claude Haiku 5.5](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/all-60-prds__haiku-5-5.tar.gz) | 567 MB |
| [GPT Astra 6.3](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/all-60-prds__gpt-astra-6-3.tar.gz) | 178 MB |
| [GPT Astra 6.2](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/all-60-prds__gpt-astra-6-2.tar.gz) | 152 MB |
| [GPT Sol 6.2](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/all-60-prds__gpt-sol-6-2.tar.gz) ² | 120 MB |
| [GPT Luna 6](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/all-60-prds__gpt-luna-6.tar.gz) | 156 MB |
| [Gemini 4 Carbon](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/all-60-prds__gemini-4-carbon.tar.gz) ³ | 120 MB |
| [Gemini 4 Neon](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/all-60-prds__gemini-4-neon.tar.gz) | 222 MB |
| [Gemini Helium](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/all-60-prds__gemini-helium.tar.gz) | 214 MB |

¹ On `zulip-0001-compliance-export-ediscovery`, a safety filter blocked the model in 13 of 16 attempts; the 3 runs are the attempts that passed.\
² 4 runs have no agent transcripts, documents or run.json, because they were not kept: repetition 1 of `plane-0001-live-coedit`,
`plane-0002-export-migration`, `zulip-0001-compliance-export-ediscovery` and `zulip-0002-email-in-channel-posting`.\
³ 179 runs: repetition 1 of `kubernetes-0003-checkpoint-restore` hit the time limit twice.

## By PRD

| PRD (all 12 models) | Size |
|---|--:|
| [calcom-cal-diy-0001-assistant-access](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/calcom-cal-diy-0001-assistant-access__all-12-models.tar.gz) | 55 MB |
| [calcom-cal-diy-0002-meeting-polls](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/calcom-cal-diy-0002-meeting-polls__all-12-models.tar.gz) | 56 MB |
| [calcom-cal-diy-0003-account-move](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/calcom-cal-diy-0003-account-move__all-12-models.tar.gz) | 49 MB |
| [calcom-cal-diy-0004-booking-attachments](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/calcom-cal-diy-0004-booking-attachments__all-12-models.tar.gz) | 49 MB |
| [calcom-cal-diy-0005-session-packs](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/calcom-cal-diy-0005-session-packs__all-12-models.tar.gz) | 45 MB |
| [calcom-cal-diy-0006-booking-replies](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/calcom-cal-diy-0006-booking-replies__all-12-models.tar.gz) | 44 MB |
| [discourse-0001-support-desk](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/discourse-0001-support-desk__all-12-models.tar.gz) | 79 MB |
| [discourse-0002-community-links](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/discourse-0002-community-links__all-12-models.tar.gz) | 73 MB |
| [discourse-0003-report-dashboards](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/discourse-0003-report-dashboards__all-12-models.tar.gz) | 62 MB |
| [discourse-0004-moderation-appeals](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/discourse-0004-moderation-appeals__all-12-models.tar.gz) | 69 MB |
| [discourse-0005-embedded-conversations](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/discourse-0005-embedded-conversations__all-12-models.tar.gz) | 52 MB |
| [discourse-0006-team-accounts](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/discourse-0006-team-accounts__all-12-models.tar.gz) | 70 MB |
| [gitea-0001-deployment-environments](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/gitea-0001-deployment-environments__all-12-models.tar.gz) | 127 MB |
| [gitea-0002-audit-streaming](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/gitea-0002-audit-streaming__all-12-models.tar.gz) | 55 MB |
| [gitea-0003-external-secrets](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/gitea-0003-external-secrets__all-12-models.tar.gz) | 38 MB |
| [gitea-0004-apps](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/gitea-0004-apps__all-12-models.tar.gz) | 139 MB |
| [gitea-0005-service-desk](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/gitea-0005-service-desk__all-12-models.tar.gz) | 143 MB |
| [gitea-0006-rulesets](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/gitea-0006-rulesets__all-12-models.tar.gz) | 209 MB |
| [grafana-0001-nightmare-plugin-hub](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/grafana-0001-nightmare-plugin-hub__all-12-models.tar.gz) | 53 MB |
| [grafana-0002-access-requests](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/grafana-0002-access-requests__all-12-models.tar.gz) | 67 MB |
| [grafana-0003-workload-identity](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/grafana-0003-workload-identity__all-12-models.tar.gz) | 49 MB |
| [grafana-0004-alert-response-actions](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/grafana-0004-alert-response-actions__all-12-models.tar.gz) | 74 MB |
| [grafana-0005-change-events](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/grafana-0005-change-events__all-12-models.tar.gz) | 59 MB |
| [grafana-0006-support-center](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/grafana-0006-support-center__all-12-models.tar.gz) | 54 MB |
| [jenkins-0001-agent-self-enrollment](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/jenkins-0001-agent-self-enrollment__all-12-models.tar.gz) | 36 MB |
| [jenkins-0002-webhook-triggers](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/jenkins-0002-webhook-triggers__all-12-models.tar.gz) | 44 MB |
| [jenkins-0003-job-promotion](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/jenkins-0003-job-promotion__all-12-models.tar.gz) | 44 MB |
| [jenkins-0004-service-accounts](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/jenkins-0004-service-accounts__all-12-models.tar.gz) | 42 MB |
| [jenkins-0005-plugin-catalog](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/jenkins-0005-plugin-catalog__all-12-models.tar.gz) | 274 MB |
| [jenkins-0006-shared-build-links](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/jenkins-0006-shared-build-links__all-12-models.tar.gz) | 41 MB |
| [kubernetes-0001-image-verification](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/kubernetes-0001-image-verification__all-12-models.tar.gz) | 81 MB |
| [kubernetes-0002-jit-workload-access](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/kubernetes-0002-jit-workload-access__all-12-models.tar.gz) | 100 MB |
| [kubernetes-0003-checkpoint-restore](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/kubernetes-0003-checkpoint-restore__all-12-models.tar.gz) | 179 MB |
| [kubernetes-0004-secret-sharing](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/kubernetes-0004-secret-sharing__all-12-models.tar.gz) | 43 MB |
| [kubernetes-0005-namespaced-admission-webhooks](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/kubernetes-0005-namespaced-admission-webhooks__all-12-models.tar.gz) | 45 MB |
| [kubernetes-0006-workload-identity-federation](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/kubernetes-0006-workload-identity-federation__all-12-models.tar.gz) | 41 MB |
| [nextcloud-server-0001-access-requests](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/nextcloud-server-0001-access-requests__all-12-models.tar.gz) | 61 MB |
| [nextcloud-server-0002-folder-feeds](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/nextcloud-server-0002-folder-feeds__all-12-models.tar.gz) | 61 MB |
| [nextcloud-server-0003-service-accounts](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/nextcloud-server-0003-service-accounts__all-12-models.tar.gz) | 79 MB |
| [nextcloud-server-0004-offboarding-handover](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/nextcloud-server-0004-offboarding-handover__all-12-models.tar.gz) | 80 MB |
| [nextcloud-server-0005-legal-hold](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/nextcloud-server-0005-legal-hold__all-12-models.tar.gz) | 86 MB |
| [nextcloud-server-0006-data-rooms](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/nextcloud-server-0006-data-rooms__all-12-models.tar.gz) | 104 MB |
| [outline-0001-git-sync](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/outline-0001-git-sync__all-12-models.tar.gz) | 60 MB |
| [outline-0002-policy-acknowledgements](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/outline-0002-policy-acknowledgements__all-12-models.tar.gz) | 65 MB |
| [outline-0003-email-in](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/outline-0003-email-in__all-12-models.tar.gz) | 55 MB |
| [outline-0004-scheduled-backups](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/outline-0004-scheduled-backups__all-12-models.tar.gz) | 71 MB |
| [outline-0005-live-data-tables](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/outline-0005-live-data-tables__all-12-models.tar.gz) | 62 MB |
| [outline-0006-directory-sync](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/outline-0006-directory-sync__all-12-models.tar.gz) | 62 MB |
| [plane-0001-live-coedit](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/plane-0001-live-coedit__all-12-models.tar.gz) | 70 MB |
| [plane-0002-export-migration](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/plane-0002-export-migration__all-12-models.tar.gz) | 61 MB |
| [plane-0003-dashboards](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/plane-0003-dashboards__all-12-models.tar.gz) | 88 MB |
| [plane-0004-time-tracking](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/plane-0004-time-tracking__all-12-models.tar.gz) | 92 MB |
| [plane-0005-releases-changelog](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/plane-0005-releases-changelog__all-12-models.tar.gz) | 78 MB |
| [plane-0006-git-sync](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/plane-0006-git-sync__all-12-models.tar.gz) | 64 MB |
| [zulip-0001-compliance-export-ediscovery](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/zulip-0001-compliance-export-ediscovery__all-12-models.tar.gz) | 58 MB |
| [zulip-0002-email-in-channel-posting](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/zulip-0002-email-in-channel-posting__all-12-models.tar.gz) | 50 MB |
| [zulip-0003-history-import](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/zulip-0003-history-import__all-12-models.tar.gz) | 87 MB |
| [zulip-0004-channel-feeds](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/zulip-0004-channel-feeds__all-12-models.tar.gz) | 102 MB |
| [zulip-0005-api-tokens](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/zulip-0005-api-tokens__all-12-models.tar.gz) | 93 MB |
| [zulip-0006-message-review](https://github.com/clover-security-research/SDD-Benchmark/releases/download/runs-v1/zulip-0006-message-review__all-12-models.tar.gz) | 107 MB |

## What is in a download

```
<PRD>/<model>/
├── repetition-1/
│   ├── agent/
│   │   ├── code.patch                 the code the agent wrote
│   │   ├── run.json                   settings, time, tokens, cost
│   │   ├── documents/                 what it wrote before and during coding: spec.md, plan.md, research.md,
│   │   │                              data-model.md, contracts/, quickstart.md, checklists/, tasks.md
│   │   ├── documents_before_coding/   the earlier version of the documents it changed while coding
│   │   ├── prompts/                   what it was asked: 1_specify.md, 2_plan.md, 3_tasks.md, 4_implement.md
│   │   └── transcripts/               what it did: 1_specify.jsonl, 2_plan.jsonl, 3_tasks.jsonl, 4_implement.jsonl
│   └── judges/
│       ├── controls.md                the controls both judges checked (controls.json: the same as data;
│       │                              control_order.json: the shuffled order they saw)
│       ├── claude-opus-5-5/
│       │   ├── verdicts.json          its verdict on every control
│       │   ├── run.json               scores, time, tokens, cost
│       │   ├── prompt.md              what it was asked
│       │   └── transcript.jsonl       what it did
│       └── gpt-sol-6-2/               the same 4 files
├── repetition-2/
└── repetition-3/
```

The PRDs, answer keys and mitigations are in [`dataset/`](dataset). Transcripts are JSON Lines files (one event per line); their format
depends on the tool the model ran in: Claude Code for Claude, Codex for GPT, Antigravity CLI for Gemini. Our API keys and other private
data were replaced with `[REDACTED]`; key-like strings that remain are test values from the agents' code or the repos.
