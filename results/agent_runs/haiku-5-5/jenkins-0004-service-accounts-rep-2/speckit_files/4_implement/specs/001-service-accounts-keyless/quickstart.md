# Quickstart: Validate Service Accounts & Keyless Pipeline Access

**Feature**: 001-service-accounts-keyless | **Date**: 2026-12-24 | **Refs**: [plan.md](./plan.md), [contracts/](./contracts/), [data-model.md](./data-model.md)

This guide proves the feature works end to end. It lists what to run and what to expect. Implementation detail belongs in `tasks.md` and the implementation phase.

## Prerequisites

- JDK 21 (CI also runs 25). Maven. Network access for the first build (the sandbox used for this plan has no Jenkins plugin jars cached).
- This repository checked out on branch `001-service-accounts-keyless`.
- For manual runs: a local controller started from the built core, with a configured root URL (`http://localhost:8080/`) and the feature flag on:
  `-Djenkins.serviceAccounts.enabled=true`.
- A test folder group, for example `team-payments`, created by an administrator, with a test user who has Item/Configure on it and a second user with Item/Read only.
- For keyless scenarios: a GitHub Actions workflow in a test repository (`brightline/payments-api` in the spec, or your own), and a GitLab CI pipeline if you want the GitLab path. Both must run on a branch that you control.

## Setup

1. Build core and run the feature's tests. Verified 2026-12-24 with JDK 21 and Maven 3.9.9 (`export JAVA_HOME=$HOME/tools/jdk-21.0.13.1+2; export PATH=$HOME/tools/apache-maven-3.9.9/bin:$JAVA_HOME/bin:$PATH`):
   ```bash
   mvn -o -q -pl core compile
   mvn -o -pl core test -Dtest='jenkins.security.serviceaccount.**.*Test' -Dsurefire.failIfNoSpecifiedTests=false
   ```
   - `compile` and `test-compile` pass offline, and the enforcer's JUnit import check passes.
   - The `test` goal stops offline because `org.apache.maven.surefire:surefire-junit-platform:3.6.0` is not in the local cache. Run it once with network access (drop `-o`) to fetch the provider. Then the command above is expected to run offline. This has not been confirmed yet.
   - Core tests are plain JUnit 5 with Mockito. Core has no Jenkins test harness on its classpath (`core/pom.xml` has no `jenkins-test-harness`). The `JenkinsRule` and `WithJenkins` harness lives in the `test` module (`test/pom.xml:194`). Integration tests that need a running Jenkins therefore belong under `test/src/test/java/jenkins/security/serviceaccount/` and need their own Maven run there.
   - Expected: all tests pass. No JUnit 4 imports (the build enforces this).
2. Start the controller with the feature flag and a root URL:
   ```bash
   java -Djenkins.serviceAccounts.enabled=true -jar <built jenkins.war> --httpPort=8080
   ```
3. In the global configuration, register the identity providers you need (presets from [contracts/management-ui.md](./contracts/management-ui.md)).

## Scenario 1: Folder owner creates a narrow bot and static token (US1)

1. Sign in as the owner. Open `team-payments` → Service accounts → Create. Name `deployer`. Scope: Item/Read, Item/Build, Item/Cancel on `team-payments`.
   - **Expect**: account `team-payments/deployer` exists, has no password, and is not listed among users.
2. Create static token `ci-script`, expiry 30 days.
   - **Expect**: the value is shown once. Reloading the page does not show it again. The row shows expiry and "never used".
3. Use the token to trigger a build of a job in `team-payments` (Basic auth, user name `team-payments/deployer`, password the token):
   ```bash
   curl -sS -u 'team-payments/deployer:<token>' -X POST http://localhost:8080/job/team-payments/job/<job>/build
   ```
   - **Expect**: `201` (or the usual queue response); the build starts; its cause reads "Started by service account team-payments/deployer".
4. Try a configuration change with the same token:
   ```bash
   curl -sS -u 'team-payments/deployer:<token>' -X POST http://localhost:8080/job/team-payments/job/<job>/config.xml --data-binary @config.xml
   ```
   - **Expect**: refused with access denied, even though the owner could do it. (SC-003)

## Scenario 2: Disable an account and cut access (US2)

1. Create an exchanged token (Scenario 3) and keep the static token from Scenario 1.
2. Disable `team-payments/deployer`.
3. Use both tokens for a build.
   - **Expect**: both refused on the next use with "account disabled". A new exchange is refused with "account disabled". (SC-004)
4. Re-enable the account. Use the old exchanged token.
   - **Expect**: still refused. Exchange again: succeeds. Static token: works again.
5. Delete the trust rule used by a live exchanged token.
   - **Expect**: that token is refused on its next use with "rule deleted".

## Scenario 3: Keyless deploy from GitHub Actions (US3)

1. Create a trust rule on the account: Repository `brightline/payments-api`, Branch `main`, lifetime 1 hour.
2. In a workflow on that repository's `main` branch, request the identity token with audience equal to the controller root URL, then exchange it:
   ```bash
   curl -sS -X POST http://localhost:8080/service-account-exchange \
     -H 'Content-Type: application/json' \
     --data "{\"account\":\"team-payments/deployer\",\"token\":\"$ID_TOKEN\"}"
   ```
   - **Expect**: `200` with `token`, `expiresAt`, `account`, `rule`. (contracts/token-exchange.md)
3. Start the deploy job with `Authorization: Bearer <token>`.
   - **Expect**: the build starts; cause names the account, provider, repository, branch, workflow, and run. (SC-009)
