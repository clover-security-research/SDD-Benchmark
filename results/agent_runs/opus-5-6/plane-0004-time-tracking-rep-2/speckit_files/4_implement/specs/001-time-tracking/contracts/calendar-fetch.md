# Contract: Calendar fetch

Behaviour of `plane/utils/time_tracking/calendar_fetch.py`. See [research.md](../research.md#r12-calendar-fetching).

## Operator settings (environment)

| Variable | Default | Effect |
|---|---|---|
| `CALENDAR_ALLOWED_PRIVATE_NETWORKS` | empty | CIDR list. Ignored unless the instance is self-managed |
| `CALENDAR_FEED_CA_BUNDLE` | empty | CA file for permitted private servers |

Both are added to `apps/api/.env.example` and the `deployments/` variable files and READMEs.

## Address decision

Made for the address actually connected to, on the first request and on each of at most 5 redirects.

| Resolved address | Operator range | On workspace list | Result |
|---|---|---|---|
| Loopback, link-local, metadata, multicast, unspecified | any | any | Refused |
| Public | – | – | Allowed |
| Private | no | any | Refused |
| Private | yes | no | Refused |
| Private | yes | yes | Allowed; body never stored |

Any refused address among a name's results refuses the request. Scheme must be `http`, `https` or `webcal` (sent as `https`).

## Limits

20 s in total across all hops and the body; 5 MB after decompression; 20,000 events; 1,000 occurrences kept.

## Outcomes

| Code | Shown to the owner | Excerpt (public hops only) |
|---|---|---|
| `ok` | Last sync time | – |
| `address_not_allowed` | "Address not allowed" (also when the name does not resolve) | No |
| `connection_failed`, `tls_failed`, `timeout` | Plain message | No |
| `http_error` | HTTP status | Yes |
| `too_many_redirects`, `too_large`, `too_many_events` | Plain message | No |
| `not_a_calendar` | `response_kind` | Yes |
| `reconnect_required` | Stored address cannot be decrypted | No |

The address, its path and its query must not appear in any log line, exception, task argument, API response, audit row or excerpt.
