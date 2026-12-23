# Quickstart: Validate Inbound Webhook Triggers

This guide describes end-to-end validation after implementation. It uses the public Generic preset so no external Git provider account is required. See [the data model](data-model.md) and [HTTP contract](contracts/webhook-http.md) for record fields, provider headers, permission rules, and API shapes.

## Prerequisites

- A Jenkins development instance built from this checkout and reachable at an HTTPS root URL.
- A buildable test job configured with one string parameter named `BRANCH`.
- A user with `Job/Configure` and `Job/Build` for hook creation and build observation.
- OpenSSL 1.1+ and `curl` for the signed request example.
- For redelivery and visibility checks, a second user with `Job/Read` and without `Job/Configure`.

## Run the focused core validation

From the repository root, run the planned feature tests after they are added by the implementation step:

```sh
mvn -pl core -am \
  -Dtest=WebhookProviderTest,WebhookReceiverTest,WebhookPersistenceTest,WebhookIntegrationTest \
  -Dsurefire.failIfNoSpecifiedTests=false test
```

Expected result: provider proof, event/reference filtering, mapped and overridden parameters, target permission checks, bounded persistence/retention, duplicate handling, restart recovery, redelivery, callback results, and API redaction pass in the focused unit and JenkinsRule tests.

## Send an authenticated Generic delivery

1. In the job's **Webhooks** configuration, create an enabled Generic hook selecting event `push`, with a branch mapping from `$.ref` to `BRANCH`. Copy the returned hook ID and secret from the one-time creation response.
2. Set `JENKINS_URL`, `HOOK_ID`, and `HOOK_SECRET` in the shell. Use the configured HTTPS root URL, with no trailing slash.
3. Sign the exact request bytes and send them:

```sh
BODY='{"event":"push","ref":"refs/heads/main","revision":"abc123","sender":"quickstart"}'
SIGNATURE=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$HOOK_SECRET" -hex | sed 's/^.*= //')
curl --include --request POST "$JENKINS_URL/webhook/$HOOK_ID/" \
  --header 'Content-Type: application/json' \
  --header "X-Jenkins-Webhook-Signature: sha256=$SIGNATURE" \
  --header 'Idempotency-Key: quickstart-001' \
  --data-binary "$BODY"
```

Expected result: Jenkins returns `202 Accepted` with `deliveryId` and `recordId`; a build starts as the hook owner and receives `BRANCH=refs/heads/main`. The corresponding delivery history entry reaches `triggered` and includes the build link.

## Verify rejection, filtering, and idempotency

1. Repeat the request with `X-Jenkins-Webhook-Signature: sha256=invalid`. Expect `403`, a `rejected` history entry, and no build.
2. Send a correctly signed request with `Idempotency-Key: quickstart-filtered` and an event not selected by the hook. Expect `202`, a `filtered` entry with its reason, and no build.
3. Send the original correctly signed request again using `Idempotency-Key: quickstart-001`. Expect a separate receipt with the same provider `deliveryId`, outcome `duplicate`, and no additional build.
4. Disable the hook and send a newly signed request with a new idempotency key. Expect `202`, outcome `disabled`, and no build. Re-enable it before continuing.

## Verify query override, redelivery, and redaction

1. Send an eligible delivery with `?BRANCH=release%2F2026` on the webhook URL. Expect the query value to override the body mapping.
2. Sign in as the read-only user and load `JOB_URL/webhooks/`. Verify hook and delivery details are visible but no secret, signature value, or GitLab token appears.
3. Redeliver a retained authenticated history row. Expect a new delivery ID and record ID, a `redeliveryOf` link, re-evaluated filters, and a new build if the owner remains authorized. Verify the initiating user is recorded.
4. Query `JOB_URL/webhooks/api/json` and `JOB_URL/webhooks/delivery/{recordId}/api/json`. Confirm the JSON exposes the same safe fields as the UI and omits secrets and credential values.

## Verify callback and administration

1. Configure a callback endpoint that records JSON requests, then send an eligible delivery. Confirm no callback arrives until every started build completes.
2. Confirm the callback payload includes hook ID, delivery ID, overall outcome, job name, build number, result, and URL. Confirm callback status, latency, attempt count, and bounded response text appear in history.
3. Configure an unreachable test destination and verify the initial attempt plus at most three retries, followed by a terminal callback failure that does not replace the build result.
4. As an administrator, change worker count, history limit, and callback timeout. Confirm the diagnostics surface reports delivery outcomes, acknowledgement latency, worker queue depth, time-to-build-start, and callback success/failure measures. Disable the feature and confirm management affordances disappear while authenticated webhook deliveries are recorded as `disabled`, return `202`, and start no builds.

## Verify provider compatibility

Use the provider adapter contract tests with official representative payloads/signatures. Validate GitHub's `X-Hub-Signature-256` and `X-GitHub-Delivery`, GitLab's `X-Gitlab-Token` and event headers, and Bitbucket Cloud's `X-Hub-Signature` and `X-Event-Key`. For GitHub, also send a correctly signed `application/x-www-form-urlencoded` body containing the JSON `payload` field. Signatures must be checked against the raw request body before decoding or parsing.

## Verify legacy remote-build conversion

On an `AbstractProject` with remote-build triggering enabled, use the conversion action as a user with `Job/Configure`. Confirm it creates a Generic hook from the existing token and reveals the new hook secret once. Send one signed delivery to the new `/webhook/{hookId}/` URL, then invoke the existing remote-build URL with its existing token. Both paths must continue to work and create their expected builds; conversion must not change the legacy token or disable its trigger.
