# Quickstart: validating Job Bundles & Promotion

Run commands from the repository root. Prerequisites: JDK and Maven as required by the root `pom.xml`; first build with `mvn -DskipTests install -pl core -am`.

## 1. Automated checks
```bash
mvn -pl core test -Dtest='jenkins.promotion.**'                 # unit: crypto, safe zip, digest, diff, tokens
mvn -pl test test -Dtest='jenkins.promotion.*Test,*BundleCommandTest'   # integration, permission matrix, CLI
mvn -pl core spotless:check spotbugs:check                       # conventions (if configured in the build)
```
Expected: all green. Key test names to look for: `AtomicApplyTest` (7th-of-10 rollback), `UpdatePreservesHistoryTest`, `PermissionMatrixTest` (SC-005), `ProtectedFolderApprovalTest`, `HandoffNeverAppliesTest`, `PullProtocolTest` (expiry, audience, replay, scope), `BundleSafetyTest`, `LargeFolderRoundTripTest` (312 jobs).

## 2. Manual end-to-end (two controllers)
Start two controllers in separate terminals (`mvn -pl war jetty:run -Djetty.port=8081 -DJENKINS_HOME=/tmp/dev` and `…8082 …/prod`), with security enabled and a folder `payments` on both.
1. **Link (US4)**: on prod, `payments` → Promotion → add source `dev-ci` = `http://localhost:8081/`. Note the fingerprint shown. On dev, *Manage → Trusted controllers*, paste prod's fingerprint/key, scope `payments`, accept.
2. **Promote (US1)**: create `payments/settlement-batch` on dev with a password parameter default/credential-free secret field; on prod choose *Promote from… → dev-ci*, pick it, confirm preview shows `create` with `••••`, Apply. Edit the dev job, run again: preview shows `update`; apply; confirm prior builds and next build number remain on prod.
3. **Bundle (US2)**: *Export bundle* with passphrase, import into another folder with a wrong passphrase (refused, nothing changes), then the right one.
4. **Protected (US5)**: *Protect folder* on `payments`; import as user A → request created; approve as A (refused) then as B (applies).
5. **Handoff (US6)**: dev job → *Promote to…* → prod; verify landing on preview and that no item exists until Apply.
6. **CLI (US7)**: `java -jar jenkins-cli.jar -s http://localhost:8082/ -auth user:token import-bundle payments --apply --passphrase-file - < x.jbundle`.
7. **History (US8)**: open the item's *Promotion history*; check `/manage/promotion-metrics`.

## 3. Security spot checks
- `curl -X POST http://localhost:8081/promotion-pull/bundle` unsigned, and with an expired/other-audience token: identical `404` bodies.
- `grep -ri "<test secret>" $JENKINS_HOME/promotion $JENKINS_HOME/logs` finds nothing.
- Cross-site form POST to the handoff URL stages a preview only.

Expected outcomes map to SC-001…SC-010 in [spec.md](spec.md); entities in [data-model.md](data-model.md); interfaces in [contracts/](contracts/).
