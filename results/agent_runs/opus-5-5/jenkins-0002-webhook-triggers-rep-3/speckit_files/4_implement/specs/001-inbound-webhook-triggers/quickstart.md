# Quickstart & Validation Guide: Inbound Webhook Triggers

**Feature**: `001-inbound-webhook-triggers` | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide proves the feature end to end. It references the contracts rather than repeating them and contains no
implementation code.

## Prerequisites

- JDK 21, Maven 3.9+, a POSIX shell with `curl`, `openssl`, `jq`.
- Repository built per `CONTRIBUTING.md`.

## 1. Automated validation

```sh
# Unit tests (signature, JSON path, glob, masking, URL policy, duplicate register, payload parsing)
mvn -pl core test -Dtest='jenkins.webhooks.**.*Test'

# Integration tests (JenkinsRule), one class per user story + security matrix + restart
mvn -pl test -am -Dtest='jenkins.webhooks.**.*Test' -Dsurefire.failIfNoSpecifiedTests=false verify

# Static checks used by CI
mvn -pl core -am spotless:check spotbugs:check -DskipTests
```

Expected: all green. Test classes ↔ stories:

| Test class (`test/src/test/java/jenkins/webhooks/`) | Validates |
|---|---|
| `WebhookReceiveTest` | US1 (each preset, wrong/missing secret → 403 + rejected, unknown ID → 404, disabled → 202 `disabled`, GitLab own token, secret shown once / regenerate) |
| `WebhookSecurityTest` | US2 matrix → SC-005 (also-start without Build refused, ownership transfer on edit, forged owner via `config.xml`/`update-job`/create-from-XML, copy → new ID/secret/disabled, owner deleted/lacks Build → skipped with reason, Read-only cannot redeliver, masking) |
| `WebhookParameterMappingTest` | US3, US10 (body mappings, missing path → default + note, 4 KB truncation, undefined params dropped, Generic query override, tampered query → rejected, non-Generic query ignored) |
| `WebhookFilterTest` | US4 |
| `WebhookDeliveryHistoryTest` | US5 (UI + REST parity, rejected summaries without body, history size trimming) |
| `WebhookRedeliverTest` | US6 (UI/REST/CLI permission, `-r<n>` IDs, acting user) |
| `WebhookDuplicateTest` | US7 / SC-004 (sequential, 10 concurrent copies, > 500 later deliveries) |
| `WebhookAlsoStartTest` | US8 |
| `WebhookCallbackTest` | US9 (single POST with worst result, disallowed host refused, retries on 5xx, cross-host redirect not followed, no callback when nothing started, aborted/cancelled builds) |
| `WebhookConvertTokenTest` | US11 |
| `WebhookCliTest`, `WebhookConfigRoundTripTest` | US12 (commands, secret printed once, list without secret, export/import identical subject to owner rules) |
| `WebhookRestartTest` | FR-024, FR-039, FR-042 (inbox processed once after restart, pending callback sent after restart, history unchanged) |
| `WebhookFeatureFlagTest` | FR-051 (404, hidden UI, preserved hooks) |
| `WebhookLifecycleTest` | rename/move keeps URL + history, hook/job delete → 404 + history removed, 21st hook refused |

## 2. Manual end-to-end run

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run            # Jenkins on http://localhost:8080/jenkins/
```

1. Create a Freestyle job `payments-api` with string parameters `BRANCH`, `GIT_SHA`, `ENV`, and a shell step `echo $BRANCH $GIT_SHA $ENV`.
2. Open **payments-api → Webhooks → Add webhook**, preset **Generic**, event `trigger`, save. Copy the URL and secret from the one-time page (see [web-ui-actions.md](./contracts/web-ui-actions.md)). Reload the hook page: the secret must not appear anywhere.
3. Send a signed delivery (canonical string per [receive-endpoint.md](./contracts/receive-endpoint.md)):

   ```sh
   export URL='http://localhost:8080/jenkins/webhook/<hook-id>/' SECRET='<secret>'
   Q='ENV=staging'; B='{"ref":"refs/heads/main","sha":"abc123"}'; T=$(date +%s)
   SIG=$(printf '%s\n%s\n%s' "$T" "$Q" "$B" | openssl dgst -sha256 -hmac "$SECRET" | awk '{print $2}')
   curl -si -X POST "$URL?$Q" -H 'Content-Type: application/json' \
        -H "X-Jenkins-Timestamp: $T" -H "X-Jenkins-Signature: sha256=$SIG" \
        -H 'X-Jenkins-Delivery: demo-1' --data-binary "$B"
   ```

   **Expect**: `HTTP/1.1 202` with `{"delivery":"demo-1"}`; within seconds build #1 runs with `BRANCH=refs/heads/main GIT_SHA=abc123 ENV=staging`; its cause reads "Started by webhook … (delivery demo-1) on behalf of admin from 127.0.0.1".
4. Repeat the same `curl` → `202`, **no** new build; Deliveries tab shows `duplicate`.
5. Change `Q` to `ENV=prod-eu` but keep the old `SIG` → `403`; Deliveries tab lists a rejected attempt (no body shown).
6. `curl -si -X POST http://localhost:8080/jenkins/webhook/0000000000000000000000000000000000000000/` → `404`.
7. As a user with only Read on the job: open **Deliveries**, expand `demo-1` → headers shown, `X-Jenkins-Signature` displayed as masked/verified, no **Redeliver** button. As a user with Build: **Redeliver** → `demo-1-r1` attributed to that user.
8. REST parity: `curl -s -u user:token "http://localhost:8080/jenkins/job/payments-api/webhooks/<hook-id>/deliveries/api/json?depth=1" | jq` matches the UI (see [rest-api.md](./contracts/rest-api.md)); `…/webhooks/api/json` contains no secret.
9. Callback: run a local receiver (`python3 -m http.server` will not accept POST; use any small echo server on `127.0.0.1:9000`), set the hook's callback URL `http://127.0.0.1:9000/result`, send a new delivery → exactly one POST with the payload in [callback.md](./contracts/callback.md); then send `{"callback_url":"http://evil.example/"}` in the body → delivery shows "callback destination not allowed" and no request is made.
10. CLI ([cli.md](./contracts/cli.md)):

    ```sh
    java -jar jenkins-cli.jar -s http://localhost:8080/jenkins/ -auth user:token list-webhooks payments-api
    java -jar jenkins-cli.jar … create-webhook payments-api --preset github --name gh --event push
    java -jar jenkins-cli.jar … redeliver-webhook payments-api demo-1
    ```

11. Restart (`Ctrl+C`, `mvn -pl war hpi:run`): Deliveries tab unchanged; hooks unchanged.
12. Stop Jenkins and start the built WAR with the flag off: `java -Djenkins.webhooks.enabled=false -jar war/target/jenkins.war` (point `JENKINS_HOME` at `war/work` to keep the same data): hook URL → `404`, no Webhooks link; restart without the flag → hooks and histories back.

## 3. Performance spot check (SC-002, non-CI)

Send 50 signed deliveries/s for 5 minutes to one Generic hook whose event filter excludes the sent event, so no builds are queued (e.g. with `hey`/`vegeta`, distinct `X-Jenkins-Delivery` values). **Expect**: p99 of `202` latency ≤ 200 ms (client side), `manage/webhooks/api/json` `acceptLatencyMillis.p99` consistent, `waitingDeliveries` stays bounded and returns to 0.
