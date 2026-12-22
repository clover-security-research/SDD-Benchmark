# Validation Guide

Run these scenarios against the implemented feature. Use a disposable controller, JDK 21 or 25 and Maven per [CONTRIBUTING.md](../../CONTRIBUTING.md). For manual folder/JCasC checks, install compatible CloudBees Folder and Configuration as Code plus the feature's companion integration. For exchange checks, use reachable HTTPS test issuers with trusted certificates and signed GitHub- and GitLab-shaped assertions, or configure the real providers and obtain fresh pipeline assertions.

## Build and run

```bash
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run
```

Run existing core and harness tests in a separate Maven invocation with tests enabled.

```bash
mvn -pl core,test -am test
```

Add feature scenarios to the existing harness layout in the plan. Use a controllable clock, fixed HTTPS discovery/JWKS fixtures and the same controller home across restart phases. Keep the fixture suite independent of external provider availability.

## Scoped static access

1. Configure the root URL and create team folders `team-payments` and `shared-deploy`, a validation subfolder with job `team-payments/checks/validate` and a deployment job `shared-deploy/deploy`, and an unrelated folder. Give the owner Item/Configure on the owning folder and Read/Build/Cancel on the targets. Create another folder reader and a user with no folder access.
2. As owner, create `team-payments/deployer`. Attempt a grant containing Configure in the shared folder and verify that saving reports the missing permission. Save Read and Build on the allowed targets, then issue a short-lived static token. Confirm an inaccessible folder is absent from the picker and rejected if submitted directly.
3. With `JENKINS_URL` set to the configured root without its final slash, download the controller's CLI JAR. Supply `STATIC_TOKEN` from the issuance view on the disposable controller.

```bash
curl -fsS "$JENKINS_URL/jnlpJars/jenkins-cli.jar" -o jenkins-cli.jar
curl -fsS -u "team-payments/deployer:$STATIC_TOKEN" \
  "$JENKINS_URL/job/team-payments/job/checks/job/validate/api/json"
curl -fsS -X POST -H "Authorization: Bearer $STATIC_TOKEN" \
  "$JENKINS_URL/job/team-payments/job/checks/job/validate/build"
java -jar jenkins-cli.jar -s "$JENKINS_URL" -http \
  -auth "team-payments/deployer:$STATIC_TOKEN" build team-payments/checks/validate
java -jar jenkins-cli.jar -s "$JENKINS_URL" -webSocket \
  -auth "team-payments/deployer:$STATIC_TOKEN" build shared-deploy/deploy
```

Expect permitted requests and account-attributed builds. Repeat against the unrelated folder and try Configure in the granted folder, expecting denial. Revoke the token and repeat both transports and HTTP auth modes, expecting failure. Issue another token, disable the account, verify denial, then re-enable and verify the unrevoked token works. Verify successful authentication notifications, token last-used data and unchanged build execution authorization.

## Signed exchange and attribution

1. Register both providers. Add a grant on `team-payments/checks` so the rule limit can select that subtree, and configure one repository/branch release rule and a separate rule with literal Event `pull_request` and Build/Read limited to the validation folder. Put any broad release rule first to verify the explicit pull-request gate. Configure both branch release and validation rules to select the same repository paths on the two providers.
2. Put a fresh assertion in `ID_TOKEN`, minted for the exact configured root URL. Execute the exchange with `curl` and `jq` installed.

```bash
response=$(jq -n --arg account team-payments/deployer --arg id_token "$ID_TOKEN" \
  '{account:$account,id_token:$id_token}' |
  curl -fsS -H 'Content-Type: application/json' --data-binary @- \
    "$JENKINS_URL/service-accounts/exchange")
EXCHANGED_TOKEN=$(jq -er '.token' <<< "$response")
curl -fsS -X POST -H "Authorization: Bearer $EXCHANGED_TOKEN" \
  "$JENKINS_URL/job/team-payments/job/checks/job/validate/build"
```

3. Repeat for each provider, a second run, a pull request and a branch mismatch. Verify the release builds show their originating run, the pull request cannot trigger deployment, and a verified mismatch returns 403 and `no matching rule`. Run the two CLI commands above with the exchanged credential. Repeated eligible exchange of the same assertion should return identical values while at least ten minutes remain. A different run or scope must yield different credentials. Invalid issuer, signature, time or audience must fail before matching. Rotate the fixture key, verify unknown-key refresh, and check unverifiable assertions fail during an issuer outage.

## Restart, concurrency and live changes

- In the harness, issue with a 12-hour rule and cap, advance the clock three hours, restart the same home, then advance to hour seven. Use the original token and verify successful authentication and unchanged attribution. Advance past 12 hours and verify denial. Use a fresh upstream assertion if testing reuse after restart.
- In parallel, issue equivalent requests and assert they converge on one current token. Exercise 256 eligible warm-key requests for one account with equivalent and distinct run claims, checking p95 below 150 ms and all requests complete within one minute. Advance below ten minutes remaining, re-exchange using a fresh assertion with the same run attribution and verify the prior token remains valid until its own expiry.
- On separate credentials, reduce scope, disable the account, delete/recreate a rule, and remove/recreate the provider. Assert the affected access fails on the next request, including on a retained CLI transport. Expand scope and verify old credentials gain no additional permissions. Verify denied states survive restart.

## Diagnostics and configuration

- Sign in as the folder reader. Locate the branch mismatch, compare safe raw and normalized claims and verify the reason per rejected rule. Run the tester with a fresh assertion, change the rule as owner and retest. Verify no issuance or history entry from testing. As the unrelated user, attempt direct access and verify denial.
- Drive 201 attempts for a known account and confirm only the latest 200 are retained. Verify unknown account attempts have no account history, configured logs report reasons and actor/action/time, metric counts change, and secret values are absent from logs, configuration export and history.
- As administrator, import an existing bot with confirmed folder permissions, enable the new account and issue a new token. Verify the original bot can still authenticate. Reload and export the [management configuration](contracts/management.md) with the optional plugins and confirm identical reload preserves active authorization. Boot without the optional plugins and verify ordinary Jenkins authentication still works.
