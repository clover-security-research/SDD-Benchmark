# Quickstart: Validating Inbound Webhook Triggers

## Prerequisites
- JDK 17 and Maven as required by the repository README
- A dev instance: `mvn -pl war -am jetty:run` (or the repository's documented dev run), logged in as an admin
- A parameterized freestyle job `demo` with `BRANCH` and `GIT_SHA` string parameters

## Automated checks
```bash
mvn -pl core test -Dtest='jenkins.webhook.*Test'
mvn -pl test test -Dtest='jenkins.webhook.*Test'
```
Expected: all pass, including the permission, duplicate-concurrency, restart and SSRF suites.

## Manual scenarios
1. **Create a hook (US1)**: job → Webhooks → Add, preset Generic. Copy URL and secret (shown once). Reload: secret is gone.
2. **Signed delivery**: see [contracts/http-receiver.md](contracts/http-receiver.md) for the exact headers.
   ```bash
   BODY='{"event":"push","ref":"refs/heads/main","sha":"abc123"}'
   SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.* //')
   curl -i -X POST "$JENKINS/webhook/$HOOK_ID/?ENV=prod" -H "X-Jenkins-Signature: sha256=$SIG" -H "X-Jenkins-Delivery: d-1" -d "$BODY"
   ```
   Expect `202` with `{"delivery":"d-1"}`; a build starts with cause "Started by webhook…".
3. **Bad secret**: same call with a wrong signature gives `403`, and the Deliveries tab shows a `rejected` row without body.
4. **Duplicate**: repeat step 2 (also twice in parallel): one build, second row `duplicate`.
5. **Filter and debug (US2)**: set ref pattern `refs/heads/release/*`, resend with another delivery ID; as a read-only user open Deliveries and see `filtered` with ref and pattern. Redeliver button is absent for that user; `redeliver-webhook` is refused.
6. **Owner (US5)**: as user B edit the hook; owner stays A; history shows B. Remove A's Build permission: next delivery shows an `error` outcome, no build.
7. **Callback (US6)**: configure the callback URL to a local listener on an admin-allowed host. After the build ends, one signed JSON arrives; the delivery shows status/latency/body. A loopback URL not on the allow-list is refused and recorded.
8. **CLI/REST (US8)**: `java -jar jenkins-cli.jar create-webhook demo --preset generic --name ci` (secret printed once); `curl $JENKINS/job/demo/webhooks/api/json` shows no secret. Export `config.xml`, import into another job: refused if the ID is taken.
9. **Convert (US8)**: on a job with "Trigger builds remotely" choose Convert to webhook; a Generic hook with that secret appears.
10. **Admin (US9)**: Manage Jenkins → System → Webhooks; change history size; restart with `-Djenkins.webhook.enabled=false` and confirm no UI/endpoint, config intact.
11. **Restart (SC-010)**: send deliveries, restart mid-processing, confirm each builds exactly once.
