# Validate service accounts on a disposable controller

Run from the repository root after implementation. Use JDK 21 or 25, Maven 3.9.6+, curl and jq. The planned integration suites use the real folder plugin, an installed CasC fixture, an injected clock and two local HTTPS identity providers with separate discovery documents and signing keys. Fixture tokens must carry the disposable controller’s exact root URL as audience.

```sh
mvn -pl test -am -Dtest='ServiceAccount*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run
```

Confirm the test-module report contains the planned service-account suites and nonzero test counts. For manual validation install Folders, set the Jenkins root URL and enable an authorization strategy with separate owner, reader and unrelated user logins. Start with zero providers. Create payments/deploy, payments/pr-checks, platform/shared-deploy/rollout and a sibling job. Give the owner Configure and the delegated rights on both target folders and their descendants. Supply an executor for build checks.

1. **Delegate and withdraw.** Create payments/deployer with Read, Build and Cancel on payments. Add Read and Build on platform/shared-deploy. Issue two expiring static tokens. Use each via Basic and bearer to build deploy and rollout, cancel a running payments build, and verify configuration and sibling access are denied. Remove Build from the editor on one child, attempt the same grant edit, and confirm the error identifies the target/right with previous grants intact. Revoke the first token and disable/re-enable the account. Only the second static token should resume.
2. **Release and review.** Register both fixture issuers with the proper mappings. Create a mirror rule for kestrel/ledger on main with both providers approved. Post each provider’s main token and trigger a deploy. Confirm its provider and run on the build cause. With only this rule, both a PR-target release fixture and a GitLab merge request must receive 403. Add a literal pull_request rule limited to Read/Build on payments/pr-checks for 30 minutes. Exchange again, build checks, verify deploy is denied, then delete the release rule. Release credentials must now fail and the check credential must still work.
3. **Fan-out and lifetime.** Run the concurrency/restart suite shown below. Warm provider keys, exchange 256 distinct job identities within 60 seconds, retry identical assertions concurrently, then renew with under ten minutes left. Expect 256 successes, correct provenance for every build, equivalent retry reuse, no invalidation of another live credential and p95 below 150 ms. Configure a 12-hour release rule, advance the fixture clock three hours, restart with the same home, then use the original bearer at hour seven and at expiry. Expect success followed by rejection. Instrument controller/user config reads and writes around repeated Basic, bearer and CLI authentications after startup and assert both counts are zero.
4. **Diagnose.** Exchange a verified off-branch token, then a fixture token with an invalid signature. As folder reader inspect the expected/received branch for each evaluated rule and replay the verified attempt with a draft correction. Check original verification time and expiry, unchanged saved rules, and zero issued tokens. The invalid signature attempt should show only its failure stage. The unrelated login cannot inspect or test. Send 201 attempts, restart and verify only the newest 200 remain.
5. **Import and reload.** Preview a legacy bot with both global and local rights. Confirm the preview contains only safe local grants. Accept, check both inventories and use the original user’s existing token. Apply the [CasC example](contracts/interfaces.md) twice and verify stable identities, active tokens and ordered rules. Try an invalid permission and confirm no partial update. Delete and recreate a target folder, account and rule under their former names and check that former credentials and grants stay retired.

```sh
mvn -pl test -am -Dtest=ServiceAccountConcurrencyTest,ServiceAccountRestartTest -Dsurefire.failIfNoSpecifiedTests=false test
```

### Exercise the public entry points

Set JENKINS_URL to the controller URL without a trailing slash, ID_TOKEN_FILE to a protected file containing a live main identity, and ACCOUNT to payments/deployer. Run with shell tracing disabled. The CLI commands use the same token file on both transports.

```sh
set -eu
umask 077
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
jq -n --arg account "$ACCOUNT" --rawfile jwt "$ID_TOKEN_FILE" \
  '{account:$account,id_token:($jwt|rtrimstr("\n"))}' |
  curl -fsS -H 'Content-Type: application/json' --data-binary @- \
    "$JENKINS_URL/service-accounts/exchange" > "$work/result"
jq -er '.token' "$work/result" > "$work/token"
jq '{account,rule,expires_at}' "$work/result"
printf 'Authorization: Bearer %s\n' "$(cat "$work/token")" > "$work/header"
curl -fsS -X POST -H @"$work/header" "$JENKINS_URL/job/payments/job/deploy/build"
curl -fsS "$JENKINS_URL/jnlpJars/jenkins-cli.jar" -o "$work/cli.jar"
java -jar "$work/cli.jar" -s "$JENKINS_URL/" -http -bearer @"$work/token" who-am-i
java -jar "$work/cli.jar" -s "$JENKINS_URL/" -webSocket -bearer @"$work/token" who-am-i
```

Expect both CLI invocations to identify payments/deployer. Repeat an authorized build and an out-of-scope build on each transport. Inspect successful build causes and the actor on a permitted configuration change using a separate Configure-scoped fixture. Check the controller audit after account deletion and confirm metrics distinguish token types and provider outcomes. See the [data model](data-model.md) for disable, expiry and scope-reduction semantics.
