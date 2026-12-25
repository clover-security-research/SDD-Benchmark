# Contract: Result Callback

Audience: systems that receive build results from Jenkins. Requirements: FR-032 – FR-038.

## When

Once per delivery that started at least one build and has a permitted callback destination, after every build started by that delivery has completed, was cancelled in the queue, or was deleted before completing.

## Destination

1. `callback_url` query parameter of the delivery (only if the hook lists `callback_url` as allowed in the URL), else
2. the hook's `callback_url` mapping (default `$.callback_url` for Generic hooks), else
3. the hook's configured callback URL.

A destination supplied by the delivery (1 or 2) must match one of the hook's allowed callback prefixes; otherwise **no callback is sent** and the delivery shows "callback destination not permitted". Every destination must also match the administrator's permitted callback destinations (empty by default → no callbacks at all). `https` is required unless the administrator's entry is explicitly `http://…`.

Matching is on parsed URL components (scheme, host, port, path prefix on a segment boundary); URLs with user-info are never permitted.

## Request

```text
POST <callback url>
Content-Type: application/json; charset=utf-8
User-Agent: Jenkins/<version>
X-Jenkins-Callback-Timestamp: <unix seconds>
X-Jenkins-Callback-Signature: v1=<hex>
```

```json
{
  "hook": "<hook name>",
  "delivery": "<delivery id>",
  "builds": [
    { "job": "team/svc-billing", "number": 42, "result": "SUCCESS", "url": "https://jenkins.example.com/job/team/job/svc-billing/42/" }
  ],
  "result": "SUCCESS"
}
```

- `builds[].result`: `SUCCESS`, `UNSTABLE`, `FAILURE`, `ABORTED`, or `NOT_BUILT` (cancelled before starting, or deleted before completing; `number` and `url` are then `null` if no build existed).
- `result`: the worst of `builds[].result`.
- `url` is absolute when the Jenkins root URL is configured, otherwise relative to the Jenkins root.
- Targets that were never started are not listed.

## Verifying that Jenkins sent it

```text
K   = HMAC-SHA256(key = hook secret, message = "jenkins-webhook-callback-v1")
sig = HMAC-SHA256(key = K, message = <timestamp header value> + "." + <raw body bytes>)
```

Accept if `hex(sig)` equals the `v1=` value (constant-time comparison) and the timestamp is recent. The secret itself is never transmitted. The signature uses a derived key on purpose: a callback and its signature cannot be replayed to the hook URL as a delivery.

## Delivery semantics

- Timeout per attempt: the administrator's callback timeout (default 10 s). Jenkins' outbound proxy settings apply.
- `2xx` → sent. Connection failure, timeout or `5xx` → retried up to 3 times after 5 s, 30 s and 2 min. Any other status → failed, not retried.
- `307`/`308` redirects are followed (same method and body, re-signed) up to 5 times, only to permitted destinations. Other redirects, and redirects to destinations that are not permitted, fail the attempt; no request is made to the target.
- Receivers should treat `delivery` as an idempotency key: after a controller restart during an attempt, the same result may be posted again.
- Only the first 4 KB of the response body is read; it is shown, as plain text, with status and latency on the delivery.
