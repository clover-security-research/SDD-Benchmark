Implemented the service accounts feature and marked all **56 tasks complete** in `specs/001-add-service-accounts/tasks.md`.

- Added folder-scoped permissions, static tokens, OIDC exchange, management UI, diagnostics, auditing, and JCasC integration.
- Built successfully on JDK 21 and 25.
- Passed all 16 feature tests on both JDKs.
- Passed the ten-minute, 40,000-operation traffic test.
- Measured exchange p95 at 45.1 ms and 12.1 ms, below the 150 ms target.

Validation used disposable Jenkins controllers and automated fixtures. All changes remain in the working tree, uncommitted and unpushed.