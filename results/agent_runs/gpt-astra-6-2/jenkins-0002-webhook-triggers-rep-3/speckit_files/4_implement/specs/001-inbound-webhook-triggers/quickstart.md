# Validate inbound webhook triggers

Run against a disposable controller once the feature is implemented. Use JDK 21 or 25, Maven 3.9.6+, curl, OpenSSL and a shell. From the repository root build and start the WAR following CONTRIBUTING.md:

```sh
mvn -am -pl war,bom -Pquick-build clean install
export JENKINS_HOME="$(mktemp -d)"
java -jar war/target/jenkins.war --httpPort=8080
```

Complete Jenkins setup. Configure two Freestyle jobs with string parameters BRANCH, GIT_SHA and ENV. Give an owner Read/Configure/Build on both. Add a reader with Read only and a teammate with Configure/Build. For the integration pass install Pipeline, Pipeline Graph View, Job DSL and Configuration as Code in the test controller. Use a second job that can be made to fail and a controlled HTTP recorder approved for both jobs.

## Signed receipt and retry

In the first job's Webhooks view create a Generic hook for event trigger, glob refs/heads/main, with BRANCH from $.ref, GIT_SHA from $.after, and ENV from $.env. Approve the second job and save the one-time secret. Run the following in another shell, substituting the URL and secret. Use the exact same body bytes for signing and sending.

```sh
url='http://localhost:8080/webhook/<hook-uuid>/'
secret='<one-time-secret>'
body='{"ref":"refs/heads/main","after":"abc123","env":"development"}'
sig=$(printf %s "$body" | openssl dgst -sha256 -hmac "$secret" -binary | od -An -v -tx1 | tr -d ' \n')
send() {
  curl -si -H 'Content-Type: application/json' -H "X-Jenkins-Signature: sha256=$sig" \
    -H "X-Jenkins-Delivery: $1" --data-binary "$body" "${url}?ENV=$2"
}
send quick-1 staging &
send quick-1 staging &
wait
send quick-2 production
```

Expect three 202 responses, two accepted originals, one duplicate and two builds per job. Check the requested revision, environments and owner identity. Remove ENV from the second job and send a fresh ID. Only the first job should receive ENV. Verify the build cause and Pipeline started-by text. Repeat with four eligible jobs including a repeated target and with each provider fixture from the [delivery contract](contracts/delivery.md).

## Acceptance scenarios

| Exercise | Expected observation |
| --- | --- |
| Change ref to refs/heads/topic and recompute signature. Inspect as reader. | Filtered record shows expected glob and received ref. No builds. Reader can diagnose without logs. |
| Have teammate edit the filter, then Take ownership. Trigger after each operation. | First builds run as original owner, subsequent builds as teammate. Audit shows actors and changed field names. Removing primary Build blocks all dispatch. Removing secondary Build records partial dispatch. |
| Rotate secret and disable hook. Send old credential and then current credential with the same fresh sender ID. | 403/rejected then 202/disabled. Rejected record cannot be replayed. Reader sees no secret, signature, cookies or sensitive values in UI or depth=1 API. |
| Re-enable and replay an authenticated original from Deliveries. Repeat via CLI and authenticated POST. | Each replay links to original with a unique -r<n> suffix and uses current mappings. Original stays unchanged. Read-only caller cannot replay. |
| Configure approved callback recorder, let one build fail and delay the other. Respond 503 then 200. Repeat with a dynamic URL and an out-of-scope redirect. | No early POST. Both results and overall FAILURE appear in one logical payload, retry carries same identity, status, latency and preview visible. Denied redirect receives nothing. |
| Export/import job config via update-job, Job DSL and JCasC. Try a 21st hook and an unauthorized target on each write path. | Authorized round trip preserves UUID, owner and protected secret. Invalid updates leave prior state usable. Teammate edits retain ownership. |
| Convert a job using a legacy remote token. Restart with -Djenkins.webhooks.enabled=false before -jar, then restart normally. | Original remote trigger works throughout. Converted Generic hook accepts requests signed with existing token when enabled. Feature UI and receiver disappear while disabled. |

Use the exact routes and command forms in the [management contract](contracts/management.md). For example download the CLI jar from the running controller and set JENKINS_USER_ID and JENKINS_API_TOKEN for the test principal:

```sh
curl -fsS -o jenkins-cli.jar http://localhost:8080/jnlpJars/jenkins-cli.jar
java -jar jenkins-cli.jar -s http://localhost:8080/ list-webhooks primary
java -jar jenkins-cli.jar -s http://localhost:8080/ redeliver-webhook primary quick-1
```

## Automated release checks

