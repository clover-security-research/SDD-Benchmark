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
