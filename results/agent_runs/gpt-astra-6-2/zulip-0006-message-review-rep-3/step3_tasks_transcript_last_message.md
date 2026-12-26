Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0006-message-review-speckit-20261226-003457-e4168f/specs/001-message-review/tasks.md) with **44 tasks**. The recommended MVP is phases 1–3: a sender can submit, edit, and withdraw a private hold, and a reviewer can approve or reject it.

| User story | Tasks | Independent acceptance check |
| --- | ---: | --- |
| US1 · Ask a question in a reviewed channel | 15 | An edited hold delivers exactly once on approval. Ordinary subscribers cannot retrieve pending or rejected content or files. |
| US2 · Share a review shift | 5 | A cross-channel hand-off grants access to one item, the queue badge agrees with the list, and competing decisions produce one outcome. |
| US3 · Review and trust from a phone | 7 | A signed-out reviewer can approve and trust from email. Reopening the link shows the outcome, and the sender’s next eligible post bypasses review. |
| US4 · Refer uncertain decisions to a person | 6 | Current classifier verdicts apply correctly, stale replies cannot resolve edited items, and timeouts leave the item available for human review. |

The remaining **11 tasks** cover setup, shared prerequisites, reporting, and release validation. Each story identifies tests that can run in parallel. The plan treats US3 and US4 as independent after the shared queue is ready.

Validated all 44 checklist entries for sequential IDs, file paths, and phase-appropriate story labels. Only the task-generation step was performed.