From the root run the proposed webhook suites after implementation:

```sh
mvn -pl core,test -am -Dtest='jenkins.webhooks.*Test' -Dsurefire.failIfNoSpecifiedTests=false test
```

Confirm Surefire reports actually include the webhook unit and integration classes. In the restart harness, inject stops before/after journal flush, queue insertion, durable start, terminal result and callback acknowledgement. Redeliver the same provider ID after restart, inspect the queue and completed runs, and assert one build per eligible target and a separate duplicate record. Cover disabled jobs, cancellations, run deletion, missing users and partially completed fan-out.

In a controlled run send 50 signed requests/s with unique IDs for five minutes, recording client round-trip times and HTTP status. Repeat with executors occupied. Check p99 acceptance ≤200 ms, durable count equals accepted originals, and queue wait does not stall receipt. With dispatch paused, fill 10,000 outstanding slots, verify retryable 503 on the next request, then drain and retry. Measure partner push-to-build-start separately with executors available. Cross-check per-minute outcome counts, acceptance latency, backlog, time to start and callback success against journal/build timestamps. Verify that application journal I/O, payload parsing and network calls never run under the Jenkins queue lock.

## Working-tree validation, 25 December 2026

Corretto 21.0.13 and Maven 3.9.9 built Jenkins core and the WAR. The reactor passed 4 webhook unit tests and 18 Jenkins harness tests. All 20 existing tests in BuildAuthorizationTokenTest, BuildAuthorizationTokenMigrationTest, ItemGroupMixInTest and JobPropertyTest passed. The frontend suite passed 43 tests. The feature adds no Maven runtime dependency. The successful reactor skipped SpotBugs. An earlier run with SpotBugs enabled failed with 2,642 reports across core, including 2,592 classes skipped as too large for analysis.

### Functional and compatibility checks

- Signed Generic requests completed Freestyle and Pipeline builds. The Pipeline Graph View stages page, build page and console showed the hook name, delivery ID and source IP. After restart, resending the Pipeline provider ID returned 202 and left exactly one run.
- Job DSL and JCasC provisioning preserved the explicit trusted owner. The hook list, configuration form, individual delivery, history and JSON API returned 200.
- The Freestyle restart harness restored fan-out after an unacknowledged secondary queue insertion and verified one run per target under the owner. Reconciliation of private queued jobs has a dedicated occupied-executor regression test.
- An Item/Read user could see the received ref, expected glob and mismatch reason. HTML and REST withheld protected inputs and unreadable secondary builds. Callback tests covered redirects, deadlines, 5xx retries, cancellation, redacted responses and restart after an interrupted acknowledgement.

### Local timing and saturation

Each sustained phase offered 15,000 unique signed requests at 50/s for five minutes on shared storage. Each unavailable-executor phase followed its available-executor phase on the same controller with its existing backlog.

| Implementation and executor state | HTTP 202 | HTTP 503 | Sender p99 |
| --- | ---: | ---: | ---: |
| Initial implementation, two available | 11,976 | 3,024 | 5,401 ms |
| Batched receipt writes, two available | 12,185 | 2,815 | 1,925 ms |
| Batched receipt writes, unavailable | 2,617 | 12,383 | 2,270 ms |
| Batched receipt and dispatch writes, eight available | 15,000 | 0 | 968 ms |
| Batched receipt and dispatch writes, unavailable | 15,000 | 0 | 1,305 ms |

The eight-executor run used 32 dispatch workers and the optional plugins. At the end, 2,864 deliveries awaited dispatch and 7,656 builds were in the Jenkins queue. After the unavailable-executor phase and controller shutdown, the journal had zero pending deliveries. The persisted queue held 25,516 distinct delivery IDs and the job had allocated 4,484 builds, accounting for all 30,000 accepted originals across both phases. A 25-second Java Flight Recorder sample recorded 302 webhook journal flushes longer than 10 ms, with a maximum of 318 ms. The busiest sampled Java method was the optional durable-task plugin's node scheduling check. The 200 ms sender p99 release target remains open.

In a separate unpaced test, 32 clients filled all 10,000 backlog slots in 26 seconds while dispatch was paused. All 10,000 requests received 202, the next received 503 and the controller reported exactly 10,000 pending. Resuming dispatch produced 10,000 filtered outcomes, pending returned to zero and retrying the refused ID received 202.

Before the sustained workload, 21 local requests had a median receipt-to-durable-start time of 379 ms. Partner push-to-start timing, reader acceptance and the support-ticket and legacy-job baselines require observations at participating installations. See the [release measurement handoff](plan.md#release-measurement-handoff).
