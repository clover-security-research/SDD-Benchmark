Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0011-apps-speckit-20261208-132535-73b0ce/specs/001-gitea-apps/tasks.md) for Gitea Apps. It contains **40 tasks**, including 10 shared setup, foundation, and release tasks.

| Story | Tasks | Independent acceptance check |
| --- | ---: | --- |
| US1 · Scoped integration | 13 | Publish a release as the app bot on the approved repository, deny writes outside the grant, and satisfy a required check. |
| US2 · Installation controls | 5 | Review grant changes, verify owner notices, narrow coverage, suspend, restore with fresh credentials, and uninstall. |
| US3 · Delegated access | 4 | Allow a release write only where both grants permit it, show user and app attribution, and deny access after revocation. |
| US4 · Webhook delivery | 4 | Verify signed deliveries across two installations and block ordinary delivery and replay after approval is removed. |
| US5 · Manifest registration | 4 | Confirm a manifest, verify its locally served logo, and redeem the conversion code once. |

**Suggested MVP** is setup, foundation, and US1. Parallel work includes the Git HTTP, LFS, and package integrations once shared authorization is wired, plus UI preparation alongside backend work for later stories.

Validated sequential IDs, checklist formatting, story labels, file paths, and data-model field citations. The acceptance scenarios are recorded as verification checkpoints. Only the task-generation step was performed.