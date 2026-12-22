# Contract: Result callback

**Covers**: FR-032, FR-034 … FR-039; US9. Sent by `jenkins.webhooks.callback.CallbackSender`.

## When

Exactly once per delivery, after every build it started has finished (`SUCCESS`, `UNSTABLE`, `FAILURE`,
`ABORTED`) or its queue item was cancelled (`NOT_BUILT`). Deliveries that started no builds (`filtered`,
`duplicate`, `disabled`, `failed`) send nothing.

## Destination resolution

1. Delivery-supplied: value mapped to reserved target `callback_url` (Generic default `$.callback_url`), or for Generic hooks the `callback_url` query parameter (query wins).
2. Otherwise the hook's configured `callbackUrl`.
3. Policy (all must hold, else no request, outcome `REFUSED` "callback destination not allowed"):
   - scheme `http` or `https`;
   - `(scheme, host, port)` equals the hook's `callbackUrl` or one of `allowedCallbackDestinations`;
   - host matches the admin `callbackAllowedHosts` list if that list is non-empty;
   - no resolved address is link-local unless `allowLinkLocalCallbacks`.

## Request

```http
POST <callback-url>
Content-Type: application/json; charset=UTF-8
User-Agent: Jenkins-Webhook/<jenkins-version>
X-Jenkins-Delivery: <delivery-id>
X-Jenkins-Hook: <hook-id>
X-Jenkins-Signature: sha256=<hex HMAC-SHA256(hook secret, body)>

{
  "hook": {"id": "<hook-id>", "name": "<name>", "job": "<job full name>"},
  "delivery": {"id": "<delivery-id>", "redeliveryOf": null},
  "builds": [
    {"job": "halden/services/svc-billing", "number": 812, "result": "SUCCESS", "url": "https://ci.example.com/job/halden/job/services/job/svc-billing/812/"},
    {"job": "svc-ledger", "number": null, "result": "NOT_BUILT", "url": null}
  ],
  "result": "NOT_BUILT"
}
```

`result` = worst of the build results by `hudson.model.Result` ordering (`SUCCESS < UNSTABLE < FAILURE < NOT_BUILT < ABORTED`).

## Transport

- Jenkins proxy settings (`ProxyConfiguration.newHttpClientBuilder()`), no automatic redirects.
- Timeout: `callbackTimeoutSeconds` (default 10 s) for connect and response.
- Redirects (`301/302/303/307/308`): followed manually up to 3 hops only if the `Location` passes the policy (303 → GET is **not** performed; treated as final). Otherwise stop with outcome `REDIRECT_NOT_FOLLOWED` and record the status.
- Retries: on `5xx` or I/O error, up to 3 retries after 10 s, 30 s, 90 s. `2xx` → `SENT`; `4xx` → `FAILED` without retry.
- Recorded on the delivery: final HTTP status, latency (ms), attempts, first 4096 bytes of the response body, error message.
- Pending callbacks persist across restarts and resume (FR-039).
