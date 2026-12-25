# Quickstart: Validating Service Accounts & Keyless Access

Checks that prove the feature works end to end. Behaviour is defined in the [contracts](./contracts/) and [data model](./data-model.md).

## Prerequisites

- JDK 21 or 25, Maven 3.9.6+
- For manual checks: the Folders plugin and an authorization strategy with per-folder permissions (for example Matrix Authorization)
- While the feature is in development: `-Djenkins.security.serviceaccounts.ServiceAccounts.enabled=true`

## Automated checks

```sh
# Build
mvn -am -pl war,bom -Pquick-build clean install

# Unit tests: matcher, claims, JWT, token format
mvn -pl core test -Dtest='jenkins.security.serviceaccounts.*Test'

# Functional tests
mvn -pl test test -Dtest='jenkins.security.serviceaccounts.*Test'

# Existing behaviour that the hooks touch
mvn -pl test test -Dtest='BasicHeader*Test,ApiToken*Test,ApiCrumbExclusionTest,UserTest,ResourceDomainTest,QueueTest,LastGrantedAuthoritiesPropertyTest'

# Frontend and style
yarn lint && yarn test
mvn spotless:check checkstyle:check
```

| Test | Proves | Criteria |
|---|---|---|
| `ScopeEnforcementTest` | Every permission × inside/outside × API, CLI HTTP, CLI WebSocket, under each core strategy and matrix-auth | SC-002 |
| `ParentFolderTest` | Reaching a shared folder; no leak through `/api/json?tree=`, `/parent/`, `/owner/`, views | FR-041 |
| `RevocationTest` (restarting) | Each row of the revocation table, before and after restart | SC-003, SC-009 |
| `PullRequestIsolationTest` | Every FR-030 event, empty and glob Event, GitLab child pipelines, narrowed build identity | SC-004 |
| `GrantAuthorizationTest` | FR-011 to FR-015 on every entry point, restricted subfolders | SC-005 |
| `ExchangeTest`, `ExchangeLoadTest` | Error table, identical 403s, 256 concurrent exchanges, latency, no file access per call | SC-006 to SC-008 |
| `AttributionTest` | Concurrent pipelines keep separate causes, including merged queue items | SC-010 |
| `SecretLeakTest` | Scans home directory, logs at FINEST, exports and pages for every token used | SC-012 |

Functional tests use a local identity provider that signs with generated keys. It needs a test-only way to trust its HTTPS certificate; production code has no switch to relax HTTPS.

## Manual checks

Start with `mvn -pl war hpi:run`, set the Jenkins URL in *Manage Jenkins » System*, and create `team-payments/hello`, `team-payments/pr-checks/check` and `platform/shared-deploy/k8s-rollout`. Give user `dana` Read, Build, Cancel and Configure on `team-payments` only.

### 1. Scoped bot (Story 1)

As `dana`, create `deployer` with Read, Build and Cancel, then create a static token.

```sh
J=http://localhost:8080/jenkins; T='jsas_…'
curl -i -X POST -H "Authorization: Bearer $T" $J/job/team-payments/job/hello/build        # 201
curl -i -X POST -u "team-payments/deployer:$T" $J/job/team-payments/job/hello/build       # 201
curl -i -H "Authorization: Bearer $T" $J/job/team-payments/job/hello/config.xml           # 403
curl -i -H "Authorization: Bearer $T" $J/job/platform/api/json                            # 404
curl -i -H "Authorization: Bearer ${T}x" $J/api/json                                      # 401
```

Expected: builds name `team-payments/deployer`; the token cannot be shown again; adding Item/Delete is refused, naming folder and permission.

### 2. Turn it off (Story 2)

Click *Disable* and repeat the first call: 401. Enable: the static token works again; any exchanged token does not.

### 3. Shared folder (Story 5)

As `dana`, add `platform/shared-deploy` with Build: refused. Give Dana Read and Build there and retry: saved, the bot can start `k8s-rollout`, and `/job/platform/api/json` still returns 404.

### 4. Keyless access (Stories 3 and 4)

This needs a real GitHub or GitLab pipeline that can reach the controller over HTTPS.

1. As administrator, add the GitHub Actions preset.
2. Add rule `main-deploy`: repository, Branch `main`.
3. In a workflow on `main` with `id-token: write`, request a token for the Jenkins root URL and call the [exchange](./contracts/exchange-api.md): 200. The build it starts shows repository, branch and run id.
4. Open a pull request into `main` that runs the same step: 403 `no matching rule`; history says the rule does not apply to pull requests.
5. Add the `pull_request` rule limited to `team-payments/pr-checks`: 200, and the token can start only `check`.

### 5. Debugging (Story 7)

As a user with only Item/Read, open the failed entry and select *Re-test*. After the owner corrects the rule, re-testing shows the match. The entry contains no signature.

### 6. Configuration as code (Story 9)

Install the Configuration as Code plugin and apply [the example](./contracts/configuration-as-code.md) twice. Expected: the second run adds no change records; the export contains no token; a token exchanged between the two runs still works.
