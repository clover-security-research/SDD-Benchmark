# Validate inbound webhook triggers

Run after implementation on an isolated controller with JDK 21 or 25, Maven, curl, OpenSSL, configured HTTPS root URL and a test security realm. From the repository root run the proposed focused suites and development server.

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core,test -Dtest='Webhook*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl war hpi:run
```

Confirm both modules actually report webhook tests. Give a named owner Read, Configure and Build on three enabled Freestyle jobs. Set quiet period to zero and define BRANCH and ENV on two jobs only. Create an enabled Generic hook selecting trigger on the first job, add the others and copy the URL and one-time secret. Map ENV from $.environment and require refs/heads/main.

```sh
url='https://ci.example/webhook/<hook-id>/'
secret='<one-time-secret>'
body='{"event":"trigger","ref":"refs/heads/main","environment":"dev"}'
sig=$(printf %s "$body" | openssl dgst -sha256 -hmac "$secret" -hex | awk '{print $NF}')
send_delivery() {
  curl -si -H 'Content-Type: application/json' -H "X-Jenkins-Delivery: $1" \
    -H "X-Jenkins-Signature: sha256=$sig" --data-binary "$body" "${url}?ENV=stage"
}
send_delivery demo & send_delivery demo & wait
```

Expect two 202 receipts for demo, one duplicate and one build per job. Verify stage on declaring jobs only and check cause, delivery and IP. Query overrides are unsigned. Use HTTPS and job-side value validation. Use disposable secrets for shell testing.

## Acceptance checks

1. Restart and resend demo. Expect no extra build. Change body without resigning and send a fresh ID for 403. Recompute sig and reuse that ID to prove no reservation. Sign a feature ref and inspect the mismatch. Repeat with all [preset fixtures](contracts/webhooks.md), including form bytes. Assert 400, 405, 413, 415 and 503 boundaries and no work on failures.
2. Pause executors, submit a new ID and revoke owner Build before release. Verify denied targets never execute. Repeat with removed owner, restricted editor, downstream job, scoped credentials and resumed Pipeline. Check Graph View attribution. Exercise copies, forged XML, rotation, transfer and the 21st hook across UI and automation.
3. Compare API, CLI and UI as reader and builder after restart. Use synthetic credential markers and markup in every field. Expect redacted inert content and hidden inaccessible jobs. Replay an authenticated arrival after changing mappings. Verify linked suffix, requester, current values and unchanged parent. Deny reader, ambiguous CLI and failed-proof replay.
4. Approve a controlled HTTPS receiver returning 503 then 200. Finish jobs in reverse order with one failure. Check one combined failure report retried once and no new builds. Test blocked redirects, timeout, cancellation, zero runs and retention eviction during outstanding work against [the model](data-model.md).
5. Convert a legacy token job. Sign with that token and independently exercise its existing remote trigger. Round-trip XML, update-job, DSL and CasC. Check copied jobs have no active hook. Restart with -Djenkins.webhooks.enabled=false and then restore defaults. Verify suspension and configuration survival.
6. Use the integration harness to interrupt admission, queue handoff, run start and callback retry. Compare durable receipts with runs by dispatch ID. Fill 10,000 waiting slots with workers paused and simulate write failure. Retry after recovery. Verify retention independently on two hooks.
7. Drive 50 unique signed deliveries/s for ten minutes with idle executors available. Record body sizes, controller hardware, accepted p99 ≤200 ms, queue lock distributions against ordinary builds, outcome counts and callback success. Require zero extra or unauthorized builds and complete aggregate reports for reachable receivers within retry allowance.

For partner acceptance measure median provider push to start under five seconds and have one developer at each of four partners explain a filtered event unaided. At LTS record legacy job cohort and preceding six months of support tickets. Compare six-month ticket reduction against 50% and one-year conversion against 40%.
