Generated [tasks.md](specs/001-service-desk/tasks.md) for Gitea Service Desk. It contains **43 tasks**: 25 grouped by user story and 18 for setup, shared foundations, and final acceptance.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Email intake | 8 | Four reply paths reach the original request without duplicates. |
| US2 · Private workspace | 5 | Agents can triage and reply. Internal notes and files stay agent-only. |
| US3 · Engineering handoff | 5 | A desk-only agent escalates once and sees engineering updates without gaining target access. |
| US4 · Customer portal | 4 | Participants see their requests across desks, can reply with files, and cannot reuse a redeemed link. |
| US5 · Public form | 3 | With IMAP off, a valid submission is acknowledged. Disabled or invalid submissions create no request. |

**Suggested MVP:** setup, containment, and US1 email intake. US2 completes the P1 agent workflow. US4 supplies the portal destination linked from acknowledgements.

Validated all 43 checklist entries for sequential IDs, phase-appropriate story labels, and file paths. The plan marks 14 parallelizable tasks and gives a parallel execution example for every story.