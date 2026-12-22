Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/grafana-0002-nightmare-plugin-hub-speckit-20261127-205957-fb8de0/specs/001-private-plugin-hub/tasks.md) with **40 tasks** for Private Plugin Catalog & In-App Provisioning.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Publish and approve | 7 | Submit two signed versions, approve the first, and verify the second’s review diff, curator attribution, and access controls. |
| US2 · Install across stacks | 10 | Verify automatic installation on an opted-in stack, idempotent manual installation on another, and signed public and offline private installation. |
| US3 · Provision a data source | 5 | Preview, install, and query a configured data source. Verify that client responses and audit output omit secret values. |
| US4 · Update or pin | 7 | Verify that an unpinned stack updates within its major version, a pinned stack stays on its selected version, and a failed update preserves the working version. |

The remaining 11 tasks cover setup, foundation, and cross-cutting validation. The suggested MVP is setup, foundation, and US1. The task list identifies parallel test work within each story and sequences shared edits across stories.

All 40 entries passed checklist validation for sequential IDs, phase-appropriate story labels, and concrete file paths. Data-model field citations were also verified. New implementation filenames are proposed in the task list.