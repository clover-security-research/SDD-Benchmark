Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0005-namespaced-admission-webhooks-speckit-20261209-065238-9203a5/specs/001-namespaced-admission-webhooks/tasks.md) with **35 tasks**. All tasks passed checklist validation for sequential IDs, story labels, and file paths.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 — Enforce team policy | 4 | Verify team validation across two member namespaces and authorized membership changes, with zero calls to unrelated or excluded namespaces. |
| US2 — Apply team defaults | 4 | Verify platform-first mutation, reinvocation, final-object validation, and atomic rejection of protected Namespace patches. |
| US3 — Use a hosted policy engine | 4 | Verify authorized bearer delivery, redirects, revocation, and rotation, with zero payload or credential delivery to unauthorized receivers. |
| US4 — Diagnose and recover | 8 | Verify safe diagnostics, scoped pause, continued enforcement by independent rules, and resumption on expiry or clear. |

The remaining 15 tasks cover setup, shared foundations, and cross-cutting validation. Each story identifies test tasks that can run in parallel. The MVP checkpoint is setup, foundation, and US1 with a destination-authorized HTTPS reviewer that needs no bearer credential.

The checklist assigns proposed file paths for new code and uses qualified names for fields the data model describes in prose. Only task generation was performed.