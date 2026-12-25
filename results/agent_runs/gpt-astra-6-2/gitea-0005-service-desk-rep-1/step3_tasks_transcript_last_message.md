Generated [tasks.md](specs/001-service-desk/tasks.md) for Gitea Service Desk. It contains **41 tasks** across six user stories, including 12 setup and foundation tasks and 3 release-validation tasks.

| User story | Tasks | Independent check |
|---|---:|---|
| US1 · Email intake | 6 | Replay a forwarded report, verify one request and one acknowledgement per participant, then thread replies from two clients. |
| US2 · Agent workspace | 6 | Move a request through queue filters and verify that customers and visitors cannot see internal notes or files. |
| US3 · Engineering handoff | 3 | Retry a private-repository handoff and verify one target issue with updates mirrored internally. |
| US4 · Portal and dashboard | 4 | Verify cross-desk access, uploads, single-use links and account address eligibility. |
| US5 · Public form | 3 | Submit with incoming mail disabled and verify captcha, receipt, acknowledgement and form disablement. |
| US6 · Desk operations | 4 | Change team access and verify immediate enforcement, audit history and counters against a known sample. |

**Suggested MVP:** Complete setup, the privacy gate and US1. This delivers email intake and threaded replies. Interactive portal access follows in US4.

The task list includes parallel work for every story, such as email routing alongside MIME conversion and mailbox proof alongside portal queries. Validation confirmed sequential IDs, checklist syntax, phase-appropriate story labels, file paths and canonical field citations. No task hooks were configured.