Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0006-shared-build-links-speckit-20261209-074016-2dbaa3/specs/001-shared-build-links/tasks.md) with **33 dependency-ordered tasks**. All tasks passed checklist validation for sequential IDs, labels and file paths. Data-model field citations also passed validation.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Share a build | 8 | With anonymous read disabled, verify that two links to the same build expose only their selected sections and that console polling stops when the build finishes. |
| US2 · Govern access | 3 | Remove the creator’s access, toggle folder sharing, then revoke the link and verify denial on the next request. |
| US3 · Download artifacts | 3 | Resume an interrupted download, then verify that concurrent transfers respect the limit. |
| US4 · Follow related builds | 3 | Discover a new downstream build and verify that unrelated builds and root-only sections are denied. |
| US5 · Re-run a build | 3 | Submit permitted edits while signed out, verify queued-run progress, then confirm a disabled job rejects submission. |
| US6 · Deliver a link | 4 | Send a Teams sample and verify deferred delivery, retries and visible status after an aborted build. |

**Suggested MVP** is setup, foundation and US1. The task list identifies parallel work on creation adapters, holder routing and content, and story-specific components. It proposes filenames where the plan specifies only directories.