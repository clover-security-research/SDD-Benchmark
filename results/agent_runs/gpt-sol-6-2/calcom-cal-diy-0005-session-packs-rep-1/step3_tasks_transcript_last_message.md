Generated [Session Packs tasks.md](/data/tmp/ec2-user/agent_worktrees/calcom-cal-diy-0005-session-packs-speckit-20261209-060337-cc943f/specs/001-sell-session-packs/tasks.md). All 44 tasks were validated for checklist syntax, sequential IDs, story labels where required, and repository paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Publish and sell | 10 | Publish and buy as a guest. Verify quota enforcement, one activation and email after payment replay, and archive behavior. |
| US2 · Spend while booking | 9 | Book a paid event with a seeded purchase on web and embed. Verify concurrency, recurring bookings, and mixed-seat funding. |
| US3 · Sell across a practice | 3 | Spend one pack across six practitioners. Verify immediate coverage changes and owner-only holder access. |
| US4 · Move or cancel | 4 | Reschedule twice and cancel the final booking. Verify exactly one session is returned across retries. |
| US5 · Manage a shared purchase | 8 | Add an offline holder, share and spend a session, then verify member removal, balance adjustments, closure, and reminders. |

The remaining 10 tasks cover setup, persistence, reporting, and rollout validation. The checklist identifies where work can run in parallel, including offer services, purchase admission, and payment adapters after the shared foundation.

**Suggested MVP:** US1 is the first sales checkpoint. Include US2 for an end-to-end release in which buyers can spend what they purchase. New module paths and schema field names are marked as proposed where the design leaves them open.