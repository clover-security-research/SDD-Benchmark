Implemented the job promotion feature in the working tree, including offline bundles, linked-controller transfers, protected approvals, rollback, auditing, CLI commands, and documentation.

**Verification passed**
- JDK 21 and 25 builds
- 11 core tests and 17 Jenkins harness tests on JDK 21
- Live HTTPS promotion and rollback trials
- Migration of 312 jobs with retained build history and secrets

**46 of 47 tasks are complete.** T047 remains open because the five-person usability trial and historical support-ticket baseline require unavailable external evidence. Automated acceptance results and the measurement procedure are recorded in `docs/job-promotion.adoc`.

All changes remain uncommitted in the working tree.