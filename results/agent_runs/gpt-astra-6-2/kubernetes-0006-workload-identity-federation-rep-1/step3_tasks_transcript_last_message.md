Generated [tasks.md](specs/001-workload-identity-federation/tasks.md) with **36 tasks**. The suggested MVP is phases 1–3: a namespace admin can deploy from a trusted branch and revoke that access across API servers within 60 seconds.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Trusted branch | 8 | Main deploys as the intended account, a feature branch is denied, and revocation reaches both replicas. |
| US2 · Central CI | 3 | Two enrolled teams receive only their designated identities. A third team receives no access. |
| US3 · Cross-cluster deployment | 3 | A projected token for the runtime audience succeeds with a private CA. A build-only token fails. |
| US4 · Group permissions | 3 | Of two tokens for one subject, only the token carrying the approved group gains its permissions. |
| US5 · Workflow diagnosis | 4 | A namespace reader distinguishes HTTP, TLS and missing-account failures, then observes recovery. |
| US6 · Workflow portability | 2 | One workflow deploys to two enrolled clusters by changing only the server address. |

The remaining 13 tasks cover setup, shared prerequisites and final acceptance. The checklist identifies parallel work for every story and records dependencies between stories. All 36 tasks have sequential IDs, checkboxes, applicable labels and file paths. No implementation or acceptance tests were run during task generation.