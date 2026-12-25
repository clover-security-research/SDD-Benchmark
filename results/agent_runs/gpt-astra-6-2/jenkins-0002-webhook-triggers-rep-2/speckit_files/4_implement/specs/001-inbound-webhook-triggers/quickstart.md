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

## Working-tree validation on 2026-12-25

The local validation used Corretto 21.0.13, Maven 3.9.11 and a private plugin-equipped Jenkins controller. Job DSL and JCasC provisioning preserved the hook configuration through a round trip. Repeating a signed delivery started one Pipeline. A second Pipeline continued after a controller restart under the hook owner's identity. Pipeline Graph View displayed the webhook cause. A pending Freestyle delivery stayed paused during a feature-off restart and completed once after re-enabling the feature.

External acceptance remains open. The Pipeline Graph View UX team and partner operators have not reviewed these results. At the first weekly release, capture the consenting partners' remote-token job count and retain the same denominator for the one-year conversion comparison. At the first applicable LTS release, freeze the prior six months of support counts and compare them with the following six months. Partner push-to-start timestamps and reader diagnosis observations require access to those installations.

The feature-off controller returned HTTP 404 for the exact public POST and the job action. For the planned 23 February 2027 weekly release, the one-year conversion checkpoint falls on 23 February 2028. For the planned June 2027 LTS, the support comparison falls in December 2027. Anchor both checkpoints to the actual release dates if they change.

Queue-lock comparison on an Intel Xeon Platinum 8488C used 50 interleaved scheduling pairs per second, 50 warmup pairs and 300 measured pairs. Ordinary queue insertion held the lock for 0.440 ms at p50 and 7.915 ms at p99. Marked insertion took 0.470 ms and 8.936 ms respectively. These measurements include ordinary Jenkins scheduling and exclude time waiting to acquire the lock.

Four forced-stop harness trials passed using a separate Jenkins JVM and the same controller home across each restart. They interrupted execution after durable intake, after queue persistence, after saving the Run, and after the durable start receipt. Retrying the provider ID produced one correlated build in each trial. The history harness also verified reader-visible JSON at multiple depths, including after secret rotation and with an inaccessible target.

On the local plugin controller, five timestamped Generic pushes ran a Freestyle job with a zero quiet period. Elapsed times from sender timestamp to Jenkins build timestamp were 273, 104, 88, 49 and 78 ms (median 88 ms). A maintenance-branch push showed the filtered decision, the observed ref `refs/heads/maintenance` and the expected ref `refs/heads/main`. Partner measurements remain outstanding.

The functional reactor executed five core tests and 24 Jenkins harness tests with zero failures, errors or skips. Coverage included all four presets, ordinary and forced restart, UI disclosure, CLI authorization, redacted config export and import, legacy token conversion, routing, replay, callback aggregation and retries. A separate opt-in load fixture checks capacity and measures HTTP acknowledgement time on the client.

Performance investigation on the shared XFS volume found a long tail in durable writes. A separate probe using 320 4 KiB writes and fdatasync on that volume measured p50 16.4 ms, p95 122.7 ms, p99 279.8 ms and a maximum of 1,326.9 ms. The initial serialized implementation measured 5,981 ms client p99 and 7,428 pending at the end of the five-minute trial. A subsequent grouped-commit run accepted all 15,000 requests, measured 905 ms p99, and ended with zero pending. These are intermediate measurements. The implementation retains the requirement to flush the receipt before returning HTTP 202.

### Final capacity and latency run

The controller used two executors, four dispatch workers, a zero quiet period, the default 500-row history and a 41-byte Generic payload. The JVM saw 192 logical processors on the shared Xeon Platinum 8488C host. Both the sender and controller ran locally. The event filter deliberately excluded the probe event so the load fixture measured admission and dispatch independently of executor availability.

| Check | Result |
| --- | --- |
| Pending capacity | 10,000 accepted while dispatch was paused. The next distinct authenticated delivery received 503 with Retry-After. Its retry received 202 after capacity freed, and the backlog drained. |
| Warmed acknowledgements | 100 warmup deliveries, followed by 50 requests/s for five minutes. All 15,000 received 202. Client p99 was **914 ms** against the **200 ms** SC-1 target. Four deliveries were still pending at the end of the measurement. |
| Last-completed-minute telemetry | Four full minute windows reported 2,982, 3,018, 2,997 and 2,813 accepted deliveries. The same windows reported 2,962, 3,038, 2,997 and 2,829 filtered outcomes. Each had zero build starts and zero logical callbacks, so the callback success ratio and build-start percentiles have no samples in this fixture. |
| Queue lock | At 50 interleaved pairs/s, ordinary scheduling held the lock for 0.417 ms at p50 and 2.350 ms at p99. Webhook scheduling took 0.500 ms at p50 and 2.094 ms at p99. Queue acquisition during the five-minute trial had a p99 of 0.016 ms. |

SC-1 remains open on this storage. During profiling, 492 recorded journal force calls above the profiler's event threshold had a p99 of 524 ms and a maximum of 1,555 ms. Re-run the same load fixture on the intended controller storage for release qualification.
