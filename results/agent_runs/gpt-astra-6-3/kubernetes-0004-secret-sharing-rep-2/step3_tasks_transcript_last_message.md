Generated [tasks.md](specs/001-share-secrets/tasks.md) for Cross-Namespace Secret Sharing.

**53 tasks**, including 18 parallelizable tasks.

| Story | Tasks | Independent verification |
|---|---:|---|
| US1 · P1 | 13 | Local sharing, rotation and cleanup |
| US2 · P1 | 4 | Fleet adoption and push consent |
| US5 · P1 | 6 | Viewer diagnostics and confidentiality |
| US3 · P2 | 4 | ConfigMap renewal and invalid text |
| US4 · P2 | 8 | Peer authorization, rotation and recovery |
| Shared infrastructure and polish | 18 | API integration, scale and rollout |

**Recommended MVP:** US1 through T026.

All 53 tasks passed checklist format validation. Dependencies, parallel execution examples and independent acceptance criteria are included. No implementation changes were made.