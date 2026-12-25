# Validate inbound webhook triggers

Run these checks on a build containing the implementation. Use a disposable Jenkins home, JDK 21 or 25, Maven 3.9.6+, Bash, curl and Python 3. From the repository root, build and launch the development controller following [the contributor guide](../../CONTRIBUTING.md).

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run -Dhost=127.0.0.1
```

Open `http://localhost:8080/jenkins/`, complete setup and create a Freestyle job named `dispatch`. Set its quiet period to zero and declare string parameters BRANCH, GIT_SHA and ENV with recognizable defaults. Create a Generic hook as its owner, select event `trigger`, set ref glob `refs/heads/main` and map the parameters to `$.ref`, `$.after` and `$.env`. Keep the displayed URL and one-time secret. Use a disposable test account with Item/Read and an API token to inspect history.

## Submit a delivery and its concurrent retry

In Bash, substitute the copied hook URL below. Enter the secret when prompted. The example signs precisely the bytes sent by curl.

```bash
HOOK_URL='http://localhost:8080/jenkins/webhook/<hook-id>/'
read -rsp 'One-time hook secret: ' HOOK_SECRET
echo
body='{"ref":"refs/heads/main","after":"abc123","env":"staging"}'
sign() {
  HOOK_SECRET="$HOOK_SECRET" python3 -c 'import hashlib,hmac,os,sys; print("sha256=" + hmac.new(os.environ["HOOK_SECRET"].encode(),sys.stdin.buffer.read(),hashlib.sha256).hexdigest())'
}
sig=$(printf %s "$body" | sign)
delivery="validate-$(date +%s)-$$"
send() {
  curl -sS -w ' HTTP %{http_code}\n' -H 'Content-Type: application/json' \
    -H "X-Jenkins-Signature: $sig" -H "X-Jenkins-Delivery: $delivery" \
    --data-binary "$body" "${HOOK_URL}?ENV=production"
}
send & first=$!
send & second=$!
wait "$first"
wait "$second"
```

Both responses should be 202 and contain the same `delivery`. The job's Webhooks history should show one triggered row, one duplicate and one distinct build. Inspect the build parameters for the main ref, `abc123` and `production`. Check the build cause for the hook name, delivery ID and source IP. Inspect the expanded API as a reader (curl prompts for the API token).

```bash
hook_id=${HOOK_URL%/}
hook_id=${hook_id##*/}
curl -fsS -u reader "http://localhost:8080/jenkins/job/dispatch/webhooks/$hook_id/deliveries/api/json?depth=1"
```

Verify the expanded history preserves the query and payload and masks the signature. Repeat with a fresh ID and a different signed ref. Ask a reader to identify the received ref and configured pattern from the filtered row. Change the filter and redeliver that row as a builder. Expect a linked `original-r1` attempt and a build using current settings. A read-only user can inspect both attempts.

## Exercise routing, migration and callbacks

| Fixture and action | Observable result |
| --- | --- |
| Create a GitHub hook for push and pull_request. Use the provider's test delivery or send a signed main push with the event and ID headers in the [preset table](spec.md). Repeat using GitHub's form encoding, signing the encoded bytes. | The designated commit and branch reach the build. A different event or ref appears as filtered. |
| Add three full-name targets (including a folder job), repeat one target, and declare ENV on only two jobs. Send a fresh signed alert. Edit as another configurer. Revoke the owner's build permission on one target before sending again. | Each eligible job starts once with only declared parameters. Query ENV wins. The editor does not become owner. The revoked target receives no build. Hidden target details are absent for a reader lacking access. |
| On an approved callback test receiver, return 503 for the first POST and 200 for the second. Select its URL using the query while the mapping and setting identify different approved receivers. Hold one of two target builds open, complete the first successfully, then fail the held build. | The selected receiver gets no final POST before both finish. Its two attempts contain the same aggregate FAILURE and both build links. Verify history records status, latency and a masked excerpt bounded to 4 KiB. |
| Convert an existing Freestyle remote-token job from its configuration banner. Exercise the old trigger and the new Generic hook individually. Transfer ownership, rotate the secret and submit a fresh signed request with each secret. | Both trigger mechanisms work after conversion. Only the new secret authenticates after rotation. Audit identifies the converter, editor, new owner and rotator. Rejected requests cannot be replayed or reserve an ID. |
| Export with CLI get-job, round-trip through update-job, then through the configuration form. With optional integrations installed, round-trip the same fixture via Job DSL and JCasC job provisioning. Exercise list, create, delete and redeliver CLI commands as a reader, configurer and builder. | IDs, owner and protected configuration survive supported round-trips. Listings omit secrets, new secrets appear once, and authorization matches the job UI. Verify Freestyle and Pipeline behavior, including the Pipeline Graph View started-by text on a compatible plugin installation. |

## Automated checks and operating targets

From a normal build (without quick-build), use the reactor to run the planned webhook tests in core and the test harness. Check the Surefire reports for matching classes and nonzero executed test counts.

```sh
mvn -am -pl core,test -Dtest='*Webhook*Test' -Dsurefire.failIfNoSpecifiedTests=false test
```

- In a JenkinsSessionExtension fixture, block dispatch after durable acceptance, restart against the same home, and retry the same ID. Repeat at queue insertion and immediately after run start. Also force an ungraceful stop in a forked controller at the queue persistence boundary. Release each barrier and verify exactly one run per eligible target and retained records after recovery.
- Exercise GitLab, GitHub form/JSON, Bitbucket Cloud and Generic using the [interface contracts](contracts/). Verify bad authentication, disabled hooks, malformed JSON, 5 MiB plus one byte, missing IDs, the 21st hook, retention rollover with a pending original, and multibyte mapping boundaries against the specification. Run dispatch with the owner removed and replay with the caller's target permission revoked. Check that ineligible builds never start.
- Use an instrumented worker barrier in the load fixture. Fill 10,000 pending slots with distinct authenticated IDs. The next unique submission receives a retryable 503 and succeeds when a slot frees. For latency, remove the barrier, warm the controller and offer 50 distinct deliveries per second for five minutes. Record response codes, accepted request p99 (target ≤200 ms), pending depth, delivery outcomes per minute, callback success ratio and time to build start. Compare queue-lock hold time against ordinary scheduling under the same workload. Record hardware, executor count, quiet period and payload size alongside results.
- Repeat the start-latency measurement on partner controllers with available executors and a timestamped push fixture. Target median push-to-build-start below five seconds. Capture pre-release remote-trigger job counts and six months of support volume for the later conversion and support comparisons in [SC-3 and SC-4](spec.md).
