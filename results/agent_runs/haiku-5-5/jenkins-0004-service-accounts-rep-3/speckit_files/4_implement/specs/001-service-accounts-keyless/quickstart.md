# Quickstart: Service Accounts & Keyless Pipeline Access

**Purpose**: Runnable validation scenarios that show the feature works end to end. Each scenario maps to a user story in [spec.md](./spec.md). This guide does not repeat contracts or data-model details: see [contracts/](./contracts/) and [data-model.md](./data-model.md).

## Prerequisites

- JDK 21 (or 25), Maven. The repository's `.mvn` wrapper is used by the commands below.
- A controller with a folder plugin (cloudbees-folder) for the folder scenarios. Without it, use the test `ItemGroup` in the unit tests.
- Git checkout of `001-service-accounts-keyless`.

## Setup

```bash
cd <repo-root>

# Build the core module and run the feature's unit tests (fast)
mvn -pl core -am -Dtest='jenkins.security.serviceaccount.*Test' -Dsurefire.failIfNoSpecifiedTests=false test

# Format and static analysis (CONTRIBUTING.md)
mvn spotless:apply
mvn -pl core spotbugs:check
```

Run a local controller with the feature:

```bash
mvn -pl war -am -DskipTests package
java -jar war/target/jenkins.war --httpPort=8080
```

Then open `http://localhost:8080`, sign in as an administrator, and go to **Manage Jenkins → Security → Workload identity providers**.

## Scenario 1: owner creates a scoped account and static token (US1, SC-001)

1. As a folder owner (Item/Configure on `team-payments/`, no administrator rights), open the folder and choose **Service accounts**.
2. **Create**: name `deployer`. Scope: the folder, with Item/Read, Item/Build, Item/Cancel. Save.
3. Expected: account `team-payments/deployer` exists, has no password, and is not in the user list or the security realm.
4. **Create static token**: name `cron`, expiry 30 days. Copy the value, which is shown once.
5. Call the API:
   ```bash
   curl -sS -u "team-payments/deployer:$TOKEN" \
     -X POST "http://localhost:8080/job/team-payments/job/nightly/build"
   ```
   Expected: a build is queued (201 or 302). The same call with Bearer also works.
6. Negative checks (expected refusals, SC-002):
   - configure the job, or create a job in `team-payments/` → 403;
   - read a job in another folder → 403 or not found;
   - try to save an account whose scope includes Item/Configure without holding it → save refused, listing missing permissions (US1-5).

## Scenario 2: keyless GitHub Actions exchange (US2, SC-003)

1. Admin: add a provider with the **GitHub Actions** preset. Expected: keys fetched, status shown.
2. Owner: on `team-payments/deployer`, add a rule: repository `brightline/payments-api`, branch `main`, event `push`, lifetime 1 h.
3. In a workflow on `main`:
   ```yaml
   permissions:
     id-token: write
   steps:
     - name: Get ID token
       run: |
         ID_TOKEN=$(curl -sS -H "Authorization: bearer $ACTIONS_ID_TOKEN_REQUEST_TOKEN" \
           "$ACTIONS_ID_TOKEN_REQUEST_URL&audience=$JENKINS_ROOT_URL" | jq -r .value)
         jq -n --arg a "team-payments/deployer" --arg t "$ID_TOKEN" \
           '{account: $a, id_token: $t}' > body.json
         curl -sS -X POST "$JENKINS_ROOT_URL/service-accounts/exchange" \
           -H "Content-Type: application/json" --data-binary @body.json > out.json
         echo "::add-mask::$(jq -r .token out.json)"
   ```
   Expected: `200` with `token`, `expiresAt`, `accountId` and `rule`.
4. From a branch `feature/x`: the same exchange → `403` with `reason: NO_MATCHING_RULE` (US2-2).
5. Audience check: use an ID token with a different `audience` → `401` with `WRONG_AUDIENCE` (US2-6).
6. Retry: repeat the exchange with the same ID token → succeeds (US2-5).

