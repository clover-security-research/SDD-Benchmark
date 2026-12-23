# HTTP and CLI Contract: Inbound Webhook Triggers

This contract describes the inbound receiver and supported Jenkins management interfaces. Jenkins job paths use the normal item URL format, including `/job/<name>/` segments for nested jobs.

## Provider Receiver

### `POST /webhook/{hookId}/`

Public provider endpoint. It does not require a Jenkins session or crumb; only this receiver path is excluded from crumb validation. Jenkins advertises an HTTPS URL built from the configured Jenkins root URL.

The receiver reads a bounded request body of at most 5 MB and authenticates the exact raw bytes before parsing JSON or GitHub's form-encoded `payload` field. If an administrator disables the feature globally, authenticated deliveries continue to be recorded as `disabled` and acknowledged with `202`; the management UI/action is hidden and no build is scheduled.

| Preset | Event header/value | Delivery identifier | Authentication |
|---|---|---|---|
| GitHub | `X-GitHub-Event` | `X-GitHub-Delivery` | HMAC-SHA256 hex of raw body in `X-Hub-Signature-256: sha256=<hex>`. |
| GitLab | `X-Gitlab-Event` | `webhook-id`, then `Idempotency-Key`, then `X-Gitlab-Event-UUID` | Constant-time compare configured secret with `X-Gitlab-Token`. |
| Bitbucket Cloud | `X-Event-Key` | `X-Request-UUID` when supplied | HMAC-SHA256 hex of raw body in `X-Hub-Signature: sha256=<hex>`. |
| Generic | JSON `event` string (defaults to `trigger`) | `Idempotency-Key` when supplied | HMAC-SHA256 hex of raw body in `X-Jenkins-Webhook-Signature: sha256=<hex>`. |

All event and delivery headers are read case-insensitively. Provider-specific adapters map the provider's event payload into event, reference, branch, revision, and sender values. Signature/token headers and other credential-bearing headers are redacted in delivery history and APIs.

#### Request processing

1. Resolve `hookId` in the registry and load the current job property. Unknown IDs return `404`.
2. Read no more than 5 MB, retain the received bytes for the delivery record, assign the supplied provider ID or a Jenkins-generated `deliveryId`, and validate the selected provider proof. Missing or invalid proof for a known hook returns `403`, records a rejected receipt without starting builds, and never reveals whether an individual signature component matched.
3. Store a unique receipt `recordId`; the `deliveryId` is stable across provider retries. Only authenticated receipts participate in duplicate detection or redelivery. Persist the record before acknowledging an authenticated request.
4. Return `202` promptly with identifiers, then asynchronously process enabled state, event/reference filters, mappings, target authorization, queue scheduling, and callbacks.

#### Responses

| Status | Meaning |
|---:|---|
| `202 Accepted` | Authenticated request is durably recorded. Includes `deliveryId` and unique `recordId`. Disabled, filtered, duplicate, or later processing failures are recorded asynchronously and do not alter the acknowledgement. |
| `400 Bad Request` | Authenticated request has malformed JSON/form payload or invalid required provider event shape. The record has a safe reason and no build is started. |
| `403 Forbidden` | Hook is known but secret proof is absent or invalid. A rejected receipt is recorded; no build is started. |
| `404 Not Found` | Hook ID is unknown or has been deleted. |
| `405 Method Not Allowed` | Method is not POST; response includes `Allow: POST`. |
| `415 Unsupported Media Type` | Authenticated request uses a body media type not supported by its preset; no build is started. |
| `413 Payload Too Large` | Request exceeds 5 MB; no build is started. If the full request cannot be authenticated, only bounded receipt metadata is retained. |
| `503 Service Unavailable` | Jenkins cannot durably record an otherwise valid request; sender may retry using the same provider delivery ID. |

Example accepted response:

```json
{
  "deliveryId": "provider-or-generated-id",
  "recordId": "jenkins-receipt-id",
  "status": "accepted"
}
```

The endpoint does not include secrets in its response. Repeated provider IDs for a hook create a visible duplicate receipt and do not schedule builds while the original delivery ID remains in that hook's retained history. Authenticated deliveries to a disabled hook return `202` and finalize as `disabled` without a build.

