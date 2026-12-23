# Webhook Interfaces

This contract covers public provider ingress, authenticated per-job management/history routes, callbacks, and CLI behavior. Exact Stapler action method names can follow Jenkins conventions; the paths and behavior below are the stable feature contract.

## Provider Ingress

### Address and request

`POST {JENKINS_URL}/webhook/{hookId}`

- The hook ID is opaque and unique. It does not include the job full name.
- Supported content types: `application/json`; GitHub also supports `application/x-www-form-urlencoded` with a usable `payload` field containing JSON.
- Maximum received body size: 5 MiB. Reject a larger request before parsing or queueing.
- Provider proof is checked against the exact received body/header contract before parsing:
- Disabled hooks still require valid provider proof; only validly authenticated requests receive the acknowledged-disabled response.

| Preset | Credential | Event | Delivery ID | Ref selector |
|---|---|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex>`, HMAC-SHA-256 | `X-GitHub-Event` | `X-GitHub-Delivery` | `$.ref` |
| GitLab | `X-Gitlab-Token` | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` | `$.object_attributes.target_branch` |
| Bitbucket Cloud | `X-Hub-Signature: sha256=<hex>`, HMAC-SHA-256 | `X-Event-Key` | `X-Request-UUID` | `$.push.changes[0].new.name` |
| Generic | `X-Jenkins-Signature: sha256=<hex>`, HMAC-SHA-256 | payload `event`, default `trigger` | `X-Jenkins-Delivery` | `$.ref` |

If the provider delivery ID header is absent, Jenkins generates an ID. A replayed provider ID is unique only within its hook.

The preset editor offers editable starter mappings where fields are available: GitHub `BRANCH=$.ref`, `GIT_SHA=$.after`, `SENDER=$.sender.login`; GitLab `BRANCH=$.object_attributes.target_branch`, `GIT_SHA=$.checkout_sha`, `SENDER=$.user_username`; Bitbucket Cloud `BRANCH=$.push.changes[0].new.name`, `GIT_SHA=$.push.changes[0].new.target.hash`, `SENDER=$.actor.display_name`; Generic `BRANCH=$.ref`, `GIT_SHA=$.sha`, `SENDER=$.sender`.

### Responses

| Status | Meaning | Body |
|---|---|---|
| `202 Accepted` | Authenticated request durably admitted for async processing. Disabled hooks also return this status. | JSON with `deliveryId` and `status` (`accepted` or `disabled`). |
| `200 OK` | Delivery ID already recorded for this hook; no build is scheduled again. | JSON with `deliveryId` and `status: duplicate`. |
| `400 Bad Request` | Unsupported content type, malformed JSON/form payload or unusable required provider fields. | Generic error code/message; no secret values. |
| `403 Forbidden` | Missing or invalid provider proof. | Generic error body; do not distinguish missing from invalid proof. |
| `404 Not Found` | Unknown hook ID. | Generic not-found response. |
| `413 Payload Too Large` | Body exceeds 5 MiB. | Generic error body. |
| `503 Service Unavailable` | Admission capacity prevents durable acceptance. Attributable outcome is recorded; sender should retry after `Retry-After`. | Generic overload body and `Retry-After`. |

The acceptance response is returned after the delivery attempt and idempotency key are durable, but before filters, build scheduling, or callbacks finish. Each attempt has an internal `recordId`; the public `deliveryId` may repeat when a duplicate is recorded. Target processing failures do not retroactively alter the HTTP response.

## Job Management and History

Routes are attached to the job's Webhooks action and protected by Jenkins item permissions:

