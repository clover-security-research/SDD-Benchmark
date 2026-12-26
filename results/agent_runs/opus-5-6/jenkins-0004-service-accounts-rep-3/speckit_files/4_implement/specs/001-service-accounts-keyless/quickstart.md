# Quickstart: Validating Service Accounts & Keyless Pipeline Access

Proves the feature end to end. Interfaces are in [contracts/](./contracts/); fields and limits are in [data-model.md](./data-model.md).

## Prerequisites

- JDK and Maven versions as required by [CONTRIBUTING.md](../../CONTRIBUTING.md)
- For manual checks: `cloudbees-folder`, `matrix-auth`, Pipeline and Authorize Project plugins; `curl` and `jq`
- For scenario 3 by hand: a controller that the CI job can reach (a self-hosted runner is enough), and outbound HTTPS from the controller to the issuer

## Build and automated tests

```bash
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core test -Dtest='jenkins.security.serviceaccounts.**'
mvn -pl test test -Dtest='jenkins.security.serviceaccounts.**'
mvn -pl test test -Dtest='BasicHeader*Test,ApiToken*Test,ApiCrumbExclusionTest,QueueTest,UserTest'   # regression
yarn lint && yarn test
mvn spotless:check
```

Expected: all pass. Then run the controller:

```bash
mvn -pl war hpi:run        # http://localhost:8080/jenkins/
```

Set the Jenkins URL, enable security with project-based matrix authorization, and create `team-payments/deploy`, `team-payments/pr-checks/check`, `platform/shared-deploy/k8s-rollout`, and users `dana` (owner of `team-payments`) and `priya` (Item/Read there).

```bash
J=http://localhost:8080/jenkins
as() { curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $TOKEN" "$@"; }
```

## 1. Scoped bot (Story 1)

As `dana`, create `deployer` with Item/Read, Item/Build and Item/Cancel, then a static token; put its value in `TOKEN`.

| Command | Expected |
|---|---|
| `as -X POST $J/job/team-payments/job/deploy/build` | `201`; the build names `team-payments/deployer` |
| `as -X POST $J/job/team-payments/job/deploy/config.xml -d '<x/>'` | `403` |
| `as $J/job/platform/api/json` | `404` |
| `as $J/job/team-payments/service-accounts/` | `404` |
| `as $J/user/dana/api/json` | `403` or `404` |
| `java -jar jenkins-cli.jar -s $J/ -webSocket -bearer "$TOKEN" build team-payments/deploy` | Exit code 0; repeat with `-http` |

- Granting everything to *Anonymous* and *Authenticated Users* must not change the refusals.
- Responses must have no `Set-Cookie` header.
- As `dana`, adding a permission she lacks must fail and list it by folder.

## 2. Turning it off (Story 2)

Disable the account: the next `as` call gives `401`. Re-enable it: the static token works, and an exchanged token issued earlier still gives `401`. Delete and recreate the account: the old token gives `401`.

## 3. Keyless exchange (Stories 3, 4 and 7)

Automated tests use a local issuer. By hand, register GitHub Actions, add a rule for your repository and `main`, and run a workflow with `permissions: id-token: write`:

```bash
ID_TOKEN=$(curl -s -H "Authorization: Bearer $ACTIONS_ID_TOKEN_REQUEST_TOKEN" \
  --get --data-urlencode "audience=$JENKINS_ROOT_URL" "$ACTIONS_ID_TOKEN_REQUEST_URL" | jq -r .value)
jq -n --arg t "$ID_TOKEN" '{account:"team-payments/deployer", id_token:$t}' |
  curl -s -X POST -H 'Content-Type: application/json' --data-binary @- "${JENKINS_ROOT_URL}service-accounts/exchange"
```

| Case | Expected |
|---|---|
| Push to `main` | `200`; the build shows provider, repository, branch, workflow, run |
| Same ID token again | `200` with a different token |
| Pull request into `main`, rule without Event | `403`; history says `PULL_REQUEST_NOT_NAMED` |
| Pull request with a rule naming `pull_request`, limited to `pr-checks` | Starts `check`; `403` or `404` for `deploy` |
| Tag named `main` | `403` |
| Unknown account | Same body as any other `403` |
| Restart the controller after an exchange | The token still works |

## 4. Shared folder (Story 5)

Grant Item/Read and Item/Build on `platform/shared-deploy` as someone who holds them.

- `as -X POST $J/job/platform/job/shared-deploy/job/k8s-rollout/build` → `201`
- `as $J/job/platform/` and `as $J/job/platform/api/json` → `404`
- Remove the grant as the shared folder's owner → the build request is refused immediately
- Delete and recreate `platform/shared-deploy` → still refused

## 5. Debugging (Story 6)

As `priya`, open the history, re-test a failed entry with a draft rule until it matches, and try to save it (refused). Search `$JENKINS_HOME` and the logs for the pasted ID token and any `jksa_` value: no result.

## 6. Builds as the triggering user (FR-017)

Must be done with the real Authorize Project and Pipeline plugins, since core's tests use stand-ins.

1. Configure builds to run as the user who triggered them.
2. Start a Pipeline job with a token limited to `pr-checks`; in it, use the `build` step on `team-payments/deploy` → refused.
3. Restart the controller while the Pipeline is running → it resumes with the same limit.
4. Trigger a downstream job → also limited.
5. Start the same job as a person → unchanged behaviour.

## 7. Administration, configuration and import (Stories 8 and 9)

- Register an unreachable issuer → refused with the reason.
- Apply the example in [configuration.md](./contracts/configuration.md), export, compare: equal, with no secrets.
- Import a user with Overall/Administer → warning, no global permission, original user unchanged.

## 8. Capacity (FR-061 to FR-063)

Run the opt-in load test in `test/src/test/java/jenkins/security/serviceaccounts/`:

| Check | Target |
|---|---|
| 256 exchanges for one account in a minute, with failing requests from the same address | 0 failures |
| Exchange time with warm keys | 95% within 150 ms |
| 4,000 requests a minute, against the same calls with a user API token | Median at most 5% higher |
| Writes to account or user files during the run | None per request |