## Job Management and API

The job's Webhooks action is available under the job URL (for example, `/job/example/webhooks/`). Mutations are POST-only, require `Item.CONFIGURE`, and retain Jenkins crumb validation.

| Operation | Jenkins surface | Permission |
|---|---|---|
| Create hook | Webhooks job form/action or `webhook-create` CLI | `Item.CONFIGURE` |
| Edit, enable, disable, regenerate secret, transfer ownership, delete | Webhooks job form/actions | `Item.CONFIGURE` |
| Convert remote-build token | POST action on an eligible `AbstractProject` Webhooks page | `Item.CONFIGURE`; creates a Generic HMAC hook and reveals its secret once; leaves the legacy token and route enabled |
| List hooks | `GET JOB_URL/webhooks/api/json` | `Item.READ`; no secret field is exported |
| Read delivery details | `GET JOB_URL/webhooks/delivery/{recordId}/api/json` | `Item.READ`; credential-bearing headers and sensitive URL components are redacted |
| Redeliver retained delivery | Webhooks history action or `webhook-redeliver` CLI | `Item.READ` per FR-018; skips the original proof check, creates a new `deliveryId` and `recordId`, records the initiating user and `redeliveryOf`, and re-applies filters and owner authorization |

The list API exposes hook ID, name, provider, selected events, enabled state, owner ID/display name, endpoint URL, and retained-history count. It never exposes the secret. The delivery API exposes the data described in [data-model.md](../data-model.md), subject to header, credential, and callback URL redaction. Stapler `@Exported` properties are explicitly selected; raw model serialization is not used.

## CLI

All commands use Jenkins' standard authenticated CLI transport. Commands resolve the target job and apply the same permissions as their UI/API equivalents. JSON output is used for structured results; hook secrets are omitted except that `webhook-create` prints the newly generated secret once to its invoking user.

```text
webhook-list JOB [--format json|text]
webhook-create JOB --name NAME --provider PROVIDER [--event EVENT ...]
webhook-delete JOB HOOK_ID
webhook-redeliver JOB RECORD_ID
```

The CLI is required to support the list, create, delete, and redeliver operations from FR-023. Editing other hook fields remains available in the job UI and supported configuration interfaces.

## Build Parameter Mapping

- Resolve configured JSON paths against the parsed body. Supported syntax is root `$`, named fields (`$.repository.name`), array indices (`$.changes[0]`), and quoted field names (`$['field.with.dot']`).
- Omit a mapping whose path does not resolve. Convert scalar values to strings; object/array mapping values use compact JSON text. Truncate values to 4 KB.
- Apply query parameters after mapped values; for a repeated query name, the last value wins. Only parameters defined by the target job are passed.
- Schedule the hook job and each configured additional job as separate targets. Use the hook owner's authority and the same eligible mapped/query values for each target. One missing or unauthorized target does not block other authorized jobs.

## Callback Contract

When configured, Jenkins sends one JSON POST after all builds for the delivery complete, or as soon as a filtered/disabled delivery is finalized. A delivery-specific `callback_url` mapped value or query parameter takes precedence over the hook default.

```json
{
  "hookId": "hook-id",
  "deliveryId": "delivery-id",
  "outcome": "triggered",
  "builds": [
    {
      "job": "folder/job",
      "number": 42,
      "result": "SUCCESS",
      "url": "https://jenkins.example/job/folder/job/job/42/"
    }
  ]
}
```

For a delivery with no started builds, `builds` is empty and `outcome` carries its final status. Jenkins uses configured proxy settings, applies the global per-attempt timeout (10 seconds by default), follows a bounded number of redirects while validating each destination, and retries server failures and connection failures at most three times after the initial attempt. Callback status, attempt count, latency, final response status, and up to 4 KB of response text are retained independently of build results.

## Operational Diagnostics

An administrator-only diagnostics/API view reports delivery totals by outcome, acknowledgement latency summary, current and peak worker queue depth, time-to-first-build summary, and callback success/failure counts. It includes no payloads, request credentials, hook secrets, or full callback URLs.
