# Validate the implemented feature

Run from the checkout root after implementation. Use JDK 21 or 25, Maven 3.9.6+, an isolated controller home, the Folder plugin and configured controller URL. The proposed ServiceAccount-prefixed test fixtures should install test-only provider keys, configure two local HTTPS issuers and supply a controllable clock. Include optional plugins for the Replay, Credentials/View and JCasC integration cases.

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core,test -am -Dtest='ServiceAccount*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl war hpi:run
```

Verify the focused run reports actual tests in both core and test. For manual checks create payments/deploy, platform/shared/deploy, platform/shared-private/deploy and payments/pr-checks. Give Dana Configure on payments and Read/Build on platform/shared, with a child restriction on one job. Give Priya only payments Read. Set JENKINS_URL to the configured controller root and use HTTPS whenever sending live credentials.

1. As Dana create payments/deployer and select local Read/Build/Cancel and shared Read/Build. Submit a grant with a missing permission, confirm all errors and previous scope. Create two named static tokens. Trigger both authorized jobs, inspect causes, deny Configure, the prefixed sibling and restricted child. Move the shared job out and repeat. Revoke one token and check the other still works. Disable the account and repeat the request immediately.
2. Register the two issuers. Re-enable the account and use a single rule for both explicit mirror origins with branch main and event push. Add a PR-only rule scoped to pr-checks for 30 minutes. Obtain a fresh assertion whose audience equals JENKINS_URL and save only the JSON request described in the contract to a mode-0600 temporary file. With jq and curl installed, run in a disposable shell with tracing disabled:

   ```sh
   umask 077
   work=$(mktemp -d)
   trap 'rm -rf "$work"' EXIT
   curl --fail-with-body -sS -H 'Content-Type: application/json' \
     --data-binary "@$REQUEST_JSON" "${JENKINS_URL%/}/service-accounts/exchange" > "$work/result"
   jq -er '.token' "$work/result" > "$work/bearer"
   jq -er '.account + ":" + .token' "$work/result" > "$work/basic"
   curl -fsS "${JENKINS_URL%/}/jnlpJars/jenkins-cli.jar" -o "$work/cli.jar"
   for mode in -http -webSocket; do
     java -jar "$work/cli.jar" -s "$JENKINS_URL" "$mode" -bearer "@$work/bearer" who-am-i
     java -jar "$work/cli.jar" -s "$JENKINS_URL" "$mode" -auth "@$work/basic" who-am-i
   done
   ```

   REQUEST_JSON points to the protected request file. Expect payments/deployer on all four calls. Repeat for each mirror and verify provider/run in each build cause. Retry after a lost response, compare secrets inside the fixture, and check the ten-minute reuse boundary. Exercise PR, PR-target, merge request, missing/unknown event, unapproved mirror, absent claim, expired/not-yet-valid assertion, wrong audience and failed verification. Only explicit PR validation can access pr-checks. Remove its rule and verify the next request fails. Repeat the transport matrix with static credentials.
3. Run the concurrency fixture with warm issuer keys, 256 distinct job contexts in 60 seconds and concurrent duplicate deliveries. Time the complete POST through response receipt, calculate p95, require under 150 ms and verify each response and subsequent job attribution against its caller. Run 4,000 authenticated API calls per minute with file-access instrumentation around the credential-check path. Require zero configuration XML reads/writes from routine checks. Rotate provider keys and check bounded single-flight refresh.
4. Issue a twelve-hour credential and use the restart harness with unchanged controller home and keys. Advance the clock three hours, restart, advance to seven hours and complete the job with that credential. In separate tests remove a grant, disable an account and remove/recreate a rule before restart. Confirm denial on the first affected operation, including on a previously connected CLI. Check a human build's executor identity against its pre-feature baseline.
5. Generate 201 distinguishable attempts. As Priya inspect exactly the newest 200, compare mismatched conditions and simulate a corrected draft. Test a fresh assertion. Check labels, absence of side effects, and that captured credentials appear nowhere in history, logs, persisted diagnostics or API exports. Verify Priya cannot edit policy.
6. Import a bot through preview/confirm and use its original token afterwards. Apply both configuration fragments, reload twice, and verify stable bindings and rejection of an invalid update. Inspect actor, operation and time for owner changes in both account history and INFO logs. Compare counts and listener events with observed operations. Repeat startup without optional permission plugins.

See the [interface contract](contracts/service-accounts.md) for response codes and the [data model](data-model.md) for revocation and retry invariants.
