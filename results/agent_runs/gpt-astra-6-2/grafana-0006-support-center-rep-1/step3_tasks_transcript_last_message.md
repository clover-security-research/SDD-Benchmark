Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/grafana-0006-support-center-speckit-20261224-211940-7b2bdb/specs/001-support-center/tasks.md) for Support Center. All **40 tasks** passed format validation for checkboxes, sequential IDs, story labels where required, and file paths.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Organization collection | 12 | Collect four targets within 60 seconds, inspect a seeded failure, and verify tenant isolation. |
| US2 · Instance compatibility | 5 | Download identical pre-upgrade bytes from the original URL and run an unchanged collector-only request. |
| US3 · Support handoff | 5 | Preview and download an archive over 25 MB while signed out, then verify revocation across replicas. |
| US4 · Signed recipes | 9 | Apply a four-hour recipe, verify one follow-up bundle and link, and check logging restoration after expiry, Stop, and restart. |

The remaining **9 tasks** cover setup, shared prerequisites, and release validation. The suggested MVP is phases 1–3, ending with organization collection behind the disabled feature toggle. Each story has parallel test-writing opportunities. After the MVP, instance compatibility and public handoff can proceed concurrently, with edits to shared routes and pages serialized.