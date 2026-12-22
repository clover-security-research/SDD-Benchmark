# Quickstart: Validating Inbound Webhook Triggers

**Feature**: `001-inbound-webhook-triggers` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end. Wire formats are defined in [contracts/](./contracts/) and entities in [data-model.md](./data-model.md); they are not repeated here.

## Prerequisites

- JDK 21 (or 25), Maven 3.9+, and Node/Yarn as described in `CONTRIBUTING.md`.
- `curl`, `openssl` and `python3 -m http.server` (or any HTTP listener) for the callback receiver.
- A clean checkout of this branch.

## 1. Automated validation

```sh
# Fast unit tests (signature, JsonPath, redaction, glob, delivery-ID rules)
mvn -pl core -Dtest='jenkins.webhooks.**' test

# Integration tests (JenkinsRule)
mvn -pl test -Dtest='jenkins.webhooks.**' test

# Formatting / static analysis, as in CI
mvn -pl core,test spotless:check spotbugs:check
yarn lint
```

All of them must pass. The JenkinsRule suites map to the spec's user stories:

| Suite (in `test/src/test/java/jenkins/webhooks/`) | Covers |
|---|---|
| `WebhookEndpointTest` | US1 (202/403/404/405/413, disabled, filtered event), FR-016 per preset, US9-3 (token query param rejected) |
| `WebhookMappingTest` | US2 (mapping, ref glob, missing path, 4 KB truncation, undefined parameter, query override/ignore) |
| `WebhookDeliveriesViewTest` | US3 (Item/Read view, redaction, hidden jobs, Item/Read denied), FR-036/FR-037 |
| `WebhookDuplicateTest` | US4 (sequential and concurrent duplicates with a `CountDownLatch`, rejected IDs not claimed), 503 rollback |
| `WebhookOwnershipTest` | US5 (runs as owner, edit transfers ownership, FR-011 refusal, owner deleted/disabled/lost Build, XML owner spoofing, copy) |
| `WebhookFanOutTest` | US6 |
| `WebhookCallbackTest` | US7 (prefix allowlist, retries, redirects, single callback, no callback for filtered, cancelled → NOT_BUILT) |
| `WebhookRedeliverTest` | US8 (Item/Build required, runs as requester, crumb required, rejected not redeliverable) |
| `WebhookConvertRemoteTriggerTest` | US9 |
| `WebhookCliTest`, `WebhookConfigXmlRoundTripTest` | US10 |
| `WebhookRestartTest` (`RealJenkinsExtension` / `JenkinsSessionExtension`) | FR-033, FR-038, SC-010 (history survives, `received` → `interrupted`, callback after restart) |
| `WebhooksDisabledTest` (`jenkins.webhooks.enabled=false`) | FR-046 |

