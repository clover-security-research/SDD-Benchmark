Partial implementation. **14 of 50 tasks are complete** and marked in `tasks.md`.

Implemented the API types and generated clients, enrollment, policy enforcement, request filing and review, CLI commands, and initial controller reconciliation.

All three binaries build. Focused unit tests, race-enabled tests, and real-etcd integration tests pass.

**Do not enable this feature in production.** Enrolled streams remain blocked because recording and session enforcement are unfinished. Delegated credentials, node debugging, and HA acceptance drills also remain incomplete.

Changes are uncommitted in the working tree.