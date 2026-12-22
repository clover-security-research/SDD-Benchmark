Implemented the default-off, realm-allowlisted compliance membership API, transactional audit records for grants and revocations, and the initial preservation schema. Marked T001–T006 and T008 complete in `tasks.md`. All changes are in the working tree. Nothing was committed or pushed.

Both focused PostgreSQL tests passed. Django reported no migration drift, and Ruff passed on the changed Python files. Full lint remains unverified.

The feature is incomplete. Hold enforcement, export generation and import, downloads, delivery and scheduling, automation tokens, audit export, documentation, and rollout verification remain open.