# Validation after implementation

Use JDK 21, Maven, Git, curl and OpenSSL. Run from the checkout root. The Webhook tests below are planned suites.

```sh
mvn -pl core,test -am -Dtest='Webhook*Test,BuildAuthorizationToken*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl war -am package -DskipTests
JENKINS_HOME="$(mktemp -d)" java -jar war/target/jenkins.war --httpPort=8080
```

Put a trusted HTTPS reverse proxy in front of this isolated controller, preserve raw bodies and configure the external root URL and secure request scheme. Complete setup. Create a Freestyle job payments with string parameter BRANCH. As a user with Configure and Build, create a Generic hook selecting trigger. Copy its URL and one-time secret into local shell variables, replacing placeholders below.

```sh
url='https://ci.example/webhook/REPLACE-UUID/'
secret='REPLACE-WITH-ONE-TIME-SECRET'
body='{"event":"trigger","ref":"refs/heads/main"}'
sig=$(printf %s "$body" | openssl dgst -sha256 -hmac "$secret" -binary | od -An -tx1 | tr -d ' \n')
send_delivery() {
  curl -sS -i "$url" -H 'Content-Type: application/json' \
    -H "X-Jenkins-Signature: sha256=$sig" -H "X-Jenkins-Delivery: $1" --data-binary "$body"
}
send_delivery smoke-1 &
send_delivery smoke-1 &
wait
```

Expect two 202 responses and one build with BRANCH=refs/heads/main, owner identity and a duplicate row. Restart with the same home and repeat smoke-1. Verify no extra build. Rotate and send smoke-2 with the old proof. Expect 403 and no reservation. Recompute with the new secret and repeat successfully.

## Acceptance runs

- Repeat the [receiver matrix](contracts/webhooks.md) using the planned harness fixtures for GitHub JSON and encoded form, GitLab and Bitbucket. Exercise missing proof, changed bytes, malformed content, boundary sizes and concurrent IDs across hooks. Check HTTP outcomes, reservations and build counts.
- Add three distinct jobs plus a repeated name. Select a main-only glob, send main and feature refs, then two IDs with different ENV query overrides. Verify per-job defaults, validation, truncation and actual versus expected filter details. Revoke owner access while queued and verify no privileged fallback. Repeat on Pipeline across restart with Graph View installed.
- Compare reader UI and depth=1 API after restart. Check masking, inert input and hidden targets. Exercise all four CLI commands, denied and permitted retries, linked suffixes and current rules. Round-trip form, XML, update-job, DSL and CasC on a plugin-equipped test controller. Verify stable URL, protected secret and unchanged owner. Reject hook 21 and invalid paths atomically.
- Approve a controlled HTTPS recorder returning 503 then 200. Set callback_url, finish one build successfully and delay a failing second build. Expect silence until completion then identical combined FAILURE reports with one logical key. Verify timeout, redirect policy, cancellation, restart and history eviction against the [model](data-model.md).
- Convert a legacy token job and exercise both callers. Reduce retention to two, inspect separate histories and confirm active notifications finish. Check Administer restrictions and restart with -Djenkins.webhooks.enabled=false to verify shutdown behavior.
- Drive 50 distinct signed requests/s for ten minutes with capacity available. Compare client p99 to 200 ms and metrics to actual outcomes. Pause dispatch in the harness, fill 10,000 slots, expect 503 on the next new ID and acceptance of that ID after draining. Inspect queue lock duration against ordinary scheduling.
- For the February 23, 2027 weekly and June 2027 LTS, track partner median push-to-start below five seconds, zero unauthorized or duplicate starts and independent filter diagnosis at each partner. Compare monthly tickets six months after LTS to the prior 12-month average (50% reduction) and converted jobs after one year to the LTS legacy cohort (40% adoption).

## Local acceptance evidence, 25 December 2026

The reactor needs a packaged WAR for the integration harness in a fresh checkout. Use the following command on JDK 21 or 25.

```sh
mvn -pl core,test -am -Dtest='Webhook*Test,BuildAuthorizationToken*Test' -Dsurefire.failIfNoSpecifiedTests=false package
```

The focused package runs passed on both JDKs. The frontend suite passed 43 tests. The opt-in load fixture requires WEBHOOK_LOAD_URL and WEBHOOK_LOAD_SECRET for a Generic hook that filters the load-test event. Use an isolated controller with a trusted certificate. The external load run below used a separate HTTPS driver.

- **SC-01** An initial trial on the shared XFS volume fell behind at 50 requests/s and was stopped. Directory creation under the hook lock appeared in the thread dump. The repeat on tmpfs sent 30,000 distinct signed Generic events over loopback HTTPS in ten minutes. All returned 202, client p99 was 45.37 ms, the pending gauge drained to zero, and 500 records and no temporary files remained. These were filtered events on an intermediate WAR. This verifies the 200 ms target only for the fast-storage trial. Recheck on a production-like persistent volume with the final build. The integration fixture simulates a full 10,000-slot counter, checks 503 without a claim and retries after releasing capacity. A separate 500-sample queue lock probe reported p99 acquisition times of 0.80 ms idle, 4.35 ms during ordinary scheduling and 8.19 ms during webhook scheduling. These are wait times on a shared host, not measurements of exclusive hold duration.
- **SC-02** A local Freestyle build logged the configured owner. A sleeping Pipeline resumed across controller restart and finished successfully with the owner persisted. The Pipeline Graph View stages page displayed the webhook name, delivery ID and source IP. Collect partner push-to-start medians against the five-second target during the beta starting with the 23 February 2027 weekly.
- **SC-03** The HTTP fixture exercised the four providers, GitHub encoded forms, rotation, bad proofs and duplicate IDs. An HTTPS Pipeline retry after restart returned 202 with a duplicate receipt and no additional run. The owner-revocation check initially left the item blocked at node placement. The queue recheck and regression test address this case. A repeated target in a fan-out to Freestyle and Pipeline yielded two distinct runs and one completion report. A separate recorder responded 503 and then 200 with identical JSON and arrival key on both attempts. CasC applied worker, timeout, history and destination settings. Reloading Job DSL changed the job description and retained its hook UUID and owner.
- **SC-04** Local history and JSON showed decisions and masked proofs. Independent diagnosis by developers at each partner remains a February–June 2027 beta measurement.
- **SC-05** Establish the legacy-job cohort at the June 2027 LTS. Compare December 2027 ticket volume to the preceding pre-LTS 12-month monthly average, targeting a 50% reduction. Measure conversion of that cohort in June 2028 against the 40% target.

Controller approvals use one exact HTTPS URL per line. Direct connections require a literal IPv4 address, which pins approval to one address including for internal services. Prefix an exact URL with `proxy ` only when the configured Jenkins proxy enforces the destination network policy. Proxy bypasses fail closed for these entries. No destinations are approved by default.
