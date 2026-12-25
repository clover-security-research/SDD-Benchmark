# Quickstart: Validating Service Accounts

Proves the feature end to end. Interfaces: [http-api](contracts/http-api.md), [claims](contracts/claims.md), [configuration](contracts/configuration.md).

## Prerequisites

- JDK 21 or 25 and Maven 3.9.6+ (see `CONTRIBUTING.md`), `curl`, `jq`.
- For manual scenarios: the Folders and Matrix Authorization plugins.

## Automated checks

```sh
# Build once, keeping test classes
mvn -am -pl war,bom -Pquick-build -Dmaven.test.skip=false -DskipTests clean install

# Unit tests: patterns, claims, scope arithmetic, token codec, ID-token verification
mvn -pl core test -Dtest='jenkins.security.serviceaccounts.*Test'

# Integration tests with a running controller, real folders and matrix-auth
mvn -pl test test -Dtest='jenkins.security.serviceaccounts.*Test'

# Existing behaviour of human users (FR-062)
mvn -pl test test -Dtest='BasicHeader*Test,ApiToken*Test,ApiCrumbExclusionTest,ACLTest,UserTest,QueueTest,ResourceDomainTest,CLIActionTest'

yarn lint && yarn test
```

Expected: all pass.

## Manual setup

```sh
mvn -pl war hpi:run -Djenkins.security.serviceaccounts.ServiceAccounts.enabled=true
```

If the property does not reach the forked JVM, set it in the Script Console or run the WAR with `java -D…`.

1. Set the root URL and use the project-based matrix strategy. Give `dana` Item/Read, Build, Cancel and Configure on folder `team-payments` only, and `priya` Item/Read there.
2. Create `team-payments/deploy`, `team-payments/pr-checks/check`, `platform/shared-deploy/k8s-rollout` and `other/job`.
3. `export J=http://localhost:8080/jenkins`

## Scenario 1: scoped static token (User Story 1)

As `dana`, create `deployer` with Item/Read, Build and Cancel, and a static token `T`.

```sh
code() { curl -s -o /dev/null -w '%{http_code}\n' "$@"; }
code -X POST -H "Authorization: Bearer $T" $J/job/team-payments/job/deploy/build        # 201
code -X POST -u "team-payments/deployer:$T" $J/job/team-payments/job/deploy/build       # 201
code -H "Authorization: Bearer $T" $J/job/team-payments/job/deploy/config.xml           # 403
code -H "Authorization: Bearer $T" $J/job/other/job/job/                                # 404
code -H "Authorization: Bearer 12$(printf '0%.0s' $(seq 32))" $J/                       # 401
java -jar jenkins-cli.jar -s $J -webSocket -auth "team-payments/deployer:$T" build team-payments/deploy
```

Expected: the build names the service account as its cause; no `Set-Cookie` for a session; adding Item/Delete as `dana` fails and names `team-payments` and Item/Delete.

## Scenario 2: immediate revocation (User Story 2)

Disable `deployer`; repeat the first call: `401`. Restart: still `401`. Re-enable: `201`. An exchanged token from before the disabling stays `401`.

## Scenario 3: keyless access (User Stories 3 and 4)

Register the GitHub Actions preset, add both rules from [configuration](contracts/configuration.md), and expose the controller over HTTPS. In a workflow with `permissions: id-token: write`:

```sh
ID=$(curl -s -H "Authorization: bearer $ACTIONS_ID_TOKEN_REQUEST_TOKEN" \
  "$ACTIONS_ID_TOKEN_REQUEST_URL&audience=$JENKINS_URL" | jq -r .value)
curl -s -X POST -H 'Content-Type: application/json' \
  -d "$(jq -n --arg t "$ID" '{account:"team-payments/deployer", id_token:$t}')" \
  "$JENKINS_URL/service-accounts/exchange" | jq 'del(.token)'
```

| Run | Expected |
|---|---|
| Push to `main` | `rule: main-deploy`; token starts `deploy` |
| Pull request into `main` | `rule: pull-requests`; token starts only `pr-checks/check`; expires within 30 minutes |
| Pull request, second rule removed | 403; history: does not apply to pull requests |
| Push to another branch | 403; history: branch does not match |

Without a public controller, the integration tests cover the same cases with a test issuer.

## Scenario 4: shared folder (User Story 5)

Give `dana` Item/Read and Build on `platform/shared-deploy`, and add that grant.

```sh
code -X POST -H "Authorization: Bearer $T" $J/job/platform/job/shared-deploy/job/k8s-rollout/build  # 201
code -H "Authorization: Bearer $T" $J/job/platform/                                                 # 404
code -H "Authorization: Bearer $T" $J/job/platform/api/json                                         # 404
```

Delete and recreate `shared-deploy`: the first call returns 404.

## Scenario 5: diagnosis (User Story 6)

As `priya`, open the failed attempt from Scenario 3, test it against a draft rule that matches, then try to save the rule: refused. Then check that nothing usable was stored:

```sh
grep -rlE 'eyJ[A-Za-z0-9_-]+\.eyJ|jsa_' "$JENKINS_HOME" --include='*.xml' --include='*.log' --include='*.json'
```

Expected: no output.

## Scenario 6: load and restart (User Story 8)

`ServiceAccountLoadTest` runs 256 exchanges for one account in a minute, checks that the 95th percentile is under 150 ms, then sends 4,000 authenticated calls in a minute and asserts that no file is written per call and no user configuration is read. `ServiceAccountRestartTest` uses a 12-hour token across a restart with a shifted clock.

## Scenario 7: builds as the triggering user (User Story 4, scenario 5)

With Authorize Project set to "Run as User who Triggered Build", start `pr-checks/check` with the pull-request token, and let the build trigger `team-payments/deploy`. Expected: the downstream build is not started.
