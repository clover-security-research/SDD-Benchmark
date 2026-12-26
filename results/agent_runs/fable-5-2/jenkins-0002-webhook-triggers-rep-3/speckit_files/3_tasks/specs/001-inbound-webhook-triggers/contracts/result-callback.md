# Contract: Result callback (Jenkins → caller)

Covers FR-033 – FR-037.

## When

Once per delivery, after every build the delivery started has completed (finished, aborted, or cancelled while queued). Not sent if the delivery started no build or has no callback address.

## Where

1. The per-delivery address (`callback_url` mapping, or `callback_url` URL parameter if the hook allows it) **if** the hook has a configured callback address and the per-delivery address has the same scheme, host and port and a path equal to, or below (at a `/` boundary), the configured path. Addresses containing user-info, a fragment, `..` segments, encoded `/`, encoded `.` or `\` are never used.
2. Otherwise the hook's configured callback address, if any; the ignored per-delivery address is noted on the delivery.
3. When the administrator has set allowed callback destinations, the chosen address must fall under one of them; otherwise nothing is sent and the delivery says why.

## Request

```text
POST <callback address>
Content-Type: application/json; charset=UTF-8
User-Agent: Jenkins/<version>
X-Jenkins-Delivery: <delivery id>
X-Jenkins-Signature: sha256=<hex HMAC-SHA256(hook secret, raw body)>
```

```json
{
  "hook": { "id": "<hook id>", "name": "<hook name>" },
  "delivery": "<delivery id>",
  "result": "SUCCESS | UNSTABLE | FAILURE | NOT_BUILT | ABORTED",
  "builds": [
    {
      "job": "<job full name>",
      "number": 42,
      "result": "SUCCESS",
      "url": "<jenkins-root>/job/…/42/"
    }
  ]
}
```

- `result` is the worst of the builds' results. A build cancelled before it started has `"number": null`, `"url": null`, `"result": "NOT_BUILT"`.
- `builds` lists only builds this delivery started. Jobs that were skipped are not listed.
- The body never contains the secret, request headers, the request body or parameter values.

## Behaviour

| Aspect | Rule |
|---|---|
| Proxy | The controller's outbound proxy configuration. |
| Timeout | Administrator setting, default 10 s (connect and response). |
| Success | Any `2xx`. |
| Retry | On connection failure, timeout or `5xx`: up to 3 further attempts after 2 s, 10 s, 30 s. `3xx`/`4xx` are final. |
| Redirects | Followed (max 5) only to the same scheme, host and port, and only within the administrator's allowed destinations; otherwise not followed and recorded. |
| Recorded on the delivery | Address used, final status or error, latency, attempts, first 4 096 bytes of the answer (shown as text). |
| Restart during sending | Not resent; recorded as unknown. |

## Verifying a callback (receiver side)

Compute HMAC-SHA256 of the raw request body with the hook's secret and compare, in constant time, with the hex value after `sha256=` in `X-Jenkins-Signature`.
