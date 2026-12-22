Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0005-legal-hold-speckit-20261209-052935-88695a/specs/001-legal-hold-ediscovery/tasks.md) with **52 dependency-ordered tasks**. All tasks passed checklist validation for sequential IDs, story labels, and file paths. New implementation filenames are proposed targets.

| Story | Tasks | Independent verification |
|---|---:|---|
| US1 · Confidential cases | 6 | Compare access for owners, guests, unrelated managers, and admins. Replay saved links after membership removal. |
| US2 · Holds and notices | 12 | Verify preserved bytes after overwrite and deletion, then check notices, overlapping holds, and cleanup. |
| US3 · Search and review | 8 | Verify grouped results and partial coverage, reopen references after deleting results, and check tag isolation. |
| US4 · Export and delivery | 9 | Verify ZIP contents and checksums, approved delivery, retry behavior, and revocation. |
| US5 · Closure and history | 5 | Verify hold release, read-only access, logged downloads, and audit retention after deletion. |

The remaining **12 tasks** cover setup, foundation, and cross-cutting validation. Parallel work includes separate test suites, expiry and notice components, source adapters, and ZIP collection alongside destination policy.

**Suggested MVP** — US1 for confidential case creation and staffing. Complete US2 before using the feature for preservation.