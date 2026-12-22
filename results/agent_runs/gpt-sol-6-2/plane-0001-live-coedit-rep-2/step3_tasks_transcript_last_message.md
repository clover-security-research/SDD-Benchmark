Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0002-live-coedit-speckit-20261127-113903-a7bbd4/specs/001-live-coedit/tasks.md) with **44 dependency-ordered tasks** across seven user stories, plus setup, foundation, and rollout validation. All tasks passed checklist validation for sequential IDs, story labels, and file paths.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 · Edit together | 7 | Verify convergence across two live instances, access revocation, restart recovery, and flag-off fallback. |
| US2 · Presence | 5 | Verify participant activity and expiry, plus an anonymous count for published guests. |
| US3 · Offline editing | 5 | Restart after editing offline, reconnect after a simulated week, and verify deduplication and recovery after write denial. |
| US4 · Live references | 4 | Verify nested content refresh and placeholders for denied, missing, cyclic, or over-depth references. |
| US5 · Version history | 5 | Restore during concurrent editing and verify that the pre-restore state remains available. |
| US6 · PDF export | 6 | Compare default, branded, Portal, and Vault output and verify fallback after layout errors. |
| US7 · Mobile catch-up | 5 | Verify HTTP replay, baseline fallback, token scoping, and read revocation without a live session. |

Protocol and API authorization work can proceed in parallel after setup. Each story also has a pair of parallel test tasks.

The suggested MVP is **setup, foundation, and US1** behind the default-off flag. Mobile and Vault work is scoped to server contracts and conformance fixtures because their client apps are outside this checkout.