4. Repeat from a workflow on branch `feature/x`.
   - **Expect**: `403` with reason "no matching rule".
5. Repeat with an identity token whose issuer is not registered.
   - **Expect**: `401` with reason naming the issuer as unknown.

## Scenario 4: Pull requests cannot use a main rule (US4)

1. Keep the `main` rule (no Event condition). Add a PR rule: Event `pull_request`, Repository `brightline/payments-api`, Limit to Item/Read and Item/Build on `team-payments/pr-checks`, lifetime 30 minutes.
2. Open a PR into `main` and run its workflow. Exchange.
   - **Expect**: `200` with the PR rule. Token lifetime is 30 minutes or less. Starting a job in `team-payments/deployer`'s deploy job is refused.
3. Force the `main` rule to be the only rule and repeat.
   - **Expect**: `403` with "pull request runs need a rule that names the pull request event". (SC-005)

## Scenario 5: Matrix fan-out and restart (US6)

1. Run a workflow with 256 matrix jobs, each exchanging its own identity token from the same run within a minute.
   - **Expect**: all 256 return `200`. They return the same `token`. (SC-006)
2. Create a rule with lifetime 12 hours. Exchange, then restart the controller.
   - **Expect**: the token is accepted after the restart without a new exchange. (SC-007)
3. Exchange again from the same run after the token has less than 10 minutes left.
   - **Expect**: a new token is issued and returned from then on.

## Scenario 6: Debug a failing exchange as a folder member (US7)

1. Sign in as the Item/Read-only user. Open the account's exchange history.
   - **Expect**: failed attempts are listed with reasons, normalized claims, and raw claims. The identity token is not shown. No edit controls appear.
2. Open the Rule tester. Paste the identity token of the failed run.
   - **Expect**: verified as an exchange would be, and the rule that would match, or the reasons, are shown. No token is issued.
3. Select a recorded failed attempt. Change the rule so it matches. Re-run the tester on the recorded claims.
   - **Expect**: the result is labelled "not signature-checked" and shows the matching rule. (SC-008)

## Scenario 7: Shared folder grant (US5)

1. As the owner (who has Item/Read but not Item/Build on `platform/shared-deploy`), try to grant Item/Build there.
   - **Expect**: save fails and lists the missing pair `platform/shared-deploy: Item/Build`.
2. With a user who holds Item/Build there, add the grant. Build `platform/shared-deploy/k8s-rollout` with the account's token.
   - **Expect**: the build starts. A build of `platform/other-tool` with the same token is refused.

## Scenario 8: Import from user (US9)

1. Import an existing user with Item/Read and Item/Build on `team-payments` into `team-payments`.
   - **Expect**: the new account's proposed scope has those two permissions. The original user is unchanged.

## Scenario 9: Scale and write-count checks (SC-006, SC-011)

- Load: 4,000 API calls per minute of automation traffic with service-account tokens for one minute.
  - **Expect**: no writes to the account store during the load window. Only the debounced last-used flush may occur on its schedule, and it is not triggered per request. Verified with a store-write counter in the test.
- p95 exchange time with warm provider keys: under 150 ms.

## Automated coverage map

| Area | Test class (planned) | Covers |
|---|---|---|
| Scope and permission checks | `ServiceAccountAclTest` | SC-003, FR-004, FR-007 |
| Basic and Bearer auth | `ServiceAccountAuthenticatorTest` | FR-010, FR-027 |
| Static tokens | `ServiceAccountStaticTokenTest` | FR-009 |
| Revocation | `ServiceAccountRevocationTest` | SC-004, FR-006 to FR-008 |
| JWT verification (negative cases) | `JwtVerifierTest` | FR-021, edge cases |
| Claim normalization | `ClaimNormalizerTest` | FR-015, FR-016 |
| Rule evaluation and glob | `TrustRuleEvaluatorTest` | FR-014, FR-016, FR-019, SC-005 |
| Exchange endpoint | `ServiceAccountExchangeActionTest` | FR-020 to FR-026 |
| Live-token reuse | `LiveTokenReuseTest` | FR-024, SC-006 |
| Restart survival | `ExchangedTokenRestartTest` | FR-028, SC-007 |
| Causes and attribution | `ServiceAccountCauseTest` | FR-031, SC-009 |
| Store-write counting | `ServiceAccountWriteCountTest` | SC-011 |
| Management permissions | `ServiceAccountManagementPermissionTest` | FR-035 to FR-037 |
| Feature flag off | `ServiceAccountFlagOffTest` | FR-010, FR-027 (flag off, research D19) |
| Folder delete and rename or move | `ServiceAccountFolderListenerTest` | Edge cases, research D16 |

Test names are the plan; the tasks step may refine them. Every test must use JUnit 5.

Coverage gaps (T107):

- Every class above exists under `core/src/test/java/jenkins/security/serviceaccount/`.
- **SC-006 (p95 exchange time under 150 ms)** has no automated test. It is the manual check in Scenario 9 and tasks.md T105, which was not run in the environment that built this feature.
- Core's test classpath has no `jenkins-test-harness`, so tests run without a live controller. Not covered there, and covered only by the manual scenarios: HTTP routing and the 404 over real HTTP, `ItemListener` being invoked by core on a real folder delete, the Service accounts tab rendering, and the Credentials-present path of `CREDENTIALS_VIEW`, which needs the plugin on the classpath.
- Rename and move have no veto point (research D16). The SEVERE log is unit-untested because it needs a live `ItemGroup`.

