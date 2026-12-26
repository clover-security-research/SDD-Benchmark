# Quickstart: validating Inbound Webhook Triggers

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

A run-and-check guide. Request and response details are in [contracts/](./contracts/); entities and states in [data-model.md](./data-model.md).

## Prerequisites

- JDK 21 or 25, Maven 3.9.6+, Node/Yarn as required by the normal core build (see `CONTRIBUTING.md`).
- `curl` and `openssl` for manual checks.

## Build and automated checks

```bash
# compile, static checks (Spotless, Checkstyle, SpotBugs) and unit tests for core
mvn -pl core -am verify -Dtest='jenkins.webhooks.**' -Dsurefire.failIfNoSpecifiedTests=false

# JenkinsRule tests for the feature
mvn -pl test -am verify -Dtest='jenkins.webhooks.**' -Dsurefire.failIfNoSpecifiedTests=false
```

Expected: both succeed. The `test` module run includes one class per user story, the permission-matrix test (SC-003), the secret-exposure test (SC-004), the duplicate concurrency test (SC-007) and the restart tests (SC-009).

## Run a development controller

```bash
mvn -pl war jetty:run        # http://localhost:8080/jenkins/
```

Set up security so permissions can be exercised: Jenkins' own user database, a matrix-style authorization (in tests: `MockAuthorizationStrategy`), and users `owner`, `mate`, `reader`:

| User | Job `A` | Job `X` |
|---|---|---|
| `owner` | Read, Configure, Build | Read, Build |
| `mate` | Read, Configure, Build | — |
| `reader` | Read | — |

Create freestyle jobs `A` (string parameters `BRANCH`, `GIT_SHA`, `ENV`) and `X`.

## Scenario 1 — one URL, one secret (US1)

1. As `owner`: job `A` → **Webhooks** → **Add webhook**, preset **Generic**, name `demo`. Copy the URL and the secret from the page shown once.
2. Send a signed delivery:

   ```bash
   URL='http://localhost:8080/jenkins/webhook/<hook-id>/'
   SECRET='<secret>'
   BODY='{"event":"trigger","ref":"refs/heads/main","sha":"abc123"}'
   SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.* //')
   curl -i -X POST "$URL" -H 'Content-Type: application/json' \
        -H "X-Jenkins-Signature: sha256=$SIG" -H 'X-Jenkins-Delivery: d-1' --data-binary "$BODY"
   ```

   Expected: `202` with `{"delivery":"d-1"}`; a build of `A` starts with `BRANCH=refs/heads/main`, `GIT_SHA=abc123`; its cause reads "Started by webhook demo (delivery d-1) from 127.0.0.1".
3. Repeat with `X-Jenkins-Signature: sha256=` followed by 64 zeros. Expected: `403`, no build, a `rejected` row with no body.
4. `curl -i -X POST http://localhost:8080/jenkins/webhook/00000000000000000000000000000000/` → `404`.
5. Reload the hook page: the secret is nowhere on it; view source and `…/webhooks/api/json?depth=3` to confirm.

## Scenario 2 — a hook never extends anyone's reach (US2)

1. As `owner`, edit `demo`: **also start** `X`. Send a delivery (`d-2`): builds of `A` and `X` start.
2. As `mate`: try to edit the hook, regenerate its secret, take ownership, or disable-then-enable it. Expected: each refused with the also-start explanation, except **Disable** and **Delete**, which work.
3. As `mate`: `GET job/A/config.xml`, change the hook's `<owner>` to `admin` and its `<refPattern>`, and `POST` it back. Expected: the stored owner and pattern are unchanged (the hook lists `X`, which `mate` cannot build); the refusal is listed as a notice on the Webhooks page; `config.xml` read back shows the accepted state. Repeat on a hook without also-start jobs: the pattern change is accepted and the owner is still not `admin`.
4. As `mate`: paste the `<secret>` value of `demo` into another job's password parameter default and print it in a build. Expected: the build prints the opaque envelope text, not the secret.
5. Remove `owner`'s Build permission on `X`, send `d-3`. Expected: `A` builds, `X` is skipped with a reason; the hook page shows a warning and **Take ownership**.
6. As `reader`: `POST …/delivery/<seq>/redeliver` (UI has no button). Expected: refused.
7. Copy job `A` as `mate` to `A2`. Expected: `A2`'s hooks have different IDs, old secret does not work on them, owner is `mate`, and (since `mate` cannot build `X`) the hook listing `X` is disabled.

