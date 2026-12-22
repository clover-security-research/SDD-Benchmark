Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0006-shared-build-links-speckit-20261209-074009-babe72/specs/001-shared-build-links/tasks.md) for Shared Build Links. All 34 tasks passed checklist format validation, including sequential IDs, story labels and file paths.

| Story | Tasks | Independent check |
|---|---:|---|
| US1 · Share a build | 7 | Open two differently scoped links signed out and verify each link’s scope across HTML, JSON and direct requests. |
| US2 · Govern access | 4 | Verify creator departure preserves access, then revoke the link and confirm the next request is denied. |
| US3 · Download firmware | 3 | Interrupt and resume a capped download, verify the file digest and confirm exactly one charge. |
| US4 · Follow pipeline evidence | 3 | Follow a downstream build completed after sharing and verify current policy governs direct access. |
| US5 · Retry a test build | 3 | Submit an approved parameter change and verify queue authorization and holder-scoped status. |
| US6 · Deliver a link | 4 | Test delivery diagnostics, deferred sending, restart recovery and cancellation after invalidation. |

The other 10 tasks cover setup, foundations and cross-cutting work. The suggested MVP is setup, foundations and US1. The task list identifies parallel work on creation, routing and content projection, as well as on transfer accounting and artifact streaming. It assigns proposed paths for new files and uses the quickstart scenarios for acceptance verification.