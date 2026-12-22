# Contract: Result Callback (outbound)

**Consumers**: senders that want to learn the result (for example the Orbis deploy portal).
**Implements**: FR-029 … FR-033.

## When

The callback is sent exactly once per delivery, after every build the delivery started (scheduled or merged) is terminal: completed, or cancelled/removed from the queue, which counts as `NOT_BUILT`.

- Outcome `error` with zero builds → sent immediately, with `builds: []` and `result: "NOT_BUILT"`.
- `filtered`, `duplicate`, `disabled`, `interrupted` and rejected requests → never sent.

## Destination resolution

1. A delivery-supplied URL, taken from the `callback_url` parameter mapping (Generic default `$.callback_url`) or from the `callback_url` query parameter if allowed. It is used **iff** the scheme is `http` or `https` **and** the URL starts with one of the hook's `allowedCallbackPrefixes` (plain string prefix match on the normalized URI: lowercase scheme and host, default port removed, no userinfo allowed).
2. Otherwise, the hook's configured `callbackUrl`, if set. If a delivery-supplied URL was rejected, the delivery records "callback URL not allowed".
3. Otherwise, no callback. The delivery records "no callback destination".

## Request

```http
POST {destination}
Content-Type: application/json; charset=UTF-8
User-Agent: Jenkins-Webhooks/{jenkins.version}
X-Jenkins-Hook: {hookId}
X-Jenkins-Delivery: {deliveryId}

{
  "hook": "{hook name}",
  "delivery": "{deliveryId}",
  "builds": [
    {"job": "halden/services/svc-billing", "number": 412, "result": "SUCCESS",
     "url": "https://jenkins.example/job/halden/job/services/job/svc-billing/412/"}
  ],
  "result": "SUCCESS"
}
```

- `builds[].number` and `url` are `null` if the item never started (`result: "NOT_BUILT"`).
- `builds` contains only jobs that were started. Skipped jobs are not listed (their names may be confidential, FR-028).
- `result` is the worst result among the builds, using `hudson.model.Result` ordering: SUCCESS < UNSTABLE < FAILURE < NOT_BUILT < ABORTED.
- The body does not include the hook secret. (Signing the callback is out of scope for this release, and the receiver is protected by the prefix allowlist.)

## Transport rules

- Uses Jenkins' HTTP proxy configuration (`ProxyConfiguration`).
- Connect and request timeout = the instance setting (default 10 s).
- Retries: on a 5xx status, timeout or connection error, up to **3 retries**, after about 1 s, 5 s and 25 s. 2xx means success. A 4xx other than a redirect means a final failure with no retry.
- Redirects (301/302/303/307/308): followed for at most 5 hops, and only if the `Location` target is the configured `callbackUrl` or starts with an allowed prefix. Otherwise the callback stops with the reason "redirect to non-allowed destination `<host>`".
- The response body is read up to 4 KB and stored as an excerpt.
- Pending or in-progress callbacks survive a controller restart (they resume from the `pending.xml` journal).

## Recorded outcome (shown on the delivery)

`destination`, the final `statusCode` or connection error, `latencyMs`, the first 4 KB of the response body, and the attempt list (see [data-model.md §3b](../data-model.md)).
