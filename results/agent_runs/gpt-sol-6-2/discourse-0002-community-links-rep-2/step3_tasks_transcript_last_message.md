Generated [Community Links tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0002-community-links-speckit-20261208-155438-988904/specs/001-community-links/tasks.md) with **46 tasks**. All entries passed checklist format validation. The file records dependencies and parallel work for each story, including contract and behavior tests that can be written concurrently.

| User story | Tasks | Independent verification |
|---|---:|---|
| US1 · Link two communities | 5 | Confirm a valid invitation, reject invalid codes, and verify that no bridge is created. |
| US2 · Choose categories to share | 10 | Approve a one-way bridge and verify backfill, descendant creation, and direction enforcement. |
| US3 · Participate from either community | 9 | Verify concurrent replies, edits, topic moves, author identity, and offline attachment access. |
| US4 · Moderate a shared conversation | 4 | Resolve a flag and synchronize moderation actions while rejecting unauthorized changes. |
| US5 · Pause or end sharing | 4 | Verify the seven-day resume window, immediate local cutoff, and peer cutoff after notice. |
| US6 · Diagnose delivery and maintain links | 5 | Reconcile delivery metrics and verify the 24-hour credential overlap. |

The remaining 9 tasks cover setup, shared foundations, and cross-cutting validation. The suggested MVP demo is **US1**. The first usable sharing release includes **US1–US5**.