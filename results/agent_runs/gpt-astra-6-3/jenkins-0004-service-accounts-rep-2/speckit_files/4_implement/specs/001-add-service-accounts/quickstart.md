# Post-implementation validation

Use an isolated controller, JDK 21 or 25, Maven 3.9.6+ and the repository frontend build prerequisites. Run from the repository root. These are planned test names and scenarios for the implementation phase.

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core,test -am -Dtest='ServiceAccount*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl war hpi:run
```

Check Surefire reports in both modules for executed tests. For the interactive run install CloudBees Folder and a folder-aware authorization strategy, configure the controller root URL and use a disposable HTTPS endpoint. Add Credentials, Pipeline and Configuration as Code for optional integration checks. Use the [interface contract](contracts/interfaces.md) and [state rules](data-model.md) for expected results.

## Delegation and scripts — SC-001

Create team-payments, platform/shared-deploy, platform/private and pr-checks with disposable jobs. Give Dana Configure, Read, Build and Cancel on the owner and Read and Build on shared-deploy. Start with no providers. As Dana create deployer, add shared rights and issue two named static tokens. Confirm one-time display. Store one value in a private file outside the workspace. Set JENKINS_URL without a trailing slash and download the CLI.

```sh
curl -fsS "$JENKINS_URL/jnlpJars/jenkins-cli.jar" -o jenkins-cli.jar
java -jar jenkins-cli.jar -s "$JENKINS_URL" -http -bearer @static.txt build team-payments/demo
java -jar jenkins-cli.jar -s "$JENKINS_URL" -webSocket -bearer @static.txt build platform/shared-deploy/k8s-rollout
```

Repeat with -auth @basic.txt containing account ID, colon and static value. Confirm team cancellation works, shared cancellation, sibling access and job configuration fail. Attempt over-delegation and verify all missing rights and unchanged scope. Revoke one token, disable and re-enable. Neither old credential works. Check usage metadata, audit and listener events.

## Mirrors and diagnosis — SC-002, SC-006

Use the harness HTTPS provider fixtures with distinct keys, matching repository names and controller audience. Give the account Read and Build in pr-checks. Put main release before a literal pull_request rule limited to pr-checks for 30 minutes. Submit each fixture through the exchange route with a private JSON request file matching the contract.

```sh
umask 077
curl -sS -o response.json -w '%{http_code}\n' -H 'Content-Type: application/json' --data-binary @request.json "$JENKINS_URL/service-accounts/exchange"
```

Expect 200 for both main runs. Use each returned bearer with the CLI and compare build and change attribution. Reviews may only run checks. Remove the review rule and expect 403 even with wildcard event. Test target reviews, tags, subgroups, absent fields, expired and wrong-audience fixtures. A reader should see skipped rules for verification failures, diagnose a branch mismatch and preview a correction by simulation and live test without saving or issuance. Inspect logs and history for redaction. Delete private test files after use.

## Load and restart — SC-003 through SC-005

```sh
mvn -pl test -am -Dtest='ServiceAccountLoadTest,ServiceAccountRestartTest' -Dsurefire.failIfNoSpecifiedTests=false test
```

- Warm keys and submit 256 distinct eligible jobs within 60 seconds. Measure end-to-end exchange latency including durable writes. Require 256 successes, p95 below 150 ms and correct source on every run. Compare the last 200 attempts by commit order before and after restart.
- Race identical retries and assert one value. Advance the fixture clock to ten minutes remaining and then just below. Verify reuse then replacement and continued validity of the original until expiry.
- Drive 40,000 mixed API and CLI operations over ten minutes. Count configuration reads, writes and User saves inside authentication, expecting zero. Change scope, delete rules and providers, revoke tokens and disable accounts during traffic. Check every decision including the next operation on open connections. Recreate names and confirm no revival.
- Issue a 12-hour grant and restart at simulated hour three. Use the original token through hour seven with no further exchange. Deny at hour twelve. Verify queue execution policy and human sessions remain unchanged.

## Migration and configuration

As administrator preview a mixed-rights bot import. Accept only selected folder rights and confirm the original login and tokens still work. Apply the contract YAML twice and check stable identities. Submit an invalid grant and confirm atomic rejection. Repeat without optional plugins and verify unavailable rights are excluded.
