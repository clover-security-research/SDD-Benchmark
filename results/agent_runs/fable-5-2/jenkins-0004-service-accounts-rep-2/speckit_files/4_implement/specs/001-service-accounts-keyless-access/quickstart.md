# Quickstart: Validating Service Accounts & Keyless Pipeline Access

**Feature**: `001-service-accounts-keyless-access`

How to build, run and prove the feature end to end. Interfaces are in [contracts/](./contracts/), entities in [data-model.md](./data-model.md).

## Prerequisites

- JDK and Maven as required by this repository (see `CONTRIBUTING.md`); Node/Yarn only if front-end assets are rebuilt.
- For manual runs: a folder-providing plugin (for example the Folders plugin) and, for realistic permissions, a matrix-style authorization plugin installed in the development instance. Automated tests need neither (`MockFolder`, `MockAuthorizationStrategy`).
- For a manual keyless run: a publicly reachable controller URL and a GitHub or GitLab repository, **or** use the Rule tester and automated tests, which need no external service.

## Build and automated checks

```bash
# compile core and the war quickly
mvn -am -pl war,bom -Pquick-build clean install

# formatting and static checks used by this repository
mvn spotless:apply
yarn lint            # only if JS/SCSS was touched

# unit tests of the feature (core module)
mvn -pl core test -Dtest='jenkins.security.serviceaccounts.*Test'

# integration tests of the feature (test module)
mvn -pl test test -Dtest='jenkins.security.serviceaccounts.*Test'

# regression: existing security behaviour for human users
mvn -pl test test -Dtest='jenkins.security.*Test,hudson.security.*Test,hudson.cli.*Test'
```

Expected: all pass. The integration suite contains one class per user story plus the cross-cutting suites listed under "What the automated suites prove".

## Manual walk-through

