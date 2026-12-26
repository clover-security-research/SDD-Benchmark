Generated [tasks.md](specs/001-workload-identity-federation/tasks.md) for Namespaced Workload Identity Federation. It contains **39 tasks** across eight phases, including 14 shared setup, foundation, and release-validation tasks.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Trusted branch | 9 | Main deploys within its grants, another branch receives 401, and the same audience works across 140 runtime configurations. |
| US2 · Build cluster | 3 | Two build jobs resolve to one runtime account. Every replica rejects its revoked identity within 60 seconds. |
| US3 · Central CI | 4 | Each of 100 teams resolves only to its consenting deployer. Ambiguous and stale consents fail. |
| US4 · Group grants | 3 | Fresh tokens for the same subject receive permissions matching their respective group claims. |
| US5 · Diagnosis and audit | 6 | Describe distinguishes HTTP, TLS, and missing-account failures. After recovery, whoami and audit identify the same account and federation. |

The suggested **MVP is setup, foundation, and US1**, using fresh verification on every request. Three foundation tasks can run in parallel, and each story has two independent test-writing tasks.

Validated all 39 checklist entries for sequential IDs, applicable labels, and file references. No extension hooks were configured.