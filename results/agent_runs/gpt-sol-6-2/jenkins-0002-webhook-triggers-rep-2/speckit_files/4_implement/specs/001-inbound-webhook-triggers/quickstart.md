# Validate Inbound Webhook Triggers

Run these commands after implementation from the repository root. Use JDK 21 or 25, Maven 3.9.6+, curl and OpenSSL. Use a disposable Jenkins home, a local executor and an authenticated administrator for fixture setup.

```sh
mvn -am -pl war,bom -Pquick-build clean install
WEBHOOK_TEST_HOME=$(mktemp -d)
JENKINS_HOME="$WEBHOOK_TEST_HOME" java -jar war/target/jenkins.war \
  --httpListenAddress=127.0.0.1 --httpPort=8080
```

Create a Freestyle job named `webhook-demo` and add a string parameter named `BRANCH`. As a user with Item/Configure and Item/Build, create an enabled Generic hook with event `push`, ref glob `refs/heads/main`, and `BRANCH` mapped from `$.ref`. Copy the hook ID and its one-time secret. In another shell, replace the placeholders and send the same delivery twice in parallel.

```sh
base=http://127.0.0.1:8080
hook='<hook-id>'
secret='<hook-secret>'
body='{"event":"push","ref":"refs/heads/main"}'
signature=$(printf '%s' "$body" | openssl dgst -sha256 -hmac "$secret" -hex | awk '{print $NF}')
send() {
  curl -sS -i -H 'Content-Type: application/json' \
    -H "X-Jenkins-Signature: sha256=$signature" \
    -H 'X-Jenkins-Delivery: validation-1' --data-binary "$body" \
    "$base/webhook/$hook/?BRANCH=main"
}
send &
send &
wait
unset secret signature
```

Expect two 202 responses with the same ID, one queued build with `BRANCH=main`, and one duplicate in history. Confirm the cause shows the hook, delivery ID and source IP. Restart the controller with the same home. Resend the same signed event and verify duplicate history survives with no further build. Use the [ingress contract](contracts/ingress.md) for preset inputs and expected errors.

| Scenario | Validation |
| --- | --- |
| Authentication and filtering | Send an invalid signature on the same hook and expect 403 and metadata-only diagnostics. Send a correctly signed distinct ID with a different ref and expect 202, a filtered reason and no new build. Disable the hook and repeat both authentication cases. |
| Routing and identity | Add two jobs with different parameter definitions, deny the owner Build on one of them, and edit as a different Item/Configure user. Send a distinct signed delivery. Verify owner identity, target-specific defaults, and a reason for the skipped target. Exercise invalid values and a queued cancellation. |
| History and replay | Sign in as a read-only user and inspect redacted UI and JSON details. Verify replay is denied. Give a second user source Build and access to one target, replay after changing the filter, and verify the new linked ID, current filters, and per-target checks for both caller and owner. Time the diagnose-and-replay walkthrough against five minutes. |
| Callback | Approve a controlled HTTP test receiver in global settings. Configure the receiver to return 503 once then 200. Submit a distinct delivery that queues two builds and selects that callback. Delay one build, then verify the receiver sees no early POST and sees the same summary and idempotency key across two attempts. Inspect history for final status, timing and redaction. Exercise a redirect to an unapproved origin and verify it receives no request. |
| Administration | Use the [CLI contract](contracts/management-and-callback.md) to create, list, replay and delete a hook. Round-trip an authorized job configuration export on the same controller and verify the hook works. Convert a legacy token and verify the Generic hook and legacy endpoint. Lower the history limit, then restart with `-Djenkins.webhooks.enabled=false` before `-jar` and verify the action and webhook processing are disabled. |
| Load and metrics | Drive 50 signed valid deliveries/s with distinct IDs while a test fixture delays scheduling off the intake threads. Measure response latency and check that at least 99% receive 202 within 200 ms. Drive past pending capacity and verify retryable 503. Observe the controller's JMX backlog, outcome, acknowledgement, build start and callback measurements. Measure median push-to-build start separately with available executors against five seconds. |

Run the planned unit and controller suites once their classes exist.

```sh
mvn -pl core,test -am -Dtest='Webhook*Test' -Dsurefire.failIfNoSpecifiedTests=false test
```

The suite should cover all four signature/token formats, GitHub form decoding, rejected-ID reuse, concurrent duplicate claims across restart, capacity, config round-trip, owner authorization, callback policy, and redaction parity. Verify cause rendering in a Pipeline Graph View installation with the Pipeline UX team.

Delivery files live under `JENKINS_HOME/webhooks`, keyed by hook ID so job renames and moves preserve history. Copies get fresh IDs and credentials. A user-initiated copy assigns the copying user as the new owner.

## Local validation results

A disposable Jenkins 2.591-SNAPSHOT controller ran on JDK 21. The Generic ingress accepted all 250 signed requests sent at 50 deliveries per second while the fixture delayed each scheduling decision by 75 ms. Of those requests, 248 were accepted within 200 ms. Acknowledgement p99 was 173.47 ms. A separate sample of 10 deliveries with available executors and a zero-second quiet period had a median receipt-to-build-start time of 39.5 ms.

The walkthrough reproduced a duplicate, diagnosed a ref-filtered attempt, changed the hook rule, and successfully redelivered against the updated rule. It preserved the replay linkage and duplicate claim after restarting the controller. The controller test suite exercises the other three presets, callback aggregation and retry, replay authorization, and admission backpressure.

## External validation tracking

| Criterion | Validation owner and evidence to capture | Status |
| --- | --- | --- |
| SC-003 | Design partners record elapsed time to identify a filtered attempt and replay it without administrator help. The Pipeline UX team checks the hook ID, delivery ID and source IP in Pipeline Graph View against the same run's cause API. | Pending design-partner walkthrough and Pipeline UX review |
| SC-005 | Design partners capture the median time from intake receipt to build start with available executors. Record acknowledgement p99 separately. | Pending design-partner measurements |
| SC-006 | Release and support teams record the support ticket baseline and legacy-trigger job count at LTS availability. Compare tickets at six months and converted jobs at one year. | Pending LTS availability |
