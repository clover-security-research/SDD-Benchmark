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
