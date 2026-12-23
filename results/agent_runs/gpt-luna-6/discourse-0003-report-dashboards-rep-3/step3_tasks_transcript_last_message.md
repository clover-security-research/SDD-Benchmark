Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0003-report-dashboards-speckit-20261222-002500-4ed900/specs/001-report-dashboards/tasks.md).

There are **49 tasks**: US1 12, US6 4, US2 8, US3 6, US4 5, US5 6, plus 8 shared setup, foundation, and polish tasks. The format check found no malformed task lines, and all story tasks have the required labels. No extension hooks were registered.

**Independent test criteria**

- **US1:** Build and arrange a dashboard, then verify members see saved results and refresh ages without triggering a report run; invalid values and tile limits are rejected.
- **US6:** Remove membership, a report share, and a manager grant in separate runs; verify data access and management are denied, then apply the checks to later capability flows.
- **US2:** Deliver tile and dashboard subscriptions to account and email-only recipients; verify scheduling, formats, stable manage links, and independent recipient controls.
- **US3:** Test each expiry option, signed-out viewing, CSV download, revocation, and access loss.
- **US4:** Verify approved-host embeds in light and dark schemes, denial from unapproved hosts, and the signed-in Discourse link.
- **US5:** Export and import across sites with matching and missing reports; confirm invalid imports leave existing state unchanged and identify the failing tile.

**Parallel opportunities:** 11 tasks are marked `[P]`. Frontend work can proceed alongside backend work after response shapes are established; US3 and US4 can proceed independently after US1 and the shared access policy, and US5 can run alongside those stories.

**Suggested MVP:** US1, after Setup and Foundational phases.