# Contract: Result Callback

Sent once all builds started by a delivery have finished. Nothing is sent if no build started.

```http
POST /api/requests/8812/result HTTP/1.1
Content-Type: application/json; charset=utf-8
X-Jenkins-Delivery: 6f1c…
```

```json
{
  "hook": "<hook-id>",
  "delivery": "6f1c…",
  "builds": [
    {"job": "folder/web", "number": 42, "result": "SUCCESS", "url": "https://jenkins.example/job/folder/job/web/42/"},
    {"job": "svc-ledger", "number": null, "result": "NOT_BUILT", "url": null}
  ],
  "result": "NOT_BUILT"
}
```

- `result` is the worst individual result in Jenkins' order: `SUCCESS`, `UNSTABLE`, `FAILURE`, `NOT_BUILT`, `ABORTED`.
- A build cancelled in the queue is `NOT_BUILT` with a null `number` and `url`.
- `url` is null if the administrator has not set the Jenkins URL.
- Skipped jobs are not listed.

## Choosing the destination

1. `callback_url` from the query string
2. `callback_url` from the body mapping
3. The hook's callback URL

If the chosen URL is refused, there is no fallback to the next one. An empty value counts as absent.

## Destination rules

Applied to every hop, including redirects:

| Rule | Delivery-supplied URL | Hook's own URL |
|---|---|---|
| Scheme is `http` or `https` | Yes | Yes |
| Host is that of the hook's callback URL, or in its allowed hosts | Yes | No |
| Not loopback, unspecified, link-local, multicast, broadcast or cloud metadata | Yes | Yes |
| Private address only if an administrator approved the host | Yes | Yes |

All resolved addresses must pass, and Jenkins connects only to an address it checked. Address ranges are listed in [research R16](../research.md#r16-callback-destinations).

## Delivery behaviour

| Response | Handling |
|---|---|
| 2xx | `SUCCEEDED` |
| 301, 302, 307, 308 | Repeat the `POST` at the new URL, up to 3 hops |
| 303 | Follow with `GET`, counting as a hop |
| 5xx, timeout, connection error | Retry after 5 s, 30 s and 2 min, then `FAILED` |
| Other statuses, too many redirects, TLS verification error | `FAILED`, no retry |
| Destination rule violated | `REFUSED`, no retry |

- The timeout (default 10 s) covers one attempt including redirects.
- After a crash during sending, Jenkins may send the same callback again. Receivers should use `X-Jenkins-Delivery` to ignore repeats.
- If the hook is deleted, pending callbacks are dropped.
