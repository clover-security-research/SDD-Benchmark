# Quickstart & Validation Guide: Service Accounts & Keyless Pipeline Access

**Feature**: `001-service-accounts-keyless-access` | **Plan**: [plan.md](plan.md)

This guide proves the feature works end to end. Interfaces are defined in [contracts/](contracts/), and entities and validation in [data-model.md](data-model.md).

## Prerequisites

- JDK 21 or 25, and Maven 3.9.6+ (see `CONTRIBUTING.md`).
- A build of this branch:

  ```sh
  mvn -am -pl war,bom -Pquick-build clean install
  ```
- For the manual walk-through, the Folders plugin (`cloudbees-folder`) installed in the development instance. Automated tests use `MockFolder` from `jenkins-test-harness` instead.

## 1. Automated validation

| Scope | Command | Proves |
|---|---|---|
| Unit tests (verifier, claim mapping, globs, rule evaluation, token codec, scope intersection) | `mvn -pl core test -Dtest='jenkins.security.serviceaccounts.**.*Test'` | FR-026, FR-028, FR-032, FR-034, D1, D4, D5, R9 negative cases (alg `none`/`HS256`, wrong key type, `crit`, type-confused claims, skew) |
| Functional tests | `mvn -pl test test -Dtest='jenkins.security.serviceaccounts.**.*Test'` | US1–US11 acceptance scenarios (one test class per story; see the table below) |
| Restart survival | `mvn -pl test test -Dtest=ServiceAccountRestartTest` | SC-009, FR-037 persistence (uses `JenkinsSessionExtension`) |
| Regression: existing auth | `mvn -pl test test -Dtest='BasicHeaderProcessorTest,BasicHeaderApiTokenAuthenticatorTest,ApiTokenPropertyTest,ApiCrumbExclusionTest'` | FR-051 (human users and API tokens unchanged) |
| Formatting and static checks | `mvn -pl core spotless:check spotbugs:check` | Repository conventions |
| Frontend | `yarn lint` | JS for the service-accounts pages |

The functional tests serve a **test OIDC issuer** from the `JenkinsRule` itself: a `@TestExtension` `UnprotectedRootAction` exposing discovery and JWKS, signing tokens with a generated RSA or EC key. They set `WorkloadIdentityProvider.ALLOW_INSECURE_ISSUER_FOR_TESTS = true` so the issuer can be `http://localhost`. Folders are `MockFolder`s, and permissions come from `MockAuthorizationStrategy`.

**Expected functional test classes and the scenarios they cover**:

| Test class | Scenarios |
|---|---|
| `ServiceAccountStaticTokenTest` | US1-1…7, FR-018 over REST, `/build`, CLI `-http` and `-webSocket` (`-auth` and `-bearer`) |
| `ServiceAccountSharedFolderTest` | US2-1…4, D2 |
| `TokenExchangeTest` | US3-1…6, FR-031, FR-032, FR-045 response codes ([contracts/exchange-api.md](contracts/exchange-api.md)) |
| `PullRequestRuleTest` | US4-1…4, D1, D4 |
| `ServiceAccountRevocationTest` | US5-1…6, D6 |
| `ExchangeHistoryAndTesterTest` | US6-1…5, D3 (asserts no entry or page contains the signature segment or the compact JWT) |
| `MirroredProvidersTest` | US7-1…3, D5 |
| `MatrixFanOutTest` | US8-1, 2, 4 (256 parallel exchanges → 1 distinct token), SC-007 |
| `WorkloadIdentityConfigurationTest` | US9-1…6, FR-022 rate limit |
| `ServiceAccountImportTest` | US10-1, 2 |
| `ServiceAccountsCascModelTest` | US11 data-binding round trip and invalid-permission rejection |
| `ServiceAccountReservedIdTest` | D7, D8, FR-004, FR-015 |
| `ServiceAccountFolderLifecycleTest` | FR-009 rename, move and delete edge cases |
| `ServiceAccountHotPathTest` | SC-008: 4,000 token-authenticated calls with an `XmlFile` read/write probe. Expects 0 reads and writes. |

## 2. Manual end-to-end walk-through

Start the development instance:

```sh
mvn -pl war hpi:run
```

Then set **Manage Jenkins » System » Jenkins URL** to `http://localhost:8080/jenkins/`. Without it, exchanges return `503 root_url_not_configured` (US3-6).

### 2.1 Service account with a static token (US1, US2)

