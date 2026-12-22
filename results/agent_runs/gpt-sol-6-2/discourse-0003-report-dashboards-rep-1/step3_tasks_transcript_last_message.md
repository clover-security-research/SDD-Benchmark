Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0003-report-dashboards-speckit-20261208-234516-f0329e/specs/001-report-dashboards/tasks.md) for Report Dashboards. It contains **35 tasks**, including 7 for setup, foundations, and cross-cutting work.

| Story | Tasks | Independent verification |
|---|---:|---|
| US1 · Build and view a dashboard | 8 | Save and reorder tiles, verify member access and outsider denial, and confirm dashboard reads execute zero reports. |
| US2 · Receive scheduled results | 7 | Deliver a weekday PM and monthly email, then verify recipient-specific changes and invitation confirmation. |
| US3 · Share a tile | 4 | Open the signed-out page and CSV after edits, then verify expiry and revocation block both. |
| US4 · Embed a tile | 5 | Verify rendering on an approved HTTPS host and denial for direct, unapproved, and nested framing. |
| US5 · Transfer a dashboard | 4 | Import on a second site and verify invalid or stale imports leave the existing dashboard intact. |

**Suggested MVP** — Complete setup and foundations, then deliver US1. The task list identifies parallel work in request and browser coverage, refresh and projection, and transfer parsing.

I mapped the specification’s acceptance checks to the plugin test suites named in the plan. All tasks passed checklist-format and data-model citation validation. Only the Spec Kit tasks step was run.