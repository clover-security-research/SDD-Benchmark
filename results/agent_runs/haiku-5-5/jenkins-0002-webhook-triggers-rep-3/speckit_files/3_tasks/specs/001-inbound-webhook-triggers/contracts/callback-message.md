# Contract: Result callback message

The message the controller posts to a callback URL once every build started by a delivery has
reached a final state (FR-040). Sent by `jenkins.webhook.CallbackSender` (research R15).

## Request

```text
POST <callback URL>
Content-Type: application/json; charset=UTF-8
User-Agent: Jenkins/<version> (webhook-callback)
```

- The callback URL is, in order: the delivery's `callback_url` mapping, the delivery's `callback_url`
  query parameter, then the hook's configured callback URL (FR-041). If none is present, nothing is sent.
- Only `http` and `https` are allowed (FR-042). Other schemes are not sent, and the delivery records the reason.
- Redirects are followed. The configured outbound proxy is used. The timeout is the callback timeout
  (default 10 s).
- Retries: up to 3 more attempts, with increasing waits, when the target answers with a 5xx or cannot be
  reached. A 4xx response is not retried.
- The request does not carry credentials. The sender's own URL is trusted because the delivery has
  already passed authentication (spec Assumptions).

## Body

```json
{
  "hook": "release-on-push",
  "deliveryId": "72d3162e-cc78-11e3-81ab-4c9d0a2b9e3e",
  "overallResult": "FAILURE",
  "completedAt": "2026-12-24T10:21:07Z",
  "builds": [
    {
      "job": "team-a/service-api",
      "number": 142,
      "result": "SUCCESS",
      "url": "https://jenkins.example.com/job/team-a/job/service-api/142/"
    },
    {
      "job": "team-a/service-web",
      "number": 87,
      "result": "FAILURE",
      "url": "https://jenkins.example.com/job/team-a/job/service-web/87/"
    }
  ]
}
```

| Field | Type | Meaning |
|---|---|---|
| `hook` | string | Hook name (FR-040). |
| `deliveryId` | string | The sender's delivery identifier, or the generated one (FR-017). |
| `overallResult` | string | The worst result among `builds`: `FAILURE` > `ABORTED` > `UNSTABLE` > `SUCCESS`. `NOT_BUILT`, `CANCELLED_BEFORE_START` count as `ABORTED`. |
| `completedAt` | string (RFC 3339, UTC) | Time the last build reached a final state. |
| `builds[].job` | string | Full job name. |
| `builds[].number` | integer | Build number. `0` if the build was cancelled before it started. |
| `builds[].result` | string | Final result (`SUCCESS`, `FAILURE`, `ABORTED`, `NOT_BUILT`, `UNSTABLE`, `CANCELLED_BEFORE_START`). |
| `builds[].url` | string | Absolute URL of the build, or of the job when `number` is `0`. |

Builds of also-start jobs that were not started (not found, or the owner lacks permission) are not in
`builds`. They appear in the delivery record instead.

## Outcome on the delivery

The result of the send is recorded on the delivery (FR-049): HTTP status (`0` if unreachable), latency,
the first 4 KB of the response body, and the number of attempts. The Deliveries tab shows it.

## Stability

The field names above are part of the public contract. Adding fields is compatible. Renaming or removing
fields is a breaking change.
