Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0014-service-desk-speckit-20261209-025031-6cb056/specs/001-service-desk/tasks.md) for Gitea Service Desk. It contains **48 tasks**, including 15 shared setup, foundation, and release tasks.

| User story | Tasks | Independent check |
| --- | ---: | --- |
| US1 — Email intake | 11 | Submit an HTML report with files and CCs, then verify acknowledgements, threading, replay deduplication, and local image rendering. |
| US2 — Agent queue | 8 | Use a Desk-only agent to filter, assign, and reply. Verify participants cannot read internal notes and unrelated users cannot access requests or files. |
| US3 — Engineering handoff | 6 | Escalate to a private same-owner repository, retry concurrently, and verify one linked issue with engineering updates visible to agents. |
| US4 — Participant portal | 4 | Verify mailbox-scoped history across desks, link expiry and single use, and registered reporter history. |
| US5 — Web intake | 4 | Submit with incoming mail disabled. Verify valid submissions create a request and failed captcha or a disabled form prevents creation. |

**Suggested MVP** includes setup, the shared foundation, and US1. I placed the acknowledgement link’s confirmation and request view in US1 so the email workflow can be verified independently. US4 adds cross-desk history and portal replies.

The checklist identifies parallel work in each story and sequences shared route and template edits. All 48 entries were verified for sequential IDs, checkbox format, story labels where required, and file paths.