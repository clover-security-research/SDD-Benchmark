Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0002-community-links-speckit-20261222-001058-354e89/specs/001-community-links/tasks.md).

It contains **44 tasks**: US1: 9, US2: 8, US5: 9, US3: 6, US4: 4, plus 8 setup, foundational, and polish tasks. No extension hooks were configured.

**Independent test criteria**

- **US1:** Link two sites and mutually accept a directional bridge; confirm no sharing before acceptance, and verify authorization, subtree mapping, limits, and backfill.
- **US2:** Mirror cross-site topics, replies, edits, moves, and recoveries; confirm ordering, local rendering, deduplication, normal discovery, and direction rules.
- **US5:** Pause and resume delivery, rotate secrets, remove a link, and review delivery health and audit history; confirm expiry and removal-grace behavior.
- **US3:** Check matched, unmatched, and inactive authors, moderator scope changes, and flag resolution on both sites.
- **US4:** Confirm allowed uploads work locally after the partner copy is unavailable; verify rejected or failed imports leave post text available and report an issue.

**Parallel opportunities:** Independent setup/settings and protocol work; US1 models; US2 conversation mappings and event records; US3 author identity and moderator reconciliation; US4 host policy and bounded retrieval; US5 attempt records and daily aggregation.

**Suggested MVP:** Setup and foundational work, then US1 to establish partner links and mutually accepted category bridges.

**Format validation:** All tasks have checkboxes, sequential IDs, appropriate parallel/story labels, and concrete file paths. No test-writing tasks were added because the specification does not explicitly request them.