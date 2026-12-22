Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0001-image-verification-speckit-20261208-173420-78c859/specs/001-image-verification-policy/tasks.md) with 37 tasks. Verified that every task has a checkbox, sequential ID, file path, and the required story label where applicable.

| Scope | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Signed images and provenance | 11 | Admit qualifying digest-pinned Pods and deny invalid evidence or tag-only images under Enforce. Cover regular, init, and ephemeral containers. |
| US2 · Staged rollout | 4 | Submit the same violation under Audit, Warn, and Enforce. Stall verification to check deadline cancellation and Fail/Ignore outcomes. |
| US3 · Namespace trust | 5 | Verify the same digest in two namespaces with different keys, rotate one key set, and check that tenant edits preserve platform enforcement. |
| US4 · Keyless identity | 4 | Accept a trusted issuer/subject pair with log inclusion evidence. Reject mismatched pairs, untrusted chains, and missing proof. |
| Setup, foundation, and cross-cutting verification | 13 | |

The recommended MVP is the foundation plus US1, including verdict reuse. The checklist identifies parallel test work for every story and parallel implementation of matching, transport, and credential handling after the foundation is ready.