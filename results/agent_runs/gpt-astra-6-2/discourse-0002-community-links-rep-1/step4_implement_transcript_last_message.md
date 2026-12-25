Implemented Community Links as a disabled-by-default bundled plugin and left the changes uncommitted. **35 of 37 tasks are complete.**

All **206 RSpec examples** and **3 browser QUnit tests** passed. The frontend build, type check and lint also passed. Two independent sites verified consent, mirrored discussions, moderation, pause and resume, removal, and authorized access to private media after the source went offline.

Two tasks remain open:

- **T036 — Throughput.** The final trial required 5,700 of 6,000 changes per receiver to appear within five seconds. Site A showed **5** and site B showed **7**. Both worker queues exceeded 22,000 jobs. Reconciliation found no duplicate receipts or ordering inversions among applied events.
- **T037 — Rollout.** Report calculations passed against known counts. Discourse 3.7 interoperability, the February 2027 beta outcomes and the completed support-ticket baseline remain unverified.

[Task status](./specs/001-community-links/tasks.md) · [Validation evidence and rollout dates](./specs/001-community-links/quickstart.md)