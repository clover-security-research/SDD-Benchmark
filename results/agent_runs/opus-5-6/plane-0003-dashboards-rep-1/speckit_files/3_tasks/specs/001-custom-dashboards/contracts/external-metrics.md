# Contract: External Metric Fetching and Image Rendering

## Test connection

`POST /api/workspaces/{slug}/dashboards/{id}/test-source/`, owner and editors only.

```json
{"url": "https://metrics.example.com/v1/nps", "header_name": "Authorization",
 "header_value": "Bearer …", "value_path": "data.score", "widget_id": null}
```

- `widget_id` is optional and must belong to this dashboard. When `header_value` is absent, that widget's stored value is used, but only if the origin of `url` equals its `header_origin`. Otherwise: `400 header_value_required`.
- 10 requests per person per minute across all workspaces, counted atomically before any network activity.
- One fetch, following the rules below. Nothing is saved.
- Success: `200 {"status": 200, "body": "first 4 KB, masked", "value": 42, "value_error": null}`. The UI shows `body` as plain text.
- Refused, unresolvable or unreachable: one message, `400 {"code": "address_unavailable"}`.

## Saving

`header_value` is write-only: absent keeps the stored value, `null` removes it, and a string replaces it and sets `header_origin`. A changed origin with a stored value and no new one: `400 header_value_required`. Reads return `has_header_value` only.

## Fetch rules

In order, for the first address and each of at most 5 redirects:

1. Stop if the 10-second total deadline has passed or external metrics are off for the instance or workspace.
2. Require `http` or `https`, a host, and no embedded username or password.
3. Resolve once. Every resolved address must pass the [address policy](#address-policy).
4. Connect to a checked address, keeping the original host for `Host` and certificate checks. No proxies, no cookies, `GET` only.
5. Add the configured header only if the origin equals `header_origin` and the chain has never left it.

Then read at most 1 MB. A larger body is a failure, not a truncated success. The final status must be 2xx.

### Address policy

| Address | Result |
|---|---|
| Loopback, link-local, unspecified, multicast, broadcast | Always refused |
| Metadata: `169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`, `168.63.129.16` | Always refused |
| IPv6 forms embedding IPv4 | Refused, as in `is_blocked_ip` |
| Other private or reserved, on Cloud | Refused |
| Other private or reserved, self-managed | Allowed only if inside a permitted instance range **and** matched by a workspace internal source (exact host, or range) |
| Public | Allowed |

### Request header rules

- Name: HTTP token characters, max 128. Value: printable, no control characters, max 4,096.
- Refused names, ignoring case: `Host`, `Content-Length`, `Transfer-Encoding`, `Connection`, `Keep-Alive`, `Upgrade`, `TE`, `Trailer`, `Expect`, `Accept-Encoding`, `Cookie`, `Forwarded`, `X-Real-IP`, `X-Original-URL`, `X-Rewrite-URL`, `X-HTTP-Method-Override`, `Metadata`, `Metadata-Flavor`, and anything starting with `Proxy-`, `X-Forwarded-` or `X-aws-ec2-metadata-`.

### Reading the value

Path grammar: names separated by dots, with `[n]` for list positions and `["name"]` for names containing dots; at most 20 steps. The result must be a finite JSON number. Booleans, strings, `NaN` and `Infinity` fail, as does a number equal to the stored secret.

### Error codes

`address_unavailable`, `timeout`, `too_many_redirects`, `response_too_large`, `http_error`, `invalid_json`, `value_not_found`, `not_a_number`, `header_unreadable`.

Logs contain widget id, code, status and duration only.

## Source status

`GET …/dashboards/{id}/widgets/{wid}/source-status/`, owner and editors: `error_code`, `http_status`, `excerpt`, `failed_at`, `last_success_at`. Viewers see only `status: "stale"` in the result.

## Image rendering in `apps/live`

`POST {LIVE_URL}render-widget`, requires `live-server-secret-key`. Internal use only.

- Body: the widget's `type`, `title`, `unit`, `status` and computed figures, `width` up to 1,600 and `height` up to 1,200. Validated with Zod; no URLs or markup accepted.
- Returns `image/png`, light mode, at 2× scale.
- `400` invalid body, `401` wrong or missing key, `500` rendering failed.
