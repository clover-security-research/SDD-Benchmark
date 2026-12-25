# Quickstart: Validation Scenarios

Prerequisites: JDK 17+, Maven, repo built (`mvn -pl war -am -DskipTests install` or per `CONTRIBUTING.md`). Two controllers are simulated by two `JenkinsRule` instances in tests; for manual runs start two `mvn -pl war jetty:run`-style instances on different ports and `JENKINS_HOME`s.

## Automated
```bash
mvn -pl core test -Dtest='jenkins.promotion.**'
mvn -pl test test -Dtest='jenkins.promotion.**,*BundleCommandTest,*PromotionRequestCommandTest'
```
Expected: all pass, including the permission matrix (SC-005), atomic-failure (SC-004), 312-job folder (SC-007).

## Manual scenarios
1. **Export/import with secrets (US1)**: Create job with password parameter + SCM password on A; side panel → Export bundle (passphrase). On B: folder → Import bundle; wrong passphrase is rejected; right passphrase shows one CREATE row, masked diff; Apply; build succeeds. See [contracts/http-api.md](contracts/http-api.md).
2. **Update keeps history**: re-import an edited bundle; row says UPDATE; build number and history unchanged.
3. **Atomic failure**: Import a bundle containing a job of an uninstalled plugin; apply fails and prior items are restored.
4. **Link and pull (US2)**: On B add source link to A (fingerprint shown). On A: Manage Jenkins → Promotion → Trusted controllers, accept B's fingerprint with scope. On B: Promote from… → A; apply. Replayed/aged requests are rejected.
5. **Protected folder (US3)**: Mark folder protected; import as user X → request open, nothing changed; X cannot approve; Y (Configure) approves; applied.
6. **Handoff (US4)**: On A, Promote to… → B; lands on B preview as the signed-in user; nothing applied until Apply is clicked.
7. **CLI/API (US5)**: see [contracts/cli.md](contracts/cli.md); `import-bundle -apply` into protected folder yields a request.
8. **History (US6)**: item → Promotion history; Item/Read user sees no diff.