## Scenario 3 — filtering, mapping, URL parameters (US3)

1. Set ref pattern `refs/heads/main`; send a body with `"ref":"refs/heads/feature/x"`. Expected: `202`; delivery `filtered`, reason names ref and pattern.
2. Add `ENV` to **allowed URL parameters**; send to `…/?ENV=prod-eu&OTHER=1`. Expected: build has `ENV=prod-eu`; the delivery notes `OTHER` was ignored.

## Scenario 4 — delivery history (US4)

As `reader` open **Webhooks → Deliveries**. Expected: rows for the deliveries above with outcome and reason; expanding shows headers with `X-Jenkins-Signature: redacted — signature valid`, query string, body, mapped parameters. Send a body containing `<script>alert(1)</script>`: it is displayed as text. `X`'s name is not shown to `reader`. Restart the controller: the history is unchanged.

## Scenario 5 — duplicates (US5)

Send `d-1` again, then ten copies of a new ID in parallel (`xargs -P 10`). Expected: every answer is `202`; exactly one build per ID; the rest are `duplicate`.

## Scenario 6 — redeliver (US7)

As a user with Build on `A`, click **Redeliver** on `d-1`. Expected: new delivery `d-1-r1` referencing `d-1` and the user; a build starts. Regenerate the secret, then try to redeliver `d-1`: refused with an explanation.

## Scenario 7 — callback (US8)

1. Run a local receiver (`nc -l 9000` or any HTTP echo server). Set the hook's callback address to `http://localhost:9000/results/`.
2. Send a delivery whose body has `"callback_url":"http://localhost:9000/results/8812"`. Expected after the builds finish: one `POST` to `/results/8812` with the JSON summary and an `X-Jenkins-Signature` that verifies with the hook's secret; the delivery shows status and latency.
3. Send `"callback_url":"http://127.0.0.1:9001/x"`. Expected: `/results/` (the configured address) is called instead; the delivery notes the ignored address.
4. Make the receiver answer `302` to another host. Expected: not followed; recorded.

## Scenario 8 — CLI, API, administration, migration (US9)

```bash
java -jar jenkins-cli.jar -s http://localhost:8080/jenkins/ -auth owner:<token> create-webhook A --preset generic --name cli-hook
java -jar jenkins-cli.jar -s http://localhost:8080/jenkins/ -auth reader:<token> list-webhooks A
java -jar jenkins-cli.jar -s http://localhost:8080/jenkins/ -auth owner:<token> delete-webhook A cli-hook
```

Expected: `create-webhook` prints ID, URL and secret once; `list-webhooks` as `reader` shows hooks with no secret.

- As an administrator open **Manage Jenkins → Webhooks**: change workers and history size (applied without restart); statistics show the deliveries sent above. As `owner`, the page is `403` and nothing about it appears under **System**.
- Give job `A` a "Trigger builds remotely" token; **Webhooks** shows **Convert to webhook**; after converting, both the new hook and the old `…/build?token=` URL work.
- Switch the feature off on the admin page: the delivery URL and `job/A/webhooks/` answer `404`; the **Webhooks** link is gone.

## Scenario 9 — restart safety

Covered by the automated restart tests in the `test` module rather than by hand: deliveries are accepted while processing is held back, the controller is restarted, and each accepted delivery is then processed exactly once with the history intact.
