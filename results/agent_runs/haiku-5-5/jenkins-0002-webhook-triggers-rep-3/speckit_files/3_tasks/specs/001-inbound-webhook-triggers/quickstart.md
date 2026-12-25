# Quickstart: Validate Inbound Webhook Triggers

**Feature**: `001-inbound-webhook-triggers` | **Date**: 2026-12-24
**Refers to**: [spec.md](spec.md), [contracts/](contracts/), [data-model.md](data-model.md)

This guide shows how to run the feature end to end on a local controller and check the outcomes that
the spec requires. It is a validation guide, not an implementation guide; implementation work is in
`tasks.md`.

## Prerequisites

- JDK 21 or 25, Apache Maven 3.9.6 or later (CONTRIBUTING.md).
- A checkout of this branch (`001-inbound-webhook-triggers`).
- `curl` and `openssl` on the test machine.

## 1. Build the controller

```sh
mvn -am -pl war,bom -Pquick-build clean install -Dskip.frontend=true
java -jar war/target/jenkins.war --httpPort=8080
```

The first run asks for the admin password printed to the log. Sign in as the administrator.

## 2. Run the automated tests

```sh
mvn -pl core test -Dtest='jenkins.webhook.*Test' -Dmaven.test.skip=false
```

Expected: all unit tests pass. They cover the glob matcher, the path parser, the four preset
signature checks, masking, duplicate rules and filter outcomes.

Integration tests (Jenkins test harness) cover the scenarios of US1 to US12. Run them with:

```sh
mvn -pl core test -Dtest='jenkins.webhook.*IT' -Dmaven.test.skip=false
```

Expected: all pass. SC-002 and SC-004 are covered directly by the secret-refusal and retry tests.

## 3. Create a hook (US1)

1. Create a freestyle job `webhook-demo` with a string parameter `BRANCH` and `GIT_SHA`.
2. Open `webhook-demo` > Webhooks > Add. Name it `demo`, preset GitHub, event `push`.
3. Copy the URL and the secret shown once. Leave the page and return: the secret must no longer show
   in full (FR-004).

Expected: the hook page shows its owner at the top and the URL. The secret does not appear.

## 4. Check authentication (US2, contract `delivery-endpoint.md`)

Let `URL` be the hook URL and `SECRET` the secret. Send three requests:

```sh
BODY='{"ref":"refs/heads/main","after":"0123abcd","sender":{"login":"alice"}}'

# a) correctly signed push -> 202, one build starts
SIG=sha256=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.* //')
curl -s -w '\n%{http_code}\n' -X POST "$URL" \
  -H 'Content-Type: application/json' -H "X-GitHub-Event: push" \
  -H "X-GitHub-Delivery: d-001" -H "X-Hub-Signature-256: $SIG" --data "$BODY"

# b) no signature -> 403, recorded as REJECTED, no build
curl -s -w '\n%{http_code}\n' -X POST "$URL" -H 'Content-Type: application/json' \
  -H "X-GitHub-Event: push" -H "X-GitHub-Delivery: d-002" --data "$BODY"

# c) unknown hook identifier -> 404, nothing recorded
curl -s -w '\n%{http_code}\n' -X POST "$(dirname "$URL")/00000000000000000000000000000000" \
  -H 'Content-Type: application/json' --data "$BODY"
```

Expected:
- (a) answers `202` with `"deliveryId": "d-001"`; exactly one `webhook-demo` build starts.
- (b) answers `403`; the Deliveries tab shows `rejected` with a reason, and the expected secret is not shown.
- (c) answers `404`; no record appears.

Also send a 6 MB body: expected `413`, nothing stored (FR-021).

## 5. Check filtering and parameters (US4, US5)

1. Edit the hook: branch pattern `refs/heads/main`.
2. Send a signed push for `refs/heads/feature/x`: expected outcome `filtered`, reason names the branch
   and the pattern (US4 AS-2). No build.
3. Send a signed push for `refs/heads/main` with `?ENV=prod-eu` added to the URL:
   expected build parameters `BRANCH=refs/heads/main` and `GIT_SHA=0123abcd`. `ENV` is dropped because
   `webhook-demo` does not define it (FR-030).
4. Add a string parameter `ENV` to `webhook-demo`, and set the `BRANCH` mapping to a value that differs
   from the query (for example, a fixed `BRANCH` query parameter `?BRANCH=override`). Expected: `ENV=prod-eu`
   is passed, and the query value `override` wins over the mapped `BRANCH` (FR-029).

## 6. Check duplicates (US7)

Send the same signed delivery with the same `X-GitHub-Delivery` twice.

Expected: one build; the second record shows `duplicate` (FR-031).

## 7. Check owner permissions (US3)

1. Remove the owner's build permission on `webhook-demo`.
2. Send a valid delivery. Expected: `not started` with reason "owner lacks permission" and the job name.
3. Restore the permission; the next valid delivery starts a build.

## 8. Check the callback (US10, contract `callback-message.md`)

1. Start a receiver on a test machine: a small HTTP server that logs each request's method, headers and
   body. Use a URL the controller can reach.
2. Send a delivery whose body contains `"callback_url": "http://<receiver>/cb"` mapped to the
   `callback_url` mapping, or pass it as a query parameter.
3. After the build finishes, the receiver gets one JSON message with `hook`, `deliveryId`,
   `overallResult` and `builds`.

Expected: the Deliveries tab shows the callback status and latency (FR-049). Point the callback at a URL
that returns 500 to see the three retries recorded.

## 9. Check restart survival (FR-048)

Stop the controller after step 4, start it again, and open the Deliveries tab.

Expected: the records from before the restart are still listed.

## 10. Check the administrator switch (US12)

1. Open Manage Jenkins > Webhooks (instance settings). Set the dispatch workers to 8 and save.
   Expected: applied without restart.
2. Turn the feature off. Expected: the Webhooks link disappears from jobs, and a delivery to any hook
   answers `404`.
3. Turn it back on. The earlier hook still works.

## 11. Check the REST and CLI interfaces (contract `management-interfaces.md`)

```sh
curl -s -u admin:<token> "$JENKINS/job/webhook-demo/webhooks/api/json"
java -jar cli.jar -s "$JENKINS" -auth admin:<token> list-webhooks webhook-demo
```

Expected: both list the hook, with no `secret` field.

## Known limitations to check during security review

- A captured signed delivery can be replayed with a new delivery identifier (spec Assumptions).
- Query parameters are not covered by the signature.

These are recorded in the spec for security review before release, so there is nothing to fix in this step.