Start a development controller: `mvn -pl war hpi:run` (http://localhost:8080/jenkins/). Configure the Jenkins URL, a security realm with users `admin` (Administer), `dana` (Read/Build/Cancel/Configure on folder `team-payments`, Read/Build on `platform/shared-deploy`) and `priya` (Read on `team-payments`). Create folders `team-payments` (with jobs `deploy`, `pr-checks/check`) and `platform/shared-deploy` (job `k8s-rollout`), and a job `other/secret`.

### 1. Scoped bot with a static token (Story 1)

1. As `dana`: `team-payments` → *Service accounts* → *New*: name `deployer`, tick Read, Build, Cancel → save. Expected: account `team-payments/deployer` listed.
2. Try to add Delete → expected: save fails naming Delete.
3. *Static tokens* → *New*: name `cron host`, 30 days → copy the value (`jsas_…`). Reload: the value is no longer shown.
4. With `T=<value>`:

```bash
J=http://localhost:8080/jenkins
curl -si -X POST -H "Authorization: Bearer $T" $J/job/team-payments/job/deploy/build        # 201
curl -si -u "team-payments/deployer:$T" $J/job/team-payments/job/deploy/api/json            # 200
curl -si -X POST -H "Authorization: Bearer $T" --data-binary @c.xml \
     $J/job/team-payments/job/deploy/config.xml                                              # 403
curl -si -H "Authorization: Bearer $T" $J/job/other/job/secret/api/json                      # 404
curl -si -H "Authorization: Bearer $T" $J/manage/                                            # 403
curl -si -H "Authorization: Bearer $T" $J/computer/api/json                                  # 403
java -jar jenkins-cli.jar -s $J -webSocket -bearer "$T" build team-payments/deploy           # succeeds
java -jar jenkins-cli.jar -s $J -http -bearer "$T" delete-job team-payments/deploy           # refused
```

5. The build page of `deploy` shows "Started by service account team-payments/deployer (token cron host)".
6. Sign in on the login page as `team-payments/deployer` with the token as password → refused.

### 2. Shut-off (Story 4)

Click *Disable* on the account → repeat the first `curl` → `401`. *Enable* → `201` again. Remove Build from the scope → `403`. Revoke the token → `401`.

### 3. Shared folder (Story 5)

As `dana`, *Add folder* `platform/shared-deploy` with Read and Build → `POST …/platform/job/shared-deploy/job/k8s-rollout/build` with the token → `201`. Trying to add Configure there fails naming the folder and permission. As an owner of `platform/shared-deploy`, open its *Service accounts* tab: the grant is listed under accounts from other folders; remove it → the same request now fails.

### 4. Providers, rules, keyless exchange (Stories 2, 3, 6, 10)

1. As `admin`: *Manage Jenkins » Security » Workload identity providers* → add the *GitHub Actions* preset → expected: "keys retrieved" with a timestamp. Non-administrators get `403` on this page.
2. As `dana`, add rule `main deploys` to `deployer`: provider GitHub Actions, Repository `<owner>/<repo>`, Branch `main`; the Repository field shows the per-provider hint. Saving a rule with no provider, or Repository `*/x`, fails.
3. From a workflow in that repository on `main` (see the example in [contracts/exchange-endpoint.md](./contracts/exchange-endpoint.md)): expected `200` with `token`, `expires_at`, `account`, `rule`; the token starts the job; the build page shows provider, repository, branch, workflow and run id.
4. Run the same workflow from a pull request targeting `main` → `403 no matching rule`. Add rule `pull requests` (Event `pull_request`, *Limit to* Read+Build on `team-payments/pr-checks`, 30 minutes) → the pull-request run now gets a token that can start `pr-checks/check` and is refused on `deploy`.
5. Exchange with `"account": "team-payments/nope"` → the identical `403` body.
6. Delete rule `main deploys` → a token issued through it is refused on its next use.

Without an external platform, steps 3–6 are covered by the automated suite, which signs identity tokens with test keys.

### 5. Debugging (Story 7)

As `priya`: account → *Exchange history* → the failed pull-request attempt shows the token contents and, for rule `main deploys`, "pull-request run: rule must set Event to exactly pull_request". *Re-test* after the rule was added shows the match. Paste an identity token into the *Rule tester* → result shown, nothing added to history. `priya` sees no token values and every change action is refused.

### 6. Restart and scale (Story 9)

Issue a token through a rule with a 12-hour lifetime, restart the controller, use the token → still accepted. *Revoke all exchanged tokens*, restart → still refused.

## What the automated suites prove

| Suite (in `test/src/test/java/jenkins/security/serviceaccounts/`) | Proves |
|---|---|
| one `…StoryNTest` per user story | every acceptance scenario of the spec |
| `ScopeEnforcementMatrixTest` | SC-002: each offered permission × REST, build trigger, CLI/HTTP, CLI/WebSocket, inside and outside scope |
| `AuthorizationStrategyIndependenceTest` | FR-045: no extra access under "logged-in users can do anything", unsecured, and matrix-style strategies that grant to `authenticated` or to the account id |
| `PullRequestIsolationTest` | SC-003 on both provider types, both exchange orders, wildcard Event patterns |
| `RevocationTest`, `RestartTest` | SC-004, SC-008, FR-047 – FR-049 |
| `GrantBoundaryTest` | SC-011: own folder, other folder, restricted sub-folder, later-excluded sub-folder |
| `NotAUserTest` | FR-003 – FR-005, FR-013: no user record, no login, no API token, bots cannot manage bots |
| `QueueAuthenticationTest` | FR-046 with a test build-authorization extension |
| `ExchangeEndpointTest`, `ExchangeLoadTest` | status codes, uniform 403, size limits, throttling, FR-060, FR-062 (256 concurrent exchanges) |
| `NoStoragePerRequestTest` (+ JMH benchmark) | FR-061 / SC-007 |
| `HumanRegressionTest` | FR-059 |
| `FolderLifecycleTest` | FR-015: rename, move, delete, re-create with same name |

Unit suites in `core/src/test/java/jenkins/security/serviceaccounts/` cover the token verifier, claim normalisers, pattern matcher, token codec, scope rules and throttle.