## 2. Manual end-to-end run

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run          # Jenkins at http://localhost:8080/jenkins/
```

Create users `alice` (Overall/Read, Job/Build+Configure+Read) and `reader` (Overall/Read, Job/Read) with the matrix or role strategy, or use "Logged-in users can do anything" for a quick smoke test. Then create a Freestyle job `payments-api` with string parameters `BRANCH` and `GIT_SHA`.

Set the shell variables:

```sh
J=http://localhost:8080/jenkins
```

### Scenario A: GitHub push starts a build (US1, US2)

1. As `alice`, open **payments-api → Webhooks → Add webhook**. Choose **GitHub**, events `push`, ref pattern `refs/heads/main`, and keep the default mappings. Save.
   **Expect**: the secret and URL are shown once with copy buttons. Reloading the page does not show the secret again.
2. Export `HOOK_ID` and `SECRET`, then send:

   ```sh
   BODY='{"ref":"refs/heads/main","after":"abc123","sender":{"login":"octo"}}'
   SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.* //')
   curl -si -X POST "$J/webhook/$HOOK_ID/" -H 'Content-Type: application/json' \
     -H 'X-GitHub-Event: push' -H 'X-GitHub-Delivery: d-1' \
     -H "X-Hub-Signature-256: sha256=$SIG" --data-binary "$BODY"
   ```

   **Expect**: `202 {"delivery":"d-1"}`. A build of `payments-api` starts with `BRANCH=refs/heads/main` and `GIT_SHA=abc123`. Its cause reads "Started by webhook … (delivery d-1) from 127.0.0.1, running as alice".
3. Send the same request again. **Expect**: `202`, outcome `duplicate`, no new build (US4).
4. Change the ref to `refs/heads/feature/x` and use delivery `d-2`. **Expect**: `202`, outcome `filtered` with the reason "ref `refs/heads/feature/x` does not match `refs/heads/main`".
5. Send with `X-Hub-Signature-256: sha256=00`. **Expect**: `403`. The request appears among rejected requests without body or header values.
6. `curl -si -X POST $J/webhook/0000000000000000000000000000000/` → **Expect** `404`.

### Scenario B: Deliveries tab for a reader (US3)

Log in as `reader` and open **payments-api → Webhooks → Deliveries**.
**Expect**: deliveries d-1 (triggered), d-1 (duplicate), d-2 (filtered) and the rejected request, each with time, address, event, ID, outcome and reason. Expanding d-1 shows the headers with `X-Hub-Signature-256: [redacted]`, the body, and the mapped parameters. No Redeliver button is shown.
`POST …/deliveries/d-1/redeliver` as `reader` → `403`.

### Scenario C: Ownership (US5)

As user `bob` (Configure on `payments-api`, no Build on `svc-ledger`), edit the hook and add `svc-ledger` to the additional jobs.
**Expect**: the save is refused with "`bob` cannot build `svc-ledger`".
Change only the ref pattern. **Expect**: the save succeeds. The hook page shows owner `bob`, and the history shows "ownership changed from alice to bob on edit (refPattern)". The next delivery's build cause says "running as bob".

### Scenario D: Generic hook with URL parameter and callback (US7)

1. Start a receiver: `python3 -m http.server 9999` (it answers 501 to POST, which exercises the error path), or a small echo server that answers 200.
2. Create a **Generic** hook with allowed URL parameter `ENV`, allowed callback prefix `http://localhost:9999/cb/`, and the job parameter `ENV`.
3. Send a signed Generic delivery, following the example in [contracts/webhook-endpoint.md](./contracts/webhook-endpoint.md), with `?ENV=prod-eu&DRY_RUN=false` and `"callback_url":"http://localhost:9999/cb/8812"`.

**Expect**: the build gets `ENV=prod-eu`, and `DRY_RUN` is shown as "not allowed for this hook". After the build finishes, exactly one POST arrives at `/cb/8812` with the body shape of [contracts/result-callback.md](./contracts/result-callback.md). With a 5xx receiver, the delivery shows 4 attempts (initial + 3 retries) and the final status.
Repeat with `"callback_url":"http://169.254.169.254/latest"` → **Expect**: "callback URL not allowed", and no request to that host.

### Scenario E: CLI and configuration as code (US10)

```sh
CLI="java -jar war/target/jenkins/WEB-INF/lib/cli-*.jar -s $J -auth alice:$TOKEN"
$CLI create-webhook payments-api --preset generic --name portal     # prints id/url/secret once
$CLI list-webhooks payments-api                                     # no secrets
$CLI redeliver-webhook payments-api d-1                             # prints d-1-r1
$CLI get-job payments-api > cfg.xml && $CLI update-job payments-api < cfg.xml
$CLI list-webhooks payments-api                                     # IDs unchanged
$CLI delete-webhook payments-api <portal-id>                        # URL now 404
```

### Scenario F: Restart and feature flag

1. Send a delivery whose build takes 60 s (add `sleep 60` to the job), then restart Jenkins (`$J/safeRestart` is too slow; use `$J/restart`) while the build runs.
   **Expect**: the history is intact after the restart. Deliveries that were still `received` show `interrupted`. Builds already running (or resumed, for Pipeline) still produce exactly one callback.
2. Restart with `MAVEN_OPTS=-Djenkins.webhooks.enabled=false mvn -pl war hpi:run`.
   **Expect**: no Webhooks tab, the CLI commands are absent from `help`, and `POST /webhook/<id>/` → `404`. Re-enabling restores the hooks unchanged.

## 3. Performance spot-check (SC-002)

With 4 workers and an idle queue, run 50 req/s for 60 s of signed Generic deliveries with distinct IDs (for example with `hey`/`vegeta` and a pre-computed body and signature per ID).
**Expect**: p99 acknowledgement < 200 ms, as reported by the client and by `GET $J/manage/webhooks/api/json` (`ackLatencyP99Ms`). Backlog depth returns to 0.