1. As an administrator, create folders `team-payments` (with a freestyle job `deploy-api`), `team-hr` (job `payroll`) and `platform/shared-deploy` (job `k8s-rollout`).
2. Open `team-payments` » **Service accounts** » *New*. Create `deployer` with Item/Read, Item/Build and Item/Cancel, then *Add folder* `platform/shared-deploy` with Item/Read and Item/Build.
3. Under *Static tokens*, create `cron` with a 30-day expiry and copy the value. Check that a 91-day expiry, or no expiry, is refused.
4. Verify:

   ```sh
   T=<value>; ID=team-payments/deployer; J=http://localhost:8080/jenkins
   curl -u "$ID:$T" -X POST $J/job/team-payments/job/deploy-api/build -o /dev/null -w '%{http_code}\n'        # 201
   curl -H "Authorization: Bearer $T" -X POST $J/job/platform/job/shared-deploy/job/k8s-rollout/build -w '%{http_code}\n'  # 201
   curl -u "$ID:$T" -X POST $J/job/team-payments/job/deploy-api/config.xml --data-binary @/dev/null -w '%{http_code}\n'  # 403
   curl -u "$ID:$T" $J/job/team-hr/job/payroll/api/json -w '%{http_code}\n'                                    # 404
   java -jar war/target/jenkins/WEB-INF/lib/cli-*.jar -s $J -webSocket -bearer "$T" list-jobs team-payments    # lists deploy-api
   ```
5. Open the triggered build. It should read *"Started by service account team-payments/deployer (static token cron)"*.
6. Open `platform/shared-deploy` » **Service accounts**. The *External access* section lists `team-payments/deployer — Item/Read, Item/Build`, with *Remove*.

### 2.2 Keyless exchange (US3, US4, US6)

There are two ways to do this:
- **Real GitHub**: register the *GitHub Actions* preset under **Manage Jenkins » Security » Workload identity providers**. The Jenkins URL must be publicly reachable over https. Use the workflow in [contracts/exchange-api.md](contracts/exchange-api.md#example-github-actions).
- **Local**: the steps below are covered automatically by `TokenExchangeTest`, `PullRequestRuleTest` and `ExchangeHistoryAndTesterTest`, using the test issuer. To step through them interactively, run one of these tests with `-Dmaven.surefire.debug` and set a breakpoint after the issuer is registered.

Steps:
1. On `team-payments/deployer`, add rule `deploy-main` (providers *GitHub Actions*, repository `brightline/payments-api`, branch `main`).
2. Exchange a `push` / `refs/heads/main` token. Expect `200` with `token` starting with `jsa_`. Trigger a build with `Authorization: Bearer` and check that its cause shows the provider, repository, branch, workflow and run.
3. Exchange a `pull_request` token whose `base_ref` is `main`. Expect `403 no_matching_rule`. In *Exchange history*, the reason is "pull-request event requires a rule that selects pull requests".
4. Add rule `pr-checks` (event `pull_request`, *Limit to* `team-payments/pr-checks` with Read and Build, 30 min). Re-exchange: you get a different token that can build `team-payments/pr-checks/*` and gets `403` on `deploy-api`.
5. As a read-only user, open *Exchange history*. Claims are visible, but no signature or compact token appears anywhere, including the page source. *Re-test against current rules* now shows `pr-checks`. Paste a fresh ID token into the *Rule tester*: you get a result, and *Active tokens* is unchanged.

### 2.3 Immediate cut-off (US5)

With a live static token and a live exchanged token, do each of the following and re-run the earlier `curl`:
- *Disable* the account → `401` for both tokens.
- *Enable* → the static token works again, the exchanged one doesn't.
- Remove Item/Build from the scope → `403` on build.
- Delete rule `deploy-main` → `401` for tokens issued through it.
- *Revoke active tokens* → `401` for all exchanged tokens. A new exchange mints a fresh one.

None of these needs a restart.

### 2.4 Restart survival (US8-3)

Set the controller maximum to 12 h and the rule lifetime to 12 h, and exchange. Restart the instance (`Ctrl-C`, then `mvn -pl war hpi:run`). The same token still triggers builds. *Active tokens* is empty after the restart, which is expected.

## 3. Expected outcomes checklist

- [ ] All automated test commands in §1 pass.
- [ ] No page, API response, log line above FINE, or history entry contains a token value, token hash, or ID-token signature.
- [ ] Human users, their API tokens, and the configured authorization strategy behave exactly as before (regression suite in §1).
- [ ] Removing the Jenkins URL makes every exchange fail with `root_url_not_configured`.
