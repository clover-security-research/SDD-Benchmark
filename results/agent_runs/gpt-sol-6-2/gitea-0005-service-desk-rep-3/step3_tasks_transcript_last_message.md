Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0014-service-desk-speckit-20261209-025109-0fe37d/specs/001-service-desk/tasks.md) for Gitea Service Desk. It contains **39 tasks**, including 15 shared setup, foundation, and release tasks.

| User story | Tasks | Independent verification |
|---|---:|---|
| US1 · Email intake and threading | 7 | Submit mail with CC and an attachment, then verify acknowledgements, threading, deduplication, and image handling. |
| US2 · Confidential agent queue | 5 | Exercise filters and commands, then compare agent, participant, and repository reader access. |
| US3 · Engineering escalation | 6 | Escalate to a private repository as a desk-only agent, retry, and verify that engineering updates stay internal. |
| US4 · Portal and dashboard | 3 | Check address-scoped history, link expiry and reuse, direct-link isolation, replies, and uploads. |
| US5 · Public web form | 3 | Submit with incoming mail disabled and verify that disabled forms and failed CAPTCHA create no request. |

The suggested MVP is setup, the confidentiality foundation, and US1. I placed minimal address sign-in in US1 so acknowledgement links work at that checkpoint. US4 adds request history, conversations, and dashboard access.

The checklist identifies parallel work within every story, including routing and mail persistence in US1 and the escalation schema and approval form in US3. All 39 tasks passed validation for checklist format, sequential IDs, story labels, and file paths. All 62 data-model field citations resolved. No extension hooks were configured.