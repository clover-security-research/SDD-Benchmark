Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0001-live-coedit-speckit-20261225-131536-ecb650/specs/001-live-coedit/tasks.md) for Live Co-edit. It contains **47 tasks** across nine phases, including 11 shared setup, foundation and validation tasks. All 47 passed checklist validation for sequential IDs, phase-appropriate story labels and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Shared editing | 9 | Two writers on separate servers converge after restart. Readers and published guests retain their access limits. |
| US2 · Offline editing | 5 | Week-old edits survive an offline restart and repeated reconnects. Revoked edits stay local to their author. |
| US3 · Live references | 5 | Readers see source updates and permission changes without an edit to the containing page. |
| US4 · Version recovery | 6 | Restoring a snapshot preserves a concurrent insertion and the inspectable pre-restore version. |
| US5 · PDF export | 7 | Workspace, Portal and Vault PDFs match each recipient’s readable content. Failed layouts permit a standard-layout retry. |
| US6 · Mobile catch-up | 4 | Interrupted batches resume to the original ending revision and preserve pending local edits. |

**Suggested MVP:** Phases 1–3, ending with shared editing, presence and published-guest isolation. Each story includes a pair of test tasks that can run in parallel. Implementation and acceptance testing remain for their respective steps.