- `GET {itemUrl}/webhooks/`: hook list and management page; its JSON projection is available at `{itemUrl}/webhooks/api/json`.
- `GET {itemUrl}/webhooks/{hookId}/deliveries/`: recent delivery list; JSON projection at `{itemUrl}/webhooks/{hookId}/deliveries/api/json`.
- `GET {itemUrl}/webhooks/{hookId}/deliveries/{recordId}/`: delivery attempt details; JSON projection at the corresponding `/api/json` URL.
- `POST {itemUrl}/webhooks/create`, `{itemUrl}/webhooks/{hookId}/edit`, `{itemUrl}/webhooks/{hookId}/delete`, `{itemUrl}/webhooks/{hookId}/regenerateSecret`, `{itemUrl}/webhooks/{hookId}/takeOwnership`, `{itemUrl}/webhooks/convertRemoteTrigger`, and `{itemUrl}/webhooks/{hookId}/deliveries/{recordId}/redeliver`: mutations described below.
- `Item.READ`: list hooks (without secrets), list up to the configured number of recent deliveries per hook, view details, and request redelivery.
- `Item.CONFIGURE`: create/edit/delete hooks, regenerate a secret, explicitly take ownership, and configure filters/targets/callbacks.
- All mutating browser routes use POST and Jenkins crumb conventions, except public provider ingress and authenticated CLI operations.
- Secret creation/regeneration may return the newly generated value exactly once. Hook lists and details omit secret values; delivery details mask credential and signature header values.
- Delivery detail includes received headers, query values, body, mapped parameters, filtering/processing reason, started builds and callback outcome. Signature/token values are redacted in all JSON/export projections.
- Redelivery is a POST, creates a new delivery ID with a reference to the original, skips only provider proof verification, and reapplies current filter and mapping configuration.
- Legacy conversion requires `Item.CONFIGURE`, reuses the existing remote-trigger token as the Generic hook secret, and leaves the legacy remote-trigger setting active.

Programmatic JSON operations mirror these actions and permissions. Responses use stable JSON property names (`id`, `name`, `provider`, `events`, `enabled`, `owner`, timestamps, delivery state, reason, builds and callback); credentials are excluded.

## CLI

Provide Jenkins CLI commands to list/create/delete hooks, list/get deliveries, and redeliver a delivery. CLI authorization matches the same item permission policy as the job action. List/get results omit secret values; generated credentials may be printed once by a successful create or rotate operation. The exact command names are implementation-defined by core naming conventions and are listed in CLI help.

## Generic Setup Example

The hook page includes a Generic JSON request example with the generated hook URL and ID filled in. The signature uses the exact body bytes and the secret copied at creation time:

```sh
BODY='{"event":"trigger","ref":"refs/heads/main"}'
SIGNATURE=$(printf %s "$BODY" | openssl dgst -sha256 -hmac "$WEBHOOK_SECRET" | sed 's/^.*= //')
curl --request POST "$JENKINS_URL/webhook/$HOOK_ID" \
  --header 'Content-Type: application/json' \
  --header "X-Jenkins-Signature: sha256=$SIGNATURE" \
  --header "X-Jenkins-Delivery: $(uuidgen)" \
  --data-binary "$BODY"
```

The example is documentation only; v1 does not send a sample delivery from the UI.

## Callback

Send one `POST` JSON document after all queued builds for the delivery reach a final state:

```json
{
  "hookId": "opaque-hook-id",
  "deliveryId": "provider-or-generated-id",
  "originalDeliveryId": null,
  "builds": [
    {
      "job": "folder/example",
      "number": 42,
      "result": "SUCCESS",
      "url": "https://jenkins.example/job/folder/job/example/42/"
    }
  ],
  "overallResult": "SUCCESS"
}
```

`overallResult` is the worst Jenkins `Result` among completed builds, or `NOT_BUILT` when no target build was queued. The request uses Jenkins' configured proxy, follows redirects that satisfy the callback destination policy, times out after 10 seconds by default, and retries up to three times with backoff for connection/server failures. A callback override must be HTTP(S), omit URL userinfo, and match the configured hook callback origin or administrator allowlist; this also applies to redirect targets. Delivery history records attempt count, final HTTP status/outcome, total latency, and at most 4 KiB of response text.

When a delivery supplies both a query callback parameter and a mapped callback value, the query value wins; otherwise the mapped value wins over the hook's configured default.
