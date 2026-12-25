# Quickstart: Validation Guide

Prerequisites: JDK 17, Maven, repo checked out; see [data-model.md](data-model.md) and [contracts/](contracts/).

## Automated
```bash
mvn -pl core -am -DskipTests install -Dspotless.check.skip=false
mvn -pl core test -Dtest='jenkins.security.serviceaccount.**'
mvn -pl test test -Dtest='jenkins.security.serviceaccount.**'
```
Integration tests use `JenkinsRule`, a locally generated RSA/EC key pair, and a stub HTTP server for discovery/JWKS. Expected: all green.

## Manual / end-to-end (`mvn -pl war jetty:run` or `java -jar war/target/jenkins.war`)
1. Create a folder `team-payments` with a job. *Service accounts → New* `deployer`, grants Read/Build/Cancel. Expect id `team-payments/deployer`, no password field. (US1)
2. Create a static token; value shown once. `curl -u team-payments/deployer:$T -X POST $URL/job/team-payments/job/x/build` → 201; configure/other-folder → 403/404. (US1, SC-002)
3. As admin add the GitHub preset provider; save → keys retrieved or clear error. (US8)
4. Add rule Repository+Branch; run the exchange per [token-exchange](contracts/token-exchange.md) with a test-signed ID token. Expect 200 with token/expiry/account/rule; wrong audience/expired → 401; other repo → 403. (US2)
5. Exchange a `pull_request` token with only the `main` rule → 403; add PR rule with Limit to → narrowed token. (US3, SC-004)
6. Disable the account → next request with every token is 401; re-enable restores. Reduce scope / delete rule → next request reflects it. Restart controller → exchanged token still works. (US6, US7)
7. Exchange 256 times for one run → one distinct token. (SC-007)
8. Open History as a read-only user: claims and per-rule reasons visible, raw token hidden until expiry; re-test works. (US5)
9. Check log output contains no token text. (FR-038)
