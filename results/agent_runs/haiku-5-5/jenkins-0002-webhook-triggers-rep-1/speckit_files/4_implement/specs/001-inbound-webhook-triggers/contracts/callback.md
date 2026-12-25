# Contract: Result Callback

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Jenkins sends this message to a caller's address once every build started by a delivery has finished (FR-031). It is implemented in `jenkins.webhook.CallbackSender` (research.md D-08, D-09).

## Address resolution (FR-032)

1. The `callback_url` field in the delivery body, mapped through a mapping row or present as a `callback_url` query parameter.
2. Otherwise, the webhook's configured `callbackUrl`.
3. Otherwise, no callback is sent and no `CallbackRecord` is created.

## Request

```text
POST <resolved callback address>
Content-Type: application/json
User-Agent: Jenkins/<version> (webhook-callback)
```

- Sent once per delivery, after all `BuildStarted` entries have a result.
- Request timeout: 10 seconds connect and read (FR-033; configurable, D-17).
- Redirects are followed (FR-033); across protocols (https to http) the follow stops and the response is recorded (research.md C-4).

### Body

```json
{
  "webhook": "<webhook name>",
  "deliveryId": "<delivery id>",
  "outcome": "triggered",
  "result": "SUCCESS",
  "builds": [
    {
      "job": "halden/services/svc-billing",
      "number": 412,
      "result": "SUCCESS",
      "url": "https://jenkins.example.com/job/halden/job/services/job/svc-billing/412/"
    },
    {
      "job": "halden/services/svc-ledger",
      "number": 97,
      "result": "FAILURE",
      "url": "https://jenkins.example.com/job/halden/job/services/job/svc-ledger/97/"
    }
  ]
}
```

- `result` is the overall result: the worst result among `builds`, ordered `SUCCESS` < `UNSTABLE` < `FAILURE` < `ABORTED`/`CANCELLED`. If no build was started, the delivery is not callback-eligible.
- A build cancelled from the queue has `number` omitted and `result` `CANCELLED` (edge case).
- The `url` is absolute when Jenkins' root URL is configured; otherwise relative to the Jenkins root.

## Retries (FR-033, US9-3)

| Attempt | Trigger | Wait before attempt |
|---------|---------|---------------------|
| 1 | Build completion | none |
| 2 | 5xx response or connection failure | 5 s |
| 3 | 5xx or connection failure | 20 s |
| 4 | 5xx or connection failure | 60 s |

- A 2xx, 3xx (after following redirects), or 4xx response ends the attempts. A 4xx is not retried.
- After attempt 4 fails, the record is `FAILED`; the builds keep their results (FR-034).

## Recorded outcome (FR-034)

Stored on the delivery's `CallbackRecord` and shown on the Deliveries tab:

- `attempts` (1–4), `lastStatus` (absent on connection failure), `lastLatencyMs`, and `responseSnippet` (first 4 KB of the response body, as text).
- `state` (`PENDING`, `SENT`, `FAILED`).

## Non-goals in v1

- No signature on the callback body; the caller authenticates Jenkins by the address it configured.
- No host restriction on the callback address (spec Assumptions; research.md R-4).
- No time limit for waiting on builds (spec Assumptions; R-5).
