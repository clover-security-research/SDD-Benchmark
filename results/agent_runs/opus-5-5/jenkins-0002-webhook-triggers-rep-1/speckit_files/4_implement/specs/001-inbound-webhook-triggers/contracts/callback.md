# Contract: Result Callback

**Sender**: `jenkins.webhooks.CallbackSender` / `CallbackTracker`
**Requirements**: FR-029 – FR-033, US7-4…9, edge cases "Callback with no builds", "Callback never completes"

## When

Exactly once per delivery that started ≥ 1 build, after every started build is final (completed, aborted, or
cancelled while queued). Deliveries that started nothing send no callback. Pending callbacks survive restarts;
builds that finished while the controller was down are reconciled at startup and the callback is sent then.

## Where (URL resolution)

1. Delivery-supplied URL: value mapped to the reserved target `callback_url`, or for Generic hooks the
   `callback_url` query parameter (query wins).
2. If present and it starts with an allowed prefix → use it.
3. If present and not allowed → no request; delivery shows "callback URL not allowed by hook configuration";
   builds still start (US7-6). The hook's configured URL is **not** used in this case.
4. If absent → hook's `callbackUrl` if configured; otherwise no callback.

Allowed prefixes = hook `allowedCallbackPrefixes`, or if empty and `callbackUrl` set, `scheme://host[:port]/` of
`callbackUrl`. Matching is on normalized URIs (lowercased scheme/host, default port removed, dot-segments
removed); a prefix without a path ends with `/`.

Destination policy (FR-032), checked for the initial URL and every redirect target:
- scheme must be `http` or `https`;
- host must not resolve to loopback, any-local, link-local (incl. `169.254.169.254`) or a cloud-metadata address
  (`fd00:ec2::254`, `100.100.100.200`, `metadata.google.internal`), unless the administrator enabled
  *Allow callbacks to loopback/link-local addresses*.
Failure → state `REFUSED`, error "destination address not allowed".

## Request

```http
POST <callback URL>
Content-Type: application/json;charset=UTF-8
User-Agent: Jenkins/<version> webhooks
X-Jenkins-Hook: <hookId>
X-Jenkins-Delivery: <deliveryId>

{
  "hook": "<hookId>",
  "delivery": "<deliveryId>",
  "builds": [
    {"job": "payments-api", "number": 42, "result": "SUCCESS", "url": "https://ci.example/job/payments-api/42/"},
    {"job": "svc-billing",  "number": null, "result": "ABORTED", "url": null}
  ],
  "result": "ABORTED"
}
```

- `builds[*].number`/`url` are `null` for items cancelled while queued.
- `result` = worst of `builds[*].result` by `hudson.model.Result` severity
  (`SUCCESS` < `UNSTABLE` < `FAILURE` < `NOT_BUILT` < `ABORTED`).
- `url` uses the configured Jenkins root URL; `null` if unset.
- The request is not signed in this iteration (out of scope; receivers rely on the prefix allow-list and the
  unguessable delivery ID).

## Transport

- `ProxyConfiguration.newHttpClientBuilder()` (controller proxy settings), redirects handled manually (≤ 5 hops,
  each must be allowed; otherwise state `FAILED`, error "redirect to disallowed URL").
- Timeout: `callbackTimeoutSeconds` (default 10) per attempt.
- Retry: on 5xx or connection error/timeout, up to 3 more attempts after 2 s, 8 s, 30 s. 2xx → `SENT`;
  4xx → `FAILED` without retry.
- Stored on the delivery: URL, final status code, latency of the last attempt, attempts, first 4 KB of the
  response body (as text), error.
