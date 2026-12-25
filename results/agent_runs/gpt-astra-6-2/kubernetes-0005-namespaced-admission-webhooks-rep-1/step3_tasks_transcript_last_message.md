Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0005-namespaced-admission-webhooks-speckit-20261224-205207-4d3d88/specs/001-namespaced-admission-webhooks/tasks.md) with **40 tasks** for Namespaced Admission Webhooks. The suggested MVP is setup, foundation and US1, covering T001–T021.

| Story | Tasks | Independent acceptance criterion |
|---|---:|---|
| US1 · Team validation | 8 | A Team validator enforces policy on the first matching request in a new team namespace. A default validator stays local, and unrelated namespaces receive no calls. |
| US2 · Team mutation | 5 | The team mutator sees platform defaults, validators see the final object, and a patch touching a protected Namespace field is rejected in full. |
| US4 · Diagnostics and recovery | 8 | A developer can identify the rejecting hook. A 15-minute pause takes effect across replicas, other policies continue, and enforcement resumes at expiry. |
| US3 · Hosted policy service | 4 | An approved redirect receives an authenticated review, token rotation takes effect within five minutes, and an unapproved destination receives no request. |

The remaining 15 tasks cover setup, foundation and final verification. US4 precedes US3 because recovery is P1 and hosted services are P2. The plan identifies five parallel task pairs, one in setup and one per story.

Validated all 40 checklist entries for sequential IDs, checkbox format, phase-appropriate labels and file paths. No extension hooks were configured.