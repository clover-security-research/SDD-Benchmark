# Quickstart: Validating the Feature

Prerequisites: JDK 17, Maven; repo built once (`mvn -DskipTests install -pl core,test -am` or the repo's usual quick build). Folder tests need the `cloudbees-folder` test dependency already present in `test/pom.xml`.

## 1. Automated validation
```bash
mvn -pl core test -Dtest='jenkins.security.serviceaccount.**.*Test'
mvn -pl test test -Dtest='jenkins.security.serviceaccount.**.*Test'
```
Expected: green suites covering: scope enforcement (US1), exchange + negative token cases (US2), PR invariant across both providers (US3, SC-004), live revocation (US4), shared-folder grants + save-time checks (US5), history/tester visibility (US6), mirrored repos (US7), restart + 256-way concurrent exchange (US8), build causes (US9), provider validation / JCasC (US10), no config writes under load (SC-008).

## 2. Manual end-to-end (dev controller)
1. `mvn -pl war jetty:run` (or the repo's `-Pquick-build` + `java -jar war/target/jenkins.war`); sign in as admin.
2. *Manage Jenkins » Security » Workload identity providers*: click **GitHub Actions** preset (needs network, or use the test JWKS server from the integration tests).
3. Create folder `team-payments`, open **Service accounts**, create `deployer` with Read/Build/Cancel; create a static token.
4. `curl -u 'team-payments/deployer:<token>' http://localhost:8080/job/team-payments/job/x/build -X POST` → 201; `…/configure`-type request → 403.
5. Add rule (Repository `brightline/payments-api`, Branch `main`); post an identity token per [contracts/exchange-endpoint.md](contracts/exchange-endpoint.md); use the returned token as bearer.
6. Disable the account; repeat step 4/5 calls → 401/403 immediately.
7. Check **Exchange history**, **Rule tester**, build cause (US6, US9).
