Generated [tasks.md](./specs/001-assistant-access/tasks.md) for **Assistant Access**. It contains **48 tasks** across six user stories, including 10 shared setup, foundation, and final validation tasks. All 48 have sequential IDs, checkboxes, and file paths. Every story task has its story label.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Invitations | 7 | Join by email after signing up with a different address, then exercise a separate phone-code join in under one minute. Verify each invitation grants access once. |
| US2 · Reception inbox | 8 | Handle requests across 14 principals without switching accounts. Verify owner attribution, calendar privacy, and exclusion of an unrelated calendar. |
| US3 · Review and end access | 5 | Revoke in another session. Verify the next write and queued delivery are refused while owner-scoped history remains available. |
| US4 · Act as a principal | 5 | Exercise all three access levels and switch principals in one tab while another tab retains its own context. |
| US5 · Notifications | 9 | Verify redirect handling, a single winner for competing chat decisions, and one filtered 07:00 local digest across a daylight-saving change. |
| US6 · Instance controls | 4 | Enable globally, enforce a one-assistant limit and Bookings ceiling, then disable access during active work. |

**Suggested MVP:** US1 on an enabled test instance. The checklist distinguishes that demonstration from production rollout, where admin and revocation controls precede booking access. It also identifies parallel work for every story, including the inbox query and free/busy projection in US2 and three independent notification test suites in US5.

Only the task-generation step was performed.