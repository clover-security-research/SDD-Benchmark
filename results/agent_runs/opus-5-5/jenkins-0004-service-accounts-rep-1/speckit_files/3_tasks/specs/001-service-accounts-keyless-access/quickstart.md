# Quickstart & Validation Guide: Service Accounts & Keyless Pipeline Access

How to prove the feature works end to end. Interfaces: [contracts/](./contracts/); entities:
[data-model.md](./data-model.md); design decisions: [research.md](./research.md).

## Prerequisites

- JDK 21, Maven 3.9+, Node toolchain is installed by the build (see `CONTRIBUTING.md`).
- Build: `mvn -am -pl war,bom -Pquick-build clean install` (add `-Dmaven.test.skip=false` if you will run tests afterwards).
- For manual checks: `mvn -pl war hpi:run` → `http://localhost:8080/jenkins/`, with the CloudBees Folders
  plugin installed and, for keyless checks, a controller reachable over HTTPS by GitHub/GitLab
  (or use the automated tests, which use a fake JWKS source and a test ID-token signer).
- Feature flag during development milestones:
  `-Djenkins.security.serviceaccounts.ServiceAccounts.enabled=true`.
- Set **Manage Jenkins » System » Jenkins URL** (exchange is refused without it).

## Automated validation

```sh
# unit tests (claim normalization, globs, rule evaluation, JWS/JWKS verification, token codec, scope math)
mvn -pl core test -Dtest='jenkins.security.serviceaccounts.**'

# integration & security tests (JenkinsRule)
mvn -pl test test -Dtest='jenkins.security.serviceaccounts.**'

# UI helpers and lint
yarn test && yarn lint
mvn spotless:check
```

Expected: all green. Integration test classes map to user stories:

| Test class (test module) | Proves |
|--------------------------|--------|
| `FolderOwnerServiceAccountTest` | US1 AS1–AS6, FR-001–FR-013, SC-001/SC-003 |
| `KeylessExchangeTest` | US2 AS1–AS6, FR-025–FR-030 |
| `RevocationTest` | US3 AS1–AS6, FR-006/007/011/032, SC-005 |
| `PullRequestIsolationTest` | US4 AS1–AS5, FR-022, SC-004 |
| `ExchangeHistoryAndTesterTest` | US5 AS1–AS5, FR-035–FR-037 |
| `WorkloadIdentityProvidersTest` | US6 AS1–AS4, FR-014–FR-018 |
| `ExchangeConcurrencyTest`, `ExchangedTokenRestartTest` | US7, SC-008/SC-009 |
| `ServiceAccountImportTest` | US8, FR-040 |
| `ServiceAccountSecurityTest` | edge cases: session/crumb, realm-name collision, legacy tokens, impersonation, folder rename/delete, alg tricks, unknown kid rate limit |
| `ServiceAccountScopeEnforcementTest`, `ServiceAccountCliTest` | SC-002 across remote API, build triggers, CLI over HTTP and WebSocket |
| `HotPathIoTest` | SC-010: 4,000 authenticated calls, 0 `XmlFile` reads/writes, 0 `SaveableListener` events |
| `ExchangeLatencyTest` (`@Tag("performance")`, not in default CI) | SC-007: p95 < 150 ms with cached keys |
| `ServiceAccountsCasCTest` (with configuration-as-code test dependency) | FR-039 import/export, deferred folder reconciliation |

## Manual scenarios

Use `JENKINS=http://localhost:8080/jenkins`. Configure security with *Matrix-based* or the test
`MockAuthorizationStrategy`, users `dana` (Item/Configure+Read+Build+Cancel on `team-payments`,
Item/Read+Build on `platform/shared-deploy`), `priya` (Item/Read on `team-payments`), `admin`.

### 1. Scoped account with static token (US1)

1. As `dana`, open `team-payments` » **Service accounts** » **New**: name `deployer`, Item/Read, Build,
   Cancel on `team-payments`; **Add folder** `platform/shared-deploy` with Item/Read, Build. Save.
   Expected: account `team-payments/deployer`; no admin involved.
