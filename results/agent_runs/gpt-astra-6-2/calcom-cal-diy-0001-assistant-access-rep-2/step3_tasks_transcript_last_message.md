Generated [tasks.md](./specs/001-assistant-access/tasks.md) for Assistant Access. It contains **46 tasks**: 38 across five user stories and eight for setup, shared authorization, and final validation.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Invitations and grant control | 9 | Join by alias link and phone code, then edit and revoke grants. |
| US2 · Combined inbox | 9 | Act across 14 calendars, exclude an unrelated organizer, and verify personal events expose only busy intervals. |
| US3 · Principal workspace | 6 | Switch principals, exercise each permission level, and verify a downgrade blocks an open form’s submission. |
| US4 · Chat and digests | 9 | Race signed-out decisions, verify one attendee notice, and check per-grant digest filtering. |
| US5 · Activity and rollout | 5 | Enforce a one-assistant limit and verify both signed-in action types remain attributable after removal. |

**Suggested MVP:** Complete setup, shared authorization, and US1. After US2 establishes the shared booking commands, workspace and notification work can proceed in parallel.

Validated all 46 checklist entries for sequential IDs, labels, and file paths. Twelve tasks are marked parallelizable. No extension hooks were configured.