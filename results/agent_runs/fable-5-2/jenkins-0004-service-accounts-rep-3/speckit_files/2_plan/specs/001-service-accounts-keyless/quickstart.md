# Quickstart: validating Service Accounts & Keyless Pipeline Access

A run guide for proving the feature end to end. Contracts: [contracts/](./contracts/); entities:
[data-model.md](./data-model.md). No implementation code lives here.

## Prerequisites

- JDK 21 (or 25), Maven ≥ 3.9.6, repository checked out on branch `001-service-accounts-keyless`.
- For manual scenarios: `curl`, `jq`, and something that can sign a test ID token (the integration tests bring
  their own issuer; for manual runs use a real GitHub Actions workflow or a GitLab CI job with `id_tokens:`).

## Build

```sh
mvn -am -pl war,bom -Pquick-build clean install     # WAR without tests
```

## Automated validation

```sh
# unit tests (glob, claim normalization, JWS verification, strict JSON, scope arithmetic, rate limiter)
mvn -pl core test -Dtest='jenkins.security.serviceaccounts.**'

# integration tests (needs core installed without the quick-build profile)
mvn -am -pl core install -DskipTests
mvn -pl test test -Dtest='jenkins.security.serviceaccounts.**'

# frontend and static checks
yarn lint
mvn -pl core verify -DskipTests            # Checkstyle, SpotBugs, access-modifier checks as configured in the build
```

| Test class (module `test`) | Proves |
|---|---|
| `ScopeEnforcementTest` | SC-003 — every access path × every built-in authorization strategy refuses out-of-scope actions |
| `GrantEscalationTest` | SC-004 — FR-006/007/008/012: no management sequence yields more than the actor holds |
| `ExchangeEndpointTest`, `ProviderSelectionTest`, `PullRequestRuleTest` | stories 2 – 3, SC-005, SC-006, uniform `403` |
| `RevocationTest`, `RevocationRestartTest` | story 4, SC-007, SC-009 |
| `FolderLifecycleTest` | FR-043, FR-044 |
| `ExchangeHistoryAndTesterTest` | story 5, SC-011 (nothing replayable is stored or shown) |
| `AttributionTest`, `FanOutTest` | story 6, story 7, SC-008, SC-012 |
| `IdentityProviderAdminTest`, `ImportFromUserTest`, `ConfigurationRoundTripTest` | story 8 |
| `NoSessionNoUserRecordTest` | FR-003, FR-059, SC-013 |

Expected: all green; no test is skipped except those guarded on optional permissions (Run/Replay,
Credentials/View) that do not exist in the test classpath.

## Manual validation

Start a development controller:

```sh
mvn -pl war hpi:run            # http://localhost:8080/jenkins/ , JENKINS_HOME = war/work
```

Set **Manage Jenkins » System » Jenkins URL**, enable security with a matrix-style or
"logged-in users can do anything" strategy, and create two nested folder-like items (`team-payments`, and
`platform` containing `shared-deploy`) with a job in each.
`J=http://localhost:8080/jenkins`.

### 1. Static token, least privilege (story 1)

1. As a user with Item/Configure on `team-payments`: folder → **Service accounts** → create `deployer` with
   Item/Read, Item/Build, Item/Cancel → create a static token (30 days) → copy the value once as `$T`.
2. Check:

```sh
curl -s -o /dev/null -w '%{http_code}\n' -X POST -H "Authorization: Bearer $T" $J/job/team-payments/job/deploy/build        # 201
curl -s -o /dev/null -w '%{http_code}\n' -X POST -u "team-payments/deployer:$T" $J/job/team-payments/job/deploy/build       # 201
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $T" $J/job/team-payments/job/deploy/config.xml           # 403
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $T" $J/job/platform/api/json                             # 404
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $T" $J/manage/                                           # 403 or 404
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $T" $J/computer/api/json                                 # 403 or 404
java -jar jenkins-cli.jar -s $J -bearer "$T" build team-payments/deploy                                                      # succeeds
java -jar jenkins-cli.jar -s $J -webSocket -bearer "$T" groovysh                                                             # refused
```

3. Reload the account page: token name, creation, expiry, last use are shown; the value is not.
4. While holding only Item/Read on `platform/shared-deploy`, try to add that folder to the scope with Item/Build
   and Item/Configure → refused; the message lists `Item/Build` and `Item/Configure` on `platform/shared-deploy`.
5. Switch the authorization strategy to "logged-in users can do anything" and repeat step 2 → same results.

### 2. Keyless exchange (stories 2, 3)

1. As administrator: **Manage Jenkins » Security » Workload identity providers** → add the GitHub Actions preset.
2. On `team-payments/deployer` add rule `deploy-main`: provider GitHub Actions, Repository `<owner>/<repo>`, Branch
   `main`.
3. In a workflow on `main` (with `permissions: id-token: write`), request an ID token with audience `$J` (the
   configured Jenkins URL) and:

```sh
curl -s -X POST -H 'Content-Type: application/json' \
  -d "{\"account\":\"team-payments/deployer\",\"id_token\":\"$ID_TOKEN\"}" $J/service-accounts/exchange | jq .
# → {"token":"jsa_x_…","expires_at":"…","account":"team-payments/deployer","rule":"deploy-main"}
```

4. The same call from a `pull_request` workflow targeting `main` → `403 {"error":"no matching rule"}`.
5. Add rule `pr-checks` (Event `pull_request`, *Limit to* Item/Read + Item/Build on `team-payments/pr-checks`,
   30 min). The pull-request workflow now gets a token that builds `pr-checks` (201) and is refused on `deploy`
   (403).
6. Negative checks, each → no token: audience with a different host; account name that does not exist (must be
   byte-identical to the response in step 4); a token from a provider the rule does not select.

### 3. Containment (story 4)

1. With `$T` (static) and `$X` (exchanged) both working, click **Disable** → the next request with either → `401`;
   exchange → `403 no matching rule`.
2. Re-enable → `$T` works, `$X` stays `401`.
3. Obtain a new `$X`, remove Item/Build from the scope → build with `$X` → `403`, read still `200`.
4. Disable again, restart the controller (`Ctrl-C`, `mvn -pl war hpi:run`) → still refused.

### 4. Debugging (story 5)

As a user with only Item/Read on the folder: account page → **Exchange history** → open the failed entry from 2.4 →
received claims and "pull-request run requires an explicit pull-request Event" for `deploy-main` are shown → **Rule
tester** → re-test the entry → same outcome; no token appears anywhere; no create/edit controls are offered.

### 5. Attribution (story 6)

Open a build started in 2.3: cause reads service account `team-payments/deployer` via GitHub Actions with
repository, branch, workflow and run id; a build started with `$T` reads the account and "static token".
`$J/job/team-payments/job/deploy/lastBuild/api/json?tree=actions[causes[*]]` exposes the same fields.

## Done when

- All listed test classes pass and static checks are clean.
- Manual scenarios 1 – 5 behave as written under at least two different authorization strategies.
- `grep -R "jsa_" war/work/service-accounts war/work/logs` finds no token value; `account.xml` contains only
  hex digests for static tokens.