2. Try adding Item/Configure on `platform/shared-deploy`. Expected: save fails listing
   "Item/Configure on platform/shared-deploy".
3. **Static tokens » Create** `cron`, 30 days. Copy the value (shown once). Reload — value is gone.
4. Checks (`T` = value):
   ```sh
   curl -u 'team-payments/deployer:T' -X POST $JENKINS/job/team-payments/job/deploy/build          # 201
   curl -H "Authorization: Bearer T" -X POST $JENKINS/job/platform/job/shared-deploy/job/k8s-rollout/build  # 201
   curl -u 'team-payments/deployer:T' $JENKINS/job/team-payments/job/deploy/config.xml              # 403
   curl -u 'team-payments/deployer:T' $JENKINS/job/team-other/job/x/api/json                        # 404
   curl -u 'team-payments/deployer:T' $JENKINS/manage/                                              # 403
   java -jar jenkins-cli.jar -s $JENKINS -webSocket -auth 'team-payments/deployer:T' build team-payments/deploy  # ok
   ```
   Build page shows "Started by service account team-payments/deployer".

### 2. Providers and keyless exchange (US6, US2)

1. As `admin`: **Manage Jenkins » Security » Workload identity providers** » add *GitHub Actions* and
   *GitLab.com* presets; Save. Expected: status "keys fetched" (or a clear error); controller max 12 h.
2. As `dana`: account `deployer` » **Trust rules** » add `main-deploy` (providers: GitHub Actions;
   Repository `brightline/payments-api`; Branch `main`).
3. From a GitHub workflow on `main` run the snippet in
   [contracts/token-exchange-api.md](./contracts/token-exchange-api.md). Expected: JSON with `token`,
   `expiresAt`, `account`, `rule: main-deploy`; deploy build cause shows provider, repository, branch,
   workflow and run id.
4. Same workflow on `feature/x`, or from another repository: `403 no_matching_rule`.
5. Re-run the same step with the same ID token: succeeds again.
6. Wrong audience / expired token: `401 audience_mismatch` / `401 token_expired`.

### 3. Turn-off (US3)

With a static token and an exchanged token in hand: **Disable** → both get 401 and exchange gets 403;
**Enable** → static works, old exchanged token still 401, new exchange works. Remove Item/Build from the
scope → next build call with the exchanged token gets 403. Delete rule `main-deploy` → exchanged token
gets 401. Revoke static token `cron` → 401; other static tokens still work.

### 4. Pull requests (US4)

Add `pr-checks` (Event `pull_request`, Limit to Item/Read+Build on `team-payments/pr-checks`, 30 min).
A PR workflow targeting `main` gets `rule: pr-checks`; using the token on `team-payments/deploy` → 403.
Delete `pr-checks`: PR exchange → `403 no_matching_rule`. A GitLab merge-request pipeline behaves the same.

### 5. History and tester (US5)

As `priya`: account » **Exchange history** shows the failed attempt with per-rule reasons, normalized
and decoded claims, no signature; **Rule tester** with that entry shows the matching rule (labelled
"signature verified at the time of the original attempt"); no new history entry; create/edit/disable/
token controls are absent; POSTing to them returns 403.

### 6. Scale and restart (US7)

`ExchangeConcurrencyTest` (256 parallel exchanges, all 200, few distinct tokens). Manually: obtain a
token from a rule with 12 h lifetime, restart Jenkins (`$JENKINS/safeRestart`), reuse token → 200.

### 7. Import (US8)

As `admin`: **Manage Jenkins » Service Accounts » Import from user** `deploy-bot` → `team-payments`.
Proposed scope contains only item permissions `deploy-bot` holds there (no Overall/Administer). Save;
`deploy-bot` user, its API tokens and permissions are unchanged.

## Done criteria

All automated tests above pass; manual scenarios 1–7 behave as stated; `mvn spotless:check`,
`yarn lint` clean; security-team review of research R-9–R-13 completed.
