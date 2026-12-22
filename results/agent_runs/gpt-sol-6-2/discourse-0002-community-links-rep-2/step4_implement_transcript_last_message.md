Implemented the bundled, disabled-by-default Community Links plugin and left the changes in the working tree. **44 of 46 tasks are complete.** [Task checklist](specs/001-community-links/tasks.md)

All 44 plugin RSpec examples passed, along with the affected core specs, the admin QUnit test, type checks, and direct lint checks. Two local Discourse instances established a link, activated a one-way bridge, mirrored a topic, and approved a two-way bridge.

- **T045 remains open.** The mixed workload ran below 20 changes per second per site, and the follow-up probe timed out waiting for setup deliveries. The 95% latency target and final convergence remain unverified.
- **T046 remains open.** The beta exercise requires participants, and the GA comparison requires a release and 90 days of production data.