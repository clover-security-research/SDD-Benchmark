Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0006-workload-identity-federation-speckit-20261209-070339-cfb2d0/specs/001-workload-identity-federation/tasks.md) with 39 dependency-ordered tasks. All tasks passed checklist validation for sequential IDs, phase-appropriate story labels, and file paths.

| Story | Tasks | Independent validation |
|---|---:|---|
| US1 · CI deployment | 13 | Deploy to two clusters with the default audience. Verify scoped permissions, token rejection, and revocation within 60 seconds. |
| US2 · Delegated consent | 5 | Approve two targets, reject an unapproved third, and withdraw one approval while the other remains active. |
| US3 · Build-cluster deployment | 3 | Authenticate with a build-cluster ServiceAccount token and verify incumbent authenticator precedence. |
| US4 · Claim mappings | 2 | Verify approved group bindings work and reserved or unapproved outputs are rejected. |
| US5 · Diagnostics and audit | 6 | Diagnose seeded issuer failures, verify audit attribution, and check the latest 20 successful subjects. |

The remaining 10 tasks cover setup, foundational work, and final validation. Parallel opportunities include API types and storage work, issuer retrieval and verification, and tests in separate suites.

The suggested MVP is setup, foundational work, and US1. I placed shared bearer authentication in US1 and used US3 to validate that path with build-cluster credentials.