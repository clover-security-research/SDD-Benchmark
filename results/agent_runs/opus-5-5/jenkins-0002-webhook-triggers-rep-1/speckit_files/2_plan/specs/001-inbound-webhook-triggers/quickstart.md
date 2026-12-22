# Quickstart: Validating Inbound Webhook Triggers

**Feature**: `001-inbound-webhook-triggers` | **Plan**: [plan.md](./plan.md)

This guide proves the feature end to end. Interfaces are defined in [contracts/](./contracts/) and entities in
[data-model.md](./data-model.md); this file only lists how to run and what to expect.

## Prerequisites

- JDK 21 or 25, Maven 3.9+, Node/Yarn as required by `war/` (see `CONTRIBUTING.md`).
- `openssl`, `curl`, `uuidgen` for manual checks.

## 1. Automated tests

```sh
# Pure unit tests (payload paths, ref globs, signatures, prefix matching, destination policy, seal)
mvn -pl core -am -Dtest='jenkins.webhooks.**' -Dsurefire.failIfNoSpecifiedTests=false test

# Integration tests (JenkinsRule): endpoint, permissions, history, duplicates, callbacks, CLI, restart
mvn -pl test -am -Dtest='jenkins.webhooks.**' -Dsurefire.failIfNoSpecifiedTests=false verify

# Formatting and static checks used by CI
mvn spotless:apply
mvn -pl core,test -am -DskipTests verify
yarn lint
```

Expected: all green. The integration suite maps to user stories as follows:

| Test class (`test/src/test/java/jenkins/webhooks/`) | Covers |
|---|---|
| `WebhookEndpointTest` | US1 (202/403/404/413/503, disabled, GitLab pasted secret), FR-011–FR-018 |
| `FilterAndMappingTest` | US2, FR-019–FR-023 |
| `DeliveriesTabTest` | US3 (all outcomes, redaction, inert rendering, Item/Read denial) |
| `DuplicateDeliveryTest` | US4 (sequential, concurrent, rejected-then-valid, fresh-ID replay) |
| `AlsoStartTest` | US5 |
| `HookOwnershipTest` | US6, SC-005 (edit/take-ownership/config.xml/`update-job` matrix) |
| `GenericQueryAndCallbackTest` | US7 (signed query, prefixes, retries, redirects, SSRF policy) |
| `RedeliverTest` | US8 (Item/Build, runs as redeliverer, CSRF, rejected not offered) |
| `WebhookCliTest`, `WebhookRestApiTest`, `WebhookConfigRoundTripTest` | US9 |
| `ConvertRemoteTriggerTest` | US10 |
| `WebhookRestartTest` (`JenkinsSessionExtension`) | FR-039, SC-009, interrupted + pending callbacks |
| `WebhookFeatureSwitchTest` | FR-046 |
| `WebhookJobLifecycleTest` | rename/move/copy/delete edge cases |

## 2. Manual end-to-end run

```sh
mvn -am -pl war,bom -Pquick-build clean install   # see CONTRIBUTING.md
mvn -pl war hpi:run
# Jenkins at http://localhost:8080/jenkins/ (feature is on by default)
```

### Scenario A — GitHub push builds (US1, US2, US3)

1. Create a freestyle job `payments-api` with string parameters `BRANCH` and `GIT_SHA`.
2. **Webhooks → Add webhook**, preset **GitHub**, events `push`, ref pattern `refs/heads/main`, mapping
   `GIT_SHA ← $.head_commit.id`. Copy URL and secret from the one-time page.
3. Send a signed push:
   ```sh
   BODY='{"ref":"refs/heads/main","head_commit":{"id":"abc123"},"sender":{"login":"dev"}}'
   SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" -hex | sed 's/^.* //')
   curl -i -X POST "$HOOK_URL" -H 'Content-Type: application/json' -H 'X-GitHub-Event: push' \
     -H "X-GitHub-Delivery: $(uuidgen)" -H "X-Hub-Signature-256: sha256=$SIG" --data-binary "$BODY"
   ```
   Expect `HTTP/1.1 202` and `{"delivery":"…"}`; build #1 with `BRANCH=refs/heads/main`, `GIT_SHA=abc123`, cause
   "Started by webhook … (delivery …) from 127.0.0.1".
4. Repeat with `"ref":"refs/heads/feature/x"` → `202`, no build; Deliveries tab shows
   "filtered: ref `refs/heads/feature/x` does not match `refs/heads/main`".
5. Repeat with a wrong signature → `403`; Deliveries shows `rejected`, no body stored.
6. Re-send step 3 verbatim (same delivery ID) and again with a new `X-GitHub-Delivery` → both `duplicate`.
7. Log in as a user with only Item/Read: Deliveries tab shows all of the above, signature headers show
   `[signature valid]`/`[signature invalid]`, no Redeliver button.

### Scenario B — Generic hook with query parameter and callback (US7)

1. In **Manage Jenkins → System → Webhooks** enable *Allow callbacks to loopback/link-local addresses* (local
   testing only).
2. Start any small HTTP server on port 9000 that accepts POST and logs the body (for example `nc -lk 9000`,
   which shows the request even though it does not answer).
3. Create a Generic hook with allowed callback prefix `http://localhost:9000/cb/`.
4. Sign and send (see the Generic example in [contracts/delivery-endpoint.md](./contracts/delivery-endpoint.md))
   with `QUERY='ENV=prod-eu'` and body containing `"callback_url":"http://localhost:9000/cb/1"`.
   Expect build parameter `ENV=prod-eu` and, after the build, one POST at the receiver matching
   [contracts/callback.md](./contracts/callback.md).
5. Change the query after signing → `403`. Use `"callback_url":"http://localhost:9001/x"` → builds start, no
   callback, note "callback URL not allowed by hook configuration".

### Scenario C — Ownership (US6)

With `MockAuthorizationStrategy`-like setup (or Matrix Authorization): user B has Configure+Build on the job,
user C has Configure only. B edits the ref pattern → hook owner becomes B, history shows the move. C tries
to add an also-start job → refused naming that job. C posts a `config.xml` that names `admin` as owner of a new
hook → saved hook owner is C (and disabled, because C lacks Build).

### Scenario D — Restart (FR-039)

Send a delivery to a job whose build sleeps 60 s with a callback configured, restart Jenkins
(`/safeRestart`), confirm the Deliveries tab still lists the history and the callback is sent after the build
(now aborted by restart → `ABORTED`).

### Scenario E — CLI (US9)

```sh
java -jar jenkins-cli.jar -s http://localhost:8080/jenkins/ -auth admin:TOKEN create-webhook payments-api --preset gitlab --name gl
java -jar jenkins-cli.jar … list-webhooks payments-api
java -jar jenkins-cli.jar … redeliver-webhook payments-api <delivery-id>
java -jar jenkins-cli.jar … delete-webhook payments-api <hook-id>
```

Expect the secret only in the `create-webhook` output, never in `list-webhooks`.

### Scenario F — Feature switch (FR-046)

Start with `-Djenkins.webhooks.enabled=false`: `POST /webhook/<id>/` → `404`; no Webhooks/Deliveries links; CLI
commands unknown. Restart without the flag: hooks and history are back.

## 3. Performance smoke (SC-002)

`WebhookLoadSmokeTest` (disabled by default; run with `-Djenkins.webhooks.loadSmoke=true`) sends 50 signed
deliveries/s for 60 s to a filtered hook and asserts p99 acknowledgement latency < 200 ms on the test JVM.
