# Quickstart: Validate Service Accounts

This guide is the implementation-phase validation checklist for Jenkins core. The focused test classes and routes named below are delivered by the implementation; this planning step does not add source or run tests.

## Prerequisites

- JDK 21 or 25 and Maven, matching the Jenkins core CI matrix.
- A checkout with the service-account feature implemented.
- For controller-level scenarios, a disposable Jenkins controller with the feature enabled and a configured Jenkins root URL.
- For OIDC exchange scenarios, a registered GitHub Actions or GitLab CI issuer and a provider-issued identity token whose audience is exactly the Jenkins root URL.

## Run the focused tests

From the repository root:

```sh
mvn -pl core -Dtest='ServiceAccount*Test' test
```

Expected result: service-account model, scope enforcement, token authentication, issuer validation, claim normalization, rule order, revocation, history retention, and concurrency tests pass.

Run the full core module tests for regression coverage:

```sh
mvn -pl core test
```

Expected result: the core test suite passes with the same Java/Maven setup used by Jenkins CI.

## Start a disposable controller

Build the WAR from the repository root and launch it with a disposable home directory:

```sh
mvn -pl war -am -DskipTests package
mkdir -p /tmp/jenkins-service-account-home
JENKINS_HOME=/tmp/jenkins-service-account-home java -jar war/target/jenkins.war --httpPort=8080
```

Complete the initial setup, configure the root URL, create an administrator, and register a GitHub Actions or GitLab CI provider using the route in [the interface contract](contracts/service-accounts.md#provider-administration). Set shell variables for subsequent calls:

```sh
JENKINS_URL='http://localhost:8080'
JENKINS_ADMIN_AUTH='admin:password'
OWNER_ITEM_URL="$JENKINS_URL/job/team"
```

## Validate scoped static access

As a folder owner, create a service account with only `Item.READ` and `Item.BUILD` on the owning folder. Create a named static token with an expiry less than 90 days away. The response must contain the secret once; listing token metadata again must not return it.

Use the token against an item in the granted folder and an item outside it:

```sh
curl -i --user 'team/release-bot:<static-token>' \
  "$JENKINS_URL/job/team/job/release/api/json"

curl -i --user 'team/release-bot:<static-token>' \
  "$JENKINS_URL/job/other-team/job/private/api/json"
```

Expected result: the in-scope read succeeds; the out-of-scope read is denied. Repeat with a permitted build trigger and a permission the account does not hold. Revoke the token and repeat the successful request; authentication must now fail. Disable the account and confirm that every remaining credential is rejected.

Validate the legacy-user import proposal:

```sh
curl -sS -X POST \
  -u "$JENKINS_ADMIN_AUTH" \
  -H 'Content-Type: application/json' \
  --data '{"userId":"legacy-bot"}' \
  "$OWNER_ITEM_URL/service-accounts/import-proposal"
```

Expected result: the response proposes the user's current permissions on the folder. Confirm the legacy user remains enabled and unchanged; then create a service account separately from the editable proposal.

## Validate workload identity exchange

Create an account with a rule matching the test repository, branch, event, and workflow. Use a valid provider token in `OIDC_TOKEN` and the selected account's stable id in `ACCOUNT_ID`:

```sh
curl -sS -X POST \
  -H 'Content-Type: application/json' \
  --data "{\"identityToken\":\"$OIDC_TOKEN\"}" \
  "$JENKINS_URL/service-accounts/$ACCOUNT_ID/exchange"
```

Expected result: a Jenkins credential, account identity, matched rule id, and expiry are returned. Make the same request again while the credential has at least ten minutes remaining; the returned credential id/value and expiry are unchanged. Authenticate to Jenkins with the returned credential and verify the same scope checks as for a static token.

Repeat with these variants and confirm categorized rejection without a Jenkins credential:

- An unregistered issuer or invalid signature.
- A wrong audience, expired token, or token whose `nbf` is in the future.
- A repository that matches no rule.
- A pull/merge-request token against a branch-only rule.
- A disabled account.

Test claim parity by exchanging GitHub Actions and GitLab CI tokens that normalize to the same repository and branch. Both should match the same trust rule. Then narrow the rule or account scope and verify that a previously issued token immediately loses the removed access.

## Validate persistence, history, and build attribution

Restart the disposable controller before an exchanged token expires and authenticate with it again. Expected result: it remains valid, subject to current account/rule/scope checks. Generate more than 200 exchange attempts and inspect the owning folder's history; only the latest 200 are returned with the normalized/raw claim and per-rule result fields described in [the data model](data-model.md#exchangehistoryentry).

Start a build using a service-account credential. Its cause must identify the service account; an exchanged credential must also show provider and available repository, branch, workflow, and run id. Verify that the controller's existing build-authorization setting still controls whether the build can start.

As an administrator, read `/manage/service-account-metrics/api/json`. Expected result: active account, authentication type, and provider/outcome exchange counts reflect the scenarios above and contain no token secrets or claim values.

