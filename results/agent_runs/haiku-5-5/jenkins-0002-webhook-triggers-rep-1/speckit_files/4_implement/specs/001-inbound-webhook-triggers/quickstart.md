# Quickstart: Validating Inbound Webhook Triggers

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/)

This guide runs the feature end to end on a local controller and checks each main outcome. It does not repeat the contracts; see [receiver.md](contracts/receiver.md), [callback.md](contracts/callback.md) and [job-api.md](contracts/job-api.md).

## Prerequisites

- JDK 21 (or 25), Maven, and a checkout of this repository (`main` plus the feature branch).
- `curl`, `openssl`, and a local HTTP listener for callbacks (for example `nc -l 8099` in one terminal, or any small web server).
- A Pipeline job `demo/hello` with a parameter `BRANCH` (string, default `main`) and `GIT_SHA` (string, default empty), and a Pipeline job `demo/svc-billing` with the same parameters.
- An administrator account and a second user `bob` who has Read and Configure on `demo/hello` but not Build (for the ownership scenario).

## Setup

Build and start a development controller (from the repository root; this is the documented flow in CONTRIBUTING.md):

```bash
mvn -pl war hpi:run
```

Open `http://localhost:8080/`. Set the root URL under **Manage Jenkins > System** so that absolute links in callbacks are correct.

Confirm the feature switch is on (default): `jenkins.webhook.enabled` is not set to `false` (for example with `-Djenkins.webhook.enabled=false` the scenarios below must report `404` on `/webhook/`).

## Scenario 1: Create a GitHub webhook and start a build (US1, FR-003/004/005)

1. Open `demo/hello` → **Webhooks** → **Add webhook**. Name `ci`, preset **GitHub**, events `push`, mappings default (`BRANCH ← $.ref`, `GIT_SHA ← $.head_commit.id`).
2. Save. The page shows the URL `/webhook/<id>/` and the secret **once**, with a copy action.
3. Reload the page. The secret is no longer shown; only **Regenerate secret** is offered.
4. Send a signed push (replace `<ID>`, `<SECRET>`):

```bash
BODY='{"ref":"refs/heads/main","head_commit":{"id":"0123456789abcdef0123456789abcdef01234567"}}'
SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac '<SECRET>' | sed 's/^.* //')
curl -sS -i -X POST "http://localhost:8080/webhook/<ID>/" \
  -H 'Content-Type: application/json' \
  -H 'X-GitHub-Event: push' \
  -H 'X-GitHub-Delivery: qs-001' \
  -H "X-Hub-Signature-256: sha256=$SIG" \
  --data-binary "$BODY"
```

**Expected**: `HTTP/1.1 202`, body `{"deliveryId":"qs-001","outcome":"accepted"}`. Within a few seconds the **Deliveries** tab shows `qs-001` as `triggered` with a link to one new `demo/hello` build. The build's `BRANCH` is `refs/heads/main` and `GIT_SHA` is the commit id. (Note: `BRANCH` holds the full ref, as the mapping says.)

## Scenario 2: Refuse unauthenticated senders (US2, FR-020/021, SC-002)

```bash
# no signature
curl -sS -i -X POST "http://localhost:8080/webhook/<ID>/" -H 'X-GitHub-Event: push' -H 'X-GitHub-Delivery: qs-002' --data-binary "$BODY"
# wrong secret
SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac 'wrong' | sed 's/^.* //')
curl -sS -i -X POST "http://localhost:8080/webhook/<ID>/" -H 'X-GitHub-Event: push' -H 'X-GitHub-Delivery: qs-003' -H "X-Hub-Signature-256: sha256=$SIG" --data-binary "$BODY"
# unknown webhook id
curl -sS -i -X POST "http://localhost:8080/webhook/00000000000000000000000000000000/" --data-binary "$BODY"
```

**Expected**: the first two return `403`, record `rejected` on `demo/hello` (visible on the Deliveries tab with source address and headers), and start no build. The third returns `404` and records nothing anywhere.

## Scenario 3: Filter and map (US3, FR-023/024/025)

