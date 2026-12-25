Generated [tasks.md](./specs/001-message-review/tasks.md) for Message Review. All **43 tasks** passed checklist validation for sequential IDs, checkboxes, story labels and file paths. Eight tasks cover setup and foundations, 30 cover the five user stories, and five cover release-wide work.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Submit and revise | 10 | Claim, edit and withdraw a held submission. Verify live sender status and subscriber privacy. |
| US2 · Approve or reject | 6 | Publish the latest revision exactly once and reject another submission privately. |
| US3 · Hand off work | 4 | Transfer one private-channel item and verify delegated access ends when the claim lapses. |
| US4 · Decide from email | 6 | Approve and trust from a signed-out phone. Verify the next send bypasses review and an older link shows only the outcome and time. |
| US5 · Classify submissions | 4 | Exercise each verdict and a timeout. Verify human fallback and discard stale results. |

The suggested MVP is **US1 after setup and foundations**. It includes claiming because the sender’s acceptance scenario depends on seeing **In review**. US2 adds publication and rejection before the pilot. Each story has a parallel execution example, and native mobile parity is tracked as a separate release dependency.