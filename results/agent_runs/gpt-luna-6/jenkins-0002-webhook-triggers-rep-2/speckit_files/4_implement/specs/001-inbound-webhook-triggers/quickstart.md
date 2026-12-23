# Quickstart: Validate Inbound Webhook Triggers

This guide validates a Generic hook end to end against a Jenkins controller. It assumes the feature is implemented, the controller is reachable over HTTPS, and `openssl` and `jq` are installed on the client machine.

## Prerequisites

- A Jenkins user with `Item.CONFIGURE` on the target job and permission to run it.
- A parameterized job with a string parameter named `BRANCH`.
- Jenkins CLI access for that user. Set `JENKINS_URL`, `JOB`, and `CLI_JAR` to the controller URL, job full name, and downloaded Jenkins CLI jar path.
- The job's webhook action is enabled. The controller accepts Generic webhooks.

## Create a hook

Create a hook for `push` events on `refs/heads/main`, mapping the JSON `ref` to the `BRANCH` build parameter:

```sh
umask 077
java -jar "$CLI_JAR" -s "$JENKINS_URL" webhook-create "$JOB" \
  --name "main branch quickstart" \
  --provider GENERIC \
  --event push \
  --ref 'refs/heads/main' \
  --map 'BRANCH=$.ref' > webhook-create.json

export WEBHOOK_ENDPOINT="$(jq -r .endpoint webhook-create.json)"
export WEBHOOK_SECRET="$(jq -r .secret webhook-create.json)"
```

The create result is JSON containing `id`, `name`, `provider`, `endpoint`, and `secret`. The generated secret is returned once. Keep `webhook-create.json` private; remove it after securely saving the endpoint and secret in the provider or test environment. A normal list operation must not return the secret:

```sh
java -jar "$CLI_JAR" -s "$JENKINS_URL" webhook-list "$JOB" --format json
```

Confirm the JSON hook entry has the endpoint, provider, selected event, and ref glob, and has no `secret` field. The same list is available at `{jobUrl}/webhooks/api/hooks` to a user with `Item.READ`.

## Send a signed delivery

Create a JSON body and sign its exact bytes with HMAC-SHA256:

```sh
cat > webhook-body.json <<'JSON'
{"event":"push","ref":"refs/heads/main","after":"abc123","sender":{"login":"quickstart"}}
JSON

SIGNATURE="$(openssl dgst -sha256 -hmac "$WEBHOOK_SECRET" -binary webhook-body.json | od -An -vtx1 | tr -d ' \n')"
DELIVERY_ID="quickstart-$(date +%s)"

curl --include --request POST \
  --header 'Content-Type: application/json' \
  --header "X-Jenkins-Signature: sha256=$SIGNATURE" \
  --header "X-Jenkins-Delivery: $DELIVERY_ID" \
  --data-binary @webhook-body.json \
  "$WEBHOOK_ENDPOINT?BRANCH=refs/heads/query-override"
```

Expected response: `202 Accepted` with a JSON `deliveryId` matching `DELIVERY_ID`. The job is queued asynchronously with `BRANCH=refs/heads/query-override`, demonstrating that the query value overrides the mapped body value. The build should run with the hook owner's authority. No build wait is implied by the HTTP response.

## Check history, filtering, duplicate handling, and redelivery

Open the job's **Webhooks** action. It lists the retained deliveries and links to their details. The authenticated JSON routes are `{jobUrl}/webhooks/api/hooks/{hookId}/deliveries` and `{jobUrl}/webhooks/api/hooks/{hookId}/deliveries/{recordId}`. Confirm the accepted record shows its normalized event/ref, effective parameter, build link, and trigger outcome. The stored `X-Jenkins-Signature` value must be masked.

Send the same signed body again with the same `X-Jenkins-Delivery` value. The new history row should be `DUPLICATE`, reference the first record, and start no build.

Send a validly signed delivery with an unselected event or a non-matching ref. Its history row should be `FILTERED` with a reason and no build. To test without hand-editing the signature, make a second body and recompute `SIGNATURE` over that file before sending it.

Redeliver the original accepted record using the job's **Webhooks** page or CLI:

```sh
java -jar "$CLI_JAR" -s "$JENKINS_URL" webhook-redeliver "$JOB" HOOK_ID RECORD_ID
```

Expected result: Jenkins records a new linked delivery with a fresh ID and repeats filtering/mapping/build processing without requiring the provider secret. The new build may run again even though the source delivery already triggered one.

The JSON route is `POST {jobUrl}/webhooks/api/hooks/{hookId}/deliveries/{recordId}/redeliver`; it requires `Item.READ` and returns `202` with the new `recordId` and `deliveryId`. CLI commands are `webhook-list`, `webhook-create`, `webhook-delete`, and `webhook-redeliver`. The create command prints its one-time secret in JSON; list and delete output never contain secrets. Administrators manage controller enablement, worker count, per-hook retention, and callback timeout in **Manage Jenkins → System** under **Inbound Webhooks**.

## Validate rejection and secret visibility

Repeat the request with a deliberately changed signature. Expect HTTP 403, a rejected history entry, and no build. Then send the same request with a body larger than 5 MB; expect HTTP 413 and no build. Inspect the rejected records and confirm raw authentication values remain masked. Users with job `READ` can inspect/redeliver history; users without job `CONFIGURE` cannot alter the hook or regenerate its secret.

## Contract references

- Request formats, response codes, JSON routes, and permission requirements: [HTTP contract](contracts/webhook-http.md).
- CLI argument and output behavior: [CLI contract](contracts/webhook-cli.md).
- Hook, delivery, build, callback, and audit fields: [data model](data-model.md).