1. Edit `ci`: ref pattern `refs/heads/main`. Save. The ownership history on the page now shows an `EDITED` entry naming `refPattern`.
2. Send a valid push for `refs/heads/feature/x` (same as Scenario 1 with the body's `ref` changed, and a new `X-GitHub-Delivery`).

**Expected**: `202`; the delivery is `filtered` with a reason naming `refs/heads/feature/x` and `refs/heads/main`; no build starts.

3. Add a mapping row `NOTE ← $.head_commit.message` for a parameter the job does not define. Send a valid push with a 5 KB commit message. **Expected**: the build starts; the undefined `NOTE` is silently dropped; a 5 KB value mapped to a defined parameter is truncated to 4 KB and the delivery records `truncated`.

## Scenario 4: Several jobs from one delivery (US4, FR-027/028)

1. Edit `ci`: add **also start** `demo/svc-billing` and a missing entry `demo/does-not-exist`. Save.
2. Send a valid matching push.

**Expected**: `demo/hello` and `demo/svc-billing` each start one build with the same `BRANCH` and `GIT_SHA`. The delivery is `triggered` and lists `demo/does-not-exist` as a failure with a reason.

## Scenario 5: Ownership and owner permission (US5, FR-008..011, FR-029)

1. As `bob` (Configure, no Build): edit `ci` (change events). **Expected**: saved; the owner is still the administrator (shown at the top of the page); history shows `bob` as the editor.
2. As the administrator, remove Build from the owner's role (or run the scenario with an owner lacking Build), send a valid push. **Expected**: no build starts; the delivery is `failed` with "owner cannot build this job"; the page says **Take ownership** resolves it.
3. As `bob`, **Take ownership**. Send a valid push. **Expected**: the build starts; the owner is now `bob`; history records `OWNER_CHANGED`.

## Scenario 6: Duplicate delivery (US8, FR-030, SC-005)

Send the signed push from Scenario 1 again with the same `X-GitHub-Delivery: qs-001`.

**Expected**: `202`, body `outcome: "duplicate"`; the new delivery is `duplicate` and links to `qs-001`; no build starts.

Then send a correctly signed push with `X-GitHub-Delivery: qs-002`. Delivery `qs-002` was `rejected` in Scenario 2 (no signature), and a rejected delivery does not block a corrected retry. **Expected**: `202`, and the delivery is processed normally (`triggered` or `filtered`, depending on the body).

## Scenario 7: Redeliver (US7, FR-039/040, SC-004)

1. Make `demo/hello`'s Jenkinsfile fail (for example `error 'boom'`) and run Scenario 1 with a new delivery id `qs-010`. The build fails.
2. Fix the Jenkinsfile. On delivery `qs-010`, click **Redeliver**.

**Expected**: a new delivery `qs-010-r1` referencing `qs-010`; a new build starts within 10 seconds with the same `BRANCH` and `GIT_SHA`; no secret check is repeated.

3. Log in as a user with read-only access to `demo/hello`: the **Redeliver** action is not shown; a direct `POST` to the redeliver URL with a valid crumb returns `403`.
4. On a `rejected` delivery, **Redeliver** is not offered (US7-2).

## Scenario 8: Callback (US9, FR-031..034, SC-009)

1. Send a valid push whose body includes `"callback_url": "http://localhost:8099/result"`, with mapping `callback_url ← $.callback_url` (or a `callback_url` query parameter).
2. Let both builds finish. **Expected**: the listener receives exactly one `POST` with `webhook`, `deliveryId`, each build's job, number, result and URL, and the overall result.
3. Stop the listener and send another valid push. **Expected**: retries at about 5 s, 20 s and 60 s; the delivery's callback is `FAILED` with `attempts: 4`; the builds keep their results.

## Scenario 9: Restart durability (FR-038, SC-008, edge case)

1. Note the number of deliveries on `demo/hello`'s Deliveries tab.
2. Stop the controller and restart it with `mvn -pl war hpi:run`.

**Expected**: all deliveries are still listed with outcomes and reasons. An `accepted` delivery that was not yet processed before the stop is processed after restart.

## Scenario 10: Remote-trigger migration (US10, FR-045/046)

1. On a job that uses the deprecated **Trigger builds remotely** token, open the job. **Expected**: a banner offers **Convert to webhook**.
2. Convert. **Expected**: a Generic webhook exists with the old token as its secret and the converting user as owner. A request to `/webhook/<ID>/` with `X-Jenkins-Signature` computed from the old token starts the build. The old `buildWithParameters?token=…` URL still works.

## Automated checks

Unit tests (to run in `core/`) and behaviour tests (in `test/`), once implemented:

Verified commands (run from the repository root; JDK 21 and Maven 3.9 required):

```bash
# Unit tests in core/ (-am builds the reactor dependencies cli and websocket-spi)
mvn -B -pl core -am -Dyarn.lint.skip=true -Dskip.frontend=true -Dspotless.check.skip=true -Dspotbugs.skip \
  -Denforcer.skip -Dmaven.javadoc.skip=true -Dtest='jenkins.webhook.*Test' \
  -Dsurefire.failIfNoSpecifiedTests=false -DfailIfNoTests=false test

# Behaviour tests in test/ (needs the war artifact; takes about 10 minutes)
mvn -B -pl test -am -Dyarn.lint.skip=true -Dskip.frontend=true -Dspotless.check.skip=true -Dspotbugs.skip \
  -Denforcer.skip -Dmaven.javadoc.skip=true -Dtest='jenkins.webhook.*Test' \
  -Dsurefire.failIfNoSpecifiedTests=false -DfailIfNoTests=false package

# Formatting (do not add -am: it reformats unrelated tracked files)
mvn -B -q -pl core,test spotless:apply
```

The `-Dyarn.lint.skip` and `-Dskip.frontend` flags skip the frontend lint step, which this change does not need beyond the Prettier and ESLint checks already run on the new JavaScript and HTML files. `RestartableJenkinsRule` from jenkins-test-harness is on the `test` module classpath, and `WebhookRestartTest` uses it.

## Done when

- Scenarios 1–10 match their expected outcomes.
- The automated test classes listed in plan.md (Source Code) pass.
- Spotless is clean and new public API carries `@since TODO`.
- The changelog label required by `.github/workflows/require-changelog-label.yml` is set on the pull request.
