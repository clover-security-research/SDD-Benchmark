Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0005-namespaced-admission-webhooks-speckit-20261222-092258-a0ab3e/specs/001-namespaced-admission-webhooks/tasks.md).

It contains **41 tasks**: US1 6, US2 5, US5 4, US3 5, US4 5; the remaining 16 cover Setup, Foundational work, and Polish. The task IDs are sequential, and all 41 task rows passed the checklist-format check. No extension hooks file was present.

| Story | Independent test criterion |
|---|---|
| US1 | Verify matching in owner, existing and newly created team namespaces; unrelated and excluded namespaces remain untouched, including Namespace updates. |
| US2 | Verify Service and HTTPS delivery, AdmissionReview contents, redirects, credential grants, and secret confidentiality. |
| US5 | Verify mutation order and reinvocation, final validation, preserved cluster controls, and requester-attributed audit without patch bytes. |
| US3 | Verify rejection and failure details, sanitized status, Events, and access without Secret permissions. |
| US4 | Verify configuration-local pause, automatic expiry, invalid-duration rejection, and continued cluster admission. |

**Parallel opportunities:** API options and feature-gate work; US1 matcher tests/index work and separate dispatchers; US2 transport and credential work; and separate US5, US3, and US4 implementation areas after their prerequisites.

**Suggested MVP:** Complete Setup and Foundational phases, then US1. US2 adds the destination and credential handling needed for end-to-end webhook delivery. No test suites were run; this turn generated and format-checked the task document only.