# Contract: Result Callback

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data**: [../data-model.md](../data-model.md)

The outbound notification that Jenkins POSTs to a caller's callback URL once every build a delivery started has reached a final state (FR-027). Produced by `CallbackNotifier`.

## Request

```
POST {callback_url}
Content-Type: application/json
User-Agent: Jenkins/{version} (webhook-trigger)
```

- Redirects are followed (spec Edge Cases).
- Timeout: 10 seconds per attempt (FR-029; the administrator can change it, FR-040).
- Proxy: the instance's configured proxy (FR-029).
- Retries: up to 3 more attempts on a `5xx` response or a connection error, after 5 s, 30 s and 120 s (research §10). `4xx` responses are not retried; their body is stored and shown (US5 scenario 4).
- Sent once per delivery. A duplicate or a redelivery sends its own callback.

## Body

```json
{
  "hook": { "id": "3f9c…", "name": "push-to-main", "job": "monorepo/deploy" },
  "delivery": {
    "id": "72d3162e-cc78-11e3-81ab-4c9d2c0bd7b1",
    "providerDeliveryId": "72d3162e-cc78-11e3-81ab-4c9d2c0bd7b1",
    "event": "push",
    "receivedAt": 1767100000000
  },
  "builds": [
    {
      "job": "monorepo/deploy",
      "number": 42,
      "result": "SUCCESS",
      "url": "https://jenkins.example.com/job/monorepo/job/deploy/42/",
      "status": "FINAL"
    },
    {
      "job": "monorepo/deploy-eu",
      "number": null,
      "result": null,
      "url": null,
      "status": "NOT_STARTED",
      "reason": "job not found"
    }
  ],
  "result": "SUCCESS"
}
```

## Field rules

| Field | Rule |
|---|---|
| `hook.id`, `hook.name`, `hook.job` | The hook that received the delivery. `hook.job` is the job full name. |
| `delivery.id` | Jenkins' internal delivery ID. |
| `delivery.providerDeliveryId` | The provider's ID, or the generated ID when none was sent. |
| `builds[]` | One entry per build the delivery was asked to start, including those that never started. |
| `builds[].status` | `FINAL` (build finished, including aborted), `NOT_STARTED` (never started, for example "job not found", "not authorized", or cancelled from the queue, or still queued at the 7-day limit). |
| `builds[].result` | Jenkins' build result (`SUCCESS`, `UNSTABLE`, `FAILURE`, `ABORTED`, `NOT_BUILT`), or `null` when not started. |
| `result` (overall) | `SUCCESS` when every started build succeeded and none were `NOT_STARTED`; `FAILURE` if any build is `FAILURE` or `ABORTED`; `UNSTABLE` if the worst is `UNSTABLE`; `NOT_STARTED` when no build started. |

The payload never contains the secret, nor the raw request headers or body (FR-033).

## Response handling

| Caller response | Stored | Retried |
|---|---|---|
| `2xx` | `callbackState = SENT`, status, latency, first 4 KB of body | No |
| `3xx` after redirects | As for the final response | No |
| `4xx` | `callbackState = FAILED`, status, first 4 KB of body (the caller's explanation, US5 scenario 4) | No |
| `5xx` or connection error | As for the last attempt | Yes, up to 3 times |

## Versioning

The JSON shape is the public contract. Adding fields is allowed. Removing or renaming a field needs a new major contract and a documented migration.
