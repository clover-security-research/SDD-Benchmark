# Validation guide

Run after implementation from the checkout root with JDK 21, Maven, an isolated Jenkins home and a trusted HTTPS frontend. Use disposable hosts, a test realm with administrator, Helix group member and unrelated reader, and a controlled inventory fixture. Install Pipeline only on the validation instance for the Pipeline scenario. Prepare Java, curl and jq on Linux, a Kubernetes cluster with per-host persistent storage, and PowerShell with a service wrapper on Windows.

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core,test -Dtest='jenkins.agentpools.*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl war hpi:run
```

Check Surefire reports for actual pool test execution in both modules. Set the Jenkins external URL including any context path. Verify [interfaces](contracts/interfaces.md) and [state transitions](data-model.md) throughout.

## Delegate and launch

1. Confirm an empty list through Manage Jenkins, Nodes and dashboard. Create helix with ceiling 40, allow its node-name pattern and linux, windows, amd64, docker, cuda and rack1 labels. Delegate Helix. Verify the lead can change labels and retention but cannot change ceiling, grants of administrative authority or another pool. Restart and compare.
2. Queue matching Freestyle and Pipeline builds and an unlabeled control. Copy each Bootstrap format independently onto a fresh host with an authorized unique name. Report docker and cuda on Linux. Confirm ordinary WebSocket connection, correct OS root, matching work within 60s and no unlabeled work. Check agent columns, last build and first-build delay.
3. Use the Jenkins CLI with a protected authentication file and the configured HTTPS URL. Set URL and AUTH_FILE in the shell. Capture creation output privately.

```sh
umask 077
curl -fsS "${URL%/}/jnlpJars/jenkins-cli.jar" -o jenkins-cli.jar
java -jar jenkins-cli.jar -s "$URL" -auth "@$AUTH_FILE" list-agent-pools
java -jar jenkins-cli.jar -s "$URL" -auth "@$AUTH_FILE" create-enrollment-token helix --note windows > token.private
```

Use the protected value as bearer in two simultaneous Windows enrollment POSTs with distinct names. Expect one success and one 409 uses_exhausted. Delete the temporary file. Repeat with separate tokens and one remaining slot. Check ambiguous revocation, zero TTL, malformed input and direct forbidden actions leave state unchanged.

## Admission and turnover

- Approve the fixture origin. Test allow with rack1, denial with reason, malformed response, blocked redirect and timeout. Verify Settings Test changes no uses or members. Compare default refusal with explicit outage allowance. Confirm no cross-origin secret, no prohibited request and no credential in diagnostics.
- Pause inventory during revocation, expiry, pool deletion and ceiling reduction in separate runs. Release and check no stale admission. Revoke an active member's token and confirm it stays online. Use remove-by-token and verify refreshed members attributed elsewhere survive.
- Disconnect a host, return with saved proof and changed image, then promote using destination token and source grant. Check preserved history and workspace, replaced labels, cleared Keep, both activity logs and exact counts. Repeat with missing approval and injected save failure to verify rollback. Exercise fresh-disk replacement and reject online collisions.
- Keep one offline member and reconnect another before expiry. Confirm only continuously offline unkept members expire. Advance the harness clock across default rotation, overlap and expiry. Restart across interrupted commits and 5,001 events. Verify recovery, latest 5,000 events and issuer attribution. Delete a pool containing kept agents and confirm full cleanup.
- Compare reader and maintainer pages and depth-one JSON/XML at 12 online of 30. Verify redaction at deeper selections and direct access. Restart with `-Djenkins.agentpools.enabled=false` on the controller JVM. Confirm hidden surfaces, unavailable commands and enrollment, paused cleanup and preserved state after re-enable.

## Scale and rollout

On eight vCPUs provision 300 free slots and unique allowed names. Release 300 prepared HTTPS clients together with an unlimited default token. Measure wall time, individual latencies and committed IDs. Require 300 successes within 60s and no-hook p95 below 500ms. Repeat with one ten-second delayed inventory call and require fast calls to finish before it. Compare minute counts, refusal codes, hook durations and 24h utilization against fixture timestamps.

For Swarm migration map `-labels` to labels, `-name` to name and `-executors` to executors. Retire old registrations safely or select fresh names. Replace saved launch templates before their embedded seven-day default expires or immediately after revocation. Rotation does not rewrite deployed copies.

Have each partner lead independently issue, launch, trace and retire a host. Sample successes for complete issuer attribution. Track median boot-to-online below two minutes by May 2027, compare provisioning tickets six months before and after LTS for a 50% reduction, and survey baseline Swarm users after one year for at least 30% migration.
