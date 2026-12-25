# Contract: Inbound Delivery Endpoint

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data**: [../data-model.md](../data-model.md)

The public interface that external senders (GitHub, GitLab, Bitbucket Cloud, internal tools) call. Implemented by `WebhookEndpoint` (`UnprotectedRootAction`, URL name `webhook-trigger`).

## Request

```
POST {JENKINS_URL}/webhook-trigger/invoke/{hookId}[?{name}={value}&...]
Content-Type: application/json            (or application/x-www-form-urlencoded for GitHub payload=)
{provider headers, see table}
<raw body, up to 5 MB>
```

- `{hookId}`: the hook's 32-character hex ID (research §2). Unknown IDs get `404`.
- No Jenkins login is needed. The secret check is the only authentication (FR-008, FR-009).
- Only `POST` is accepted. Other methods get `405`.
- Query parameters become build parameters for the delivery's builds. They override mapped body values, and undefined names are ignored (FR-012, US6). A `callback_url` query parameter is also honoured (FR-028).

## Provider headers

| Preset | Signature header and check | Event header | Delivery ID header |
|---|---|---|---|
| `github` | `X-Hub-Signature-256: sha256=<hex>`: HMAC-SHA256 of the raw body, keyed with the secret | `X-GitHub-Event` | `X-GitHub-Delivery` |
| `gitlab` | `X-Gitlab-Token: <secret>`: equal to the hook's secret (constant-time compare) | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` |
| `bitbucket-cloud` | `X-Hub-Signature: sha256=<hex>`: HMAC-SHA256 of the raw body, keyed with the secret | `X-Event-Key` | `X-Request-UUID` |
| `generic` | `X-Jenkins-Signature: sha256=<hex>`: HMAC-SHA256 of the raw body, keyed with the secret | body field `event`, default `trigger` | `X-Jenkins-Delivery` |

The hex digest is lowercase. Comparisons are constant-time (`MessageDigest.isEqual`, the same precedent as `BuildAuthorizationToken`). When a delivery has no delivery-ID header, Jenkins generates one (FR-013).

## Responses

| Status | When | Body | Side effects |
|---|---|---|---|
| `202 Accepted` | Accepted and queued, **or** recorded as `disabled` or `duplicate` | `{"deliveryId": "<providerDeliveryId or generated>", "outcome": "received"}` | Delivery record written. Processing continues in the background (FR-011). |
| `404 Not Found` | Unknown hook ID, or the feature is turned off instance-wide (FR-041) | Empty | None. |
| `403 Forbidden` | Secret check failed | Empty | Recorded as `rejected`. No secret is stored (FR-033). |
| `413 Payload Too Large` | Body larger than 5 MB | Empty | Recorded as `rejected`, with no body kept (FR-015). |
| `503 Service Unavailable` | Dispatcher queue full (research §5) | Empty, with `Retry-After: 5` | Record written as `received`, then re-processed. The provider's retry is safe because of duplicate detection. |
| `405 Method Not Allowed` | Method other than POST | Empty | None. |

`202` on `duplicate` is deliberate: it tells the provider the delivery was received, so it stops retrying (research §6).

## Check order (synchronous, before `202`)

1. Feature enabled and hook ID known → otherwise `404`.
2. Method is `POST` → otherwise `405`.
3. Body at most 5 MB → otherwise `413`, recorded as `rejected` (spec Edge Cases: size is the only check before this).
4. Secret valid for the preset → otherwise `403`, recorded as `rejected`. A disabled hook also needs a valid secret, so an unauthenticated caller cannot learn whether a hook is disabled.
5. Hook enabled → otherwise `202`, recorded as `disabled`.
6. Provider delivery ID not in the hook's history → otherwise `202`, recorded as `duplicate`.
7. Record written as `received`; dispatcher queue has room → `202` with `outcome: received`, else `503`.

## Processing rules (asynchronous, after `202`)

1. **Parse** the body as JSON. GitHub's `payload=` form is decoded first. A body that is neither is recorded as `filtered` with reason `body is not JSON` (spec Edge Cases).
2. **Filter**: the event must be in the hook's `events`; the ref must match `refPattern` (when set). A non-match is recorded as `filtered` with the reason (FR-018).
3. **Map** parameters (research §8, §9): values are truncated to 4 KB; undefined parameters are dropped (FR-003, FR-019).
4. **Authorize**: the owner must hold `Item.BUILD` on each target job. Otherwise the outcome is `unauthorized` (FR-024).
5. **Start** builds: the hook's job, then each "also start" job, as owner (FR-025). Each build carries the hook and delivery IDs.
6. **Outcome**: `triggered` when at least one build started, else as in the table in data-model.md.

## Outcome visibility

Every accepted delivery, including `filtered`, `disabled`, `duplicate` and `rejected`, appears in the job's Deliveries tab and the deliveries API with time, source address, event, delivery ID, outcome and reason (FR-031, SC-005). Full headers, query and body are shown exactly as received, except for the redacted GitLab token (FR-032, FR-033).

## Examples

GitHub `push` to a hook with `refs/heads/main`:

```
POST /webhook-trigger/invoke/3f9c…  
X-GitHub-Event: push
X-GitHub-Delivery: 72d3162e-cc78-11e3-81ab-4c9d2c0bd7b1
X-Hub-Signature-256: sha256=<hex>
{"ref":"refs/heads/main","after":"9d1…","head_commit":{"id":"9d1…"}}
→ 202 {"deliveryId":"72d3162e-…","outcome":"received"}
```

Generic request with a per-environment query (US6):

```
POST /webhook-trigger/invoke/3f9c…?ENV=prod-eu
X-Jenkins-Signature: sha256=<hex>
{"event":"alert","ENV":"staging"}
→ build runs with ENV=prod-eu (query overrides the body)
```

Signature examples are computed over the exact bytes sent. The Generic page in the Webhooks UI shows a ready-to-run example for each hook (spec Assumptions, open question 1), which is documentation only.
