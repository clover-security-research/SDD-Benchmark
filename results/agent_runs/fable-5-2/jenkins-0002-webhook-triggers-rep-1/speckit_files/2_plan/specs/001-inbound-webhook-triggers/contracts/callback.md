# Contract: Result callback

Sent by Jenkins once per delivery when every build that delivery started has completed
(FR-032–FR-036). Nothing is sent for deliveries that started no build, or when the hook was
deleted meanwhile.

## Destination

1. URL supplied by the delivery: mapping target `callback_url` (Generic default: `$.callback_url`),
   overridden by URL parameter `callback_url` if the hook allows that URL parameter.
2. Otherwise the hook's configured callback URL.

The destination — and every redirect target — must be `http` or `https`, contain no user-info,
and match an entry of *Manage Jenkins → System → Webhooks → Approved callback destinations*
(`scheme://host[:port][/path-prefix]`, host may start with `*.`). The list is empty by default.
A destination that does not match is not contacted; the delivery shows
"callback destination not allowed".

## Request

```http
POST <callback url>
Content-Type: application/json;charset=UTF-8
User-Agent: Jenkins/<version> (webhook callback)
```

```json
{
  "hook": "<hook name>",
  "delivery": "<delivery id>",
  "builds": [
    {"job": "<full name>", "number": 42, "result": "SUCCESS", "url": "<absolute build url>"}
  ],
  "result": "SUCCESS"
}
```

- `builds[].result`: `SUCCESS`, `UNSTABLE`, `FAILURE`, `NOT_BUILT`, `ABORTED`. A queue item that
  was cancelled has `result` `NOT_BUILT`, `number` `null` and `url` `null`.
- `result`: the worst of `builds[].result`.
- Jobs that were skipped are not listed.
- No Jenkins credentials, cookies, hook secret or signature are sent.

## Behaviour

| Aspect | Value |
|---|---|
| Proxy | controller's proxy configuration (`ProxyConfiguration`) |
| Timeout | administrator setting, default 10 s, per attempt |
| Redirects | at most 5, each hop checked against the approved list; a hop that is not approved ends the attempt as failed |
| Retries | up to 3 more attempts (after 5 s, 30 s, 120 s) on 5xx, timeout or connection failure; not on 2xx/3xx/4xx |
| Recorded on the delivery | destination, HTTP status, latency, first 4 KB of the response body (shown as inert text), number of attempts |
| Restart | a pending callback is sent after the controller comes back |
