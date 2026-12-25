# Quickstart: Validation Scenarios

Prerequisites: JDK 17+, Maven; build with `mvn -pl core,test -am -DskipTests install` then run the tests below. Contracts: [http-api.md](contracts/http-api.md), [cli.md](contracts/cli.md), [bundle-format.md](contracts/bundle-format.md). Entities: [data-model.md](data-model.md).

## Automated
```bash
mvn -pl core test -Dtest='jenkins.promotion.**'
mvn -pl test test -Dtest='jenkins.promotion.**'
```
Expected: all pass, including the permission matrix (SC-004), rollback (SC-006), history preservation (SC-003) and 312-job nested folder (SC-007) tests.

## Manual (two controllers)
1. `mvn -pl war jetty:run -Djetty.port=8080` (`JENKINS_HOME=/tmp/dev`) and a second on 8081 (`/tmp/prod`).
2. **US1**: On dev, create a job with a password parameter and SCM password; Export with passphrase `x`. On prod, folder → Import, upload, wrong passphrase refused; correct one shows "create", `••••`; Apply; build succeeds.
3. **US2**: Build the job on prod, change dev config, re-import → "update"; build history and next build number remain; identical re-import → "unchanged".
4. **US3**: On prod folder add source `http://localhost:8080/`, compare fingerprints; on dev Manage Jenkins → Controller promotion accept prod's fingerprint and expose a folder; on prod Promote from… → browse, preview, Apply. Wrong-URL/SSO URL shows status + excerpt; `http://169.254.169.254/` refused.
5. **US4**: On dev, Promote to… prod; confirm landing on preview, nothing changed until Apply; cross-site form post yields preview only.
6. **US5**: Mark prod folder protected; import as A → request; A approving refused; B approves → applied; change source between preview and approval → returns to open.
7. **US6**: `java -jar jenkins-cli.jar -auth u:token export-bundle ... | import-bundle prodfolder --apply`; `inspect-bundle` offline.
8. **US7**: Open Promotion history on an imported job as read-only and extended-read users.