Do not print the ID token or the exchanged token in CI logs. The `::add-mask::` line above masks the output.

## Scenario 3: PR narrowing and shared folders (US3, SC-008)

1. Give the account Item/Read and Item/Build on `platform/shared-deploy` (a second folder). Expected: save succeeds only if the owner holds those permissions there (A8, US3-4).
2. Add a `main` rule (no *Limit to*) and a `pull_request` rule with *Limit to* `team-payments/pr-checks` only, and a 30-minute lifetime.
3. Exchange a PR ID token, then a `main` ID token within 10 minutes.
4. Expected: the PR token can start jobs in `team-payments/pr-checks` only, and expires in 30 minutes. The `main` token has full scope. The PR token is not the `main` token (US3-3).

## Scenario 4: debugging without an administrator (US4, SC-007)

1. Trigger a failed exchange (for example, from `feature/x`).
2. As a member with Item/Read, open the account's **Service accounts** page → **Exchange history**. Expected: time, provider, `NO_MATCHING_RULE`, and for each rule the first condition that did not match. The raw ID token is not shown (A7).
3. As an owner, open the same entry: the raw ID token is shown and copyable.
4. Paste a valid ID token into **Rule tester**. Expected: the matching rule, or per-rule reasons. No token is issued and no history outcome changes.

## Scenario 5: disable and delete take effect at once (US5, SC-005)

1. With a static token and an exchanged token live, disable the account.
2. Make a request with each token. Expected: both refused within 5 seconds (401).
3. Re-enable. Expected: both work again, if not expired (US5-5).
4. Delete a rule that issued an exchanged token. Expected: that token is refused on next use (US5-3).
5. Remove Item/Build from the account's scope. Expected: an earlier-issued token gets 403 for building (US5-4).

## Scenario 6: long-lived token across restart, and burst exchanges (US6, SC-004, SC-006)

1. Set the controller maximum to 12 h. Exchange once for a 12-hour token.
2. Restart the controller. Use the token again. Expected: still accepted (SC-006).
3. Burst: run 256 concurrent exchanges for one account and rule within one minute, with the same run id.
   ```bash
   seq 256 | xargs -P 64 -I{} curl -sS -o /dev/null -w "%{http_code}\n" \
     -X POST "$JENKINS_ROOT_URL/service-accounts/exchange" \
     -H "Content-Type: application/json" --data-binary @body.json | sort | uniq -c
   ```
   Expected: all `200`, and the same `token` value. The account holds one live exchanged token for that key (SC-004).

## Scenario 7: import an existing bot user (US7)

1. Create a user `deploy-bot` with Item/Read and Item/Build on `team-payments/`.
2. As an owner, **Import from user** → target `team-payments/`. Expected: proposed scope has exactly Item/Read and Item/Build for that folder.
3. Save. Expected: new account created; `deploy-bot` unchanged, its password and token still work (A4).

## Automated checks

| Check | Command | Covers |
|---|---|---|
| Unit: store, verifier, exchange, scope, authenticator, root action | `mvn -pl core -Dtest='jenkins.security.serviceaccount.*Test' test` | FR-001–FR-046 (per test class, see plan.md) |
| Integration: exchange over HTTP with a fake IdP JWKS | `mvn -pl core -Dtest=ServiceAccountsRootActionTest test` | US2, US4, SC-003 |
| Concurrency: 256 exchanges | `mvn -pl core -Dtest=TokenExchangeServiceTest#burstReuse test` | SC-004 |
| Restart survival | `mvn -pl core -Dtest=ServiceAccountStoreTest#survivesReload test` | SC-006 |
| Format and static analysis | `mvn spotless:apply` and `mvn -pl core spotbugs:check` | CONTRIBUTING.md |

## Done when

- All scenarios above pass on a controller with the GitHub Actions preset and a test GitLab provider.
- The security review items in plan.md (A6, A7, the reuse-key deviation) are signed off by the Security & Identity team.
- JCasC binding is tracked as a follow-up and does not block this guide.
