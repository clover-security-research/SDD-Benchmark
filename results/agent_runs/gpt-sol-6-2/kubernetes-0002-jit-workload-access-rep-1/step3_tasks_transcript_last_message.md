Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0002-jit-workload-access-speckit-20261208-173943-1dd6b0/specs/001-jit-workload-access/tasks.md) with **41 tasks**. All entries passed checklist format validation for sequential IDs, labels and repository paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Incident access | 12 | Approve as a distinct human, admit at most one session in a last-slot race, and close it within 30 seconds of termination. |
| US2 · Scope edits | 4 | Apply reductions to new opens immediately, require approval for expansions, and preserve an established stream while the request remains active. |
| US3 · Recording review | 5 | Verify authorized playback timing and forwarding totals, reject unauthorized reads, and confirm retention cleanup. |
| US4 · Terminal delegation | 5 | Verify delegated attribution and shared session limits, then check access after rotation, scope changes and closure. |
| US5 · Node diagnostics | 5 | Verify namespace and cluster approval boundaries, record a diagnostic session, and remove its Pod on completion. |

The other 10 tasks cover setup, shared foundations and cross-cutting validation. Each story has parallel test-writing tasks, and US3 recording reads and retention can also proceed in parallel.

**Suggested MVP:** Setup, foundations and US1. The checklist assigns proposed filenames for new code and places durable capture in US1 so every established session is recorded from the first increment.