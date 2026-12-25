# Outgoing Webhook Contract: Data Rooms

**Date**: 2026-12-24 | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) (R-13)

Describes what a deal CRM or any JSON-accepting receiver gets from a room. Covers FR-037 to FR-041.

## Request

- Method: `POST`
- URL: the room's webhook URL (`http` or `https`, saved after validation).
- Redirects: not followed. A `3xx` response is recorded as a failed attempt.
- Timeout: 10 seconds for the test event; the same value for live deliveries.
- `Content-Type: application/json`
- `User-Agent: Nextcloud-DataRooms` (generic, no instance or user details).

### Headers

| Header | Value |
|---|---|
| `X-DataRooms-Event` | Event type, for example `visitor.signed_in` |
| `X-DataRooms-Delivery` | UUID of the event. Same value on every retry (receivers use it to de-duplicate) |
| `X-DataRooms-Timestamp` | Unix seconds when this attempt was signed. Each retry is signed again with a new timestamp |
| `X-DataRooms-Signature` | `sha256=` followed by lowercase hex of `HMAC-SHA256(secret, timestamp + "." + rawBody)` |

When no secret is configured, `X-DataRooms-Signature` is omitted. The admin UI shows that the receiver cannot verify signatures.

### Verifying the signature (receiver)

1. Read the raw body as bytes; do not re-serialise the JSON.
2. Compute `HMAC-SHA256(secret, X-DataRooms-Timestamp + "." + rawBody)` and encode as lowercase hex.
3. Compare with the value after `sha256=` in constant time.
4. Reject if the timestamp is more than 5 minutes from the receiver's clock (replay protection). Each attempt has its own timestamp, so retries pass this check. Receivers should use `X-DataRooms-Delivery` to ignore a delivery they already processed.

## Events

The five events in FR-038 and the test event used by the admin.

| `event` | Sent when |
|---|---|
| `visitor.signed_in` | A visitor completes code sign-in |
| `nda.accepted` | A visitor accepts the current NDA version. Accepting it again sends nothing |
| `document.viewed` | A visitor starts a view of a document. Page requests that continue the view within 1,800 seconds of the previous request do not send another event |
| `document.downloaded` | A visitor downloads a document (refused downloads are not sent) |
| `room.closed` | The room closes (manually or at the deadline) |
| `test` | The admin sends a test event (not one of the five; for setup only) |

## Envelope

Every event has the same envelope. Fields that do not apply to an event are `null`.

```json
{
  "id": "5f0b8a6e-2c1d-4f4e-9a1b-7d3c2e8f9a10",
  "event": "document.viewed",
  "time": "2026-12-24T10:15:30Z",
  "room": { "id": 12, "name": "Project Northwind" },
  "group": { "id": 4, "name": "Northwind Capital" },
  "visitor": { "email": "analyst@example.com" },
  "document": { "index": "4.2.7", "name": "Q3 accounts.pdf" },
  "details": { "page": 14, "durationSeconds": 180 }
}
```

- `id`: UUID, equal to `X-DataRooms-Delivery`.
- `time`: UTC, ISO 8601 with `Z`. The deadline shown to visitors is labelled with its own time zone (spec Assumptions), but event times are UTC.
- `group`: the group at the time of the event.
- `visitor`: `null` for `room.closed`.
- `document`: `null` for events without a document. `index` is the room index number (FR-030).
- `details`: event-specific. `document.viewed` has `page` and `durationSeconds`. `nda.accepted` has `ndaVersion`, the room's NDA version at acceptance. `room.closed` has `closedBy` (`deadline` or the admin's uid).
- The body is built and stored when the event is queued, so every retry sends the same bytes.

Field values are the stored values, not translations. The `name` of the document is included so receivers can show it. Receivers should not treat it as a stable key; `document.index` and the `id` are stable for a room's current order.

## Test event

```json
{
  "id": "9c1e4b7a-3f2d-4e8a-b6c5-1d0f7a2e9b84",
  "event": "test",
  "time": "2026-12-24T10:00:00Z",
  "room": { "id": 12, "name": "Project Northwind" },
  "group": null,
  "visitor": null,
  "document": null,
  "details": {}
}
```

Each test event has a new random UUID, because receivers de-duplicate on the `id`. The admin sees the HTTP status code and the first 1,024 characters of the response body (FR-040), or the error when no response arrives. The test must finish within 15 seconds in total (SC-008).

## Retries and final failure

Attempts are due at fixed times measured from the event.

| Attempt | Due |
|---|---|
| 1 | At the event (0 minutes) |
| 2 | 5 minutes after the event |
| 3 | 10 minutes after the event |
| 4 | 15 minutes after the event |

Background jobs run on cron, so an attempt can run after its due time but not before it. All four attempts are due within 15 minutes of the event, inside the 30-minute window of FR-039.

A retry is sent to the webhook's current URL and secret. A change between attempts therefore applies to the remaining attempts. The payload and event `id` do not change.

After attempt 4 fails, the delivery is marked `failed`. Room admins see the event, the last HTTP status and the last error (FR-039). A `2xx` response on any attempt marks the delivery `delivered`.

## Egress rules (security)

Applied before every send, including the test event (research R-13 and R-13a). The policy is app code. Core's remote host validator is not used for these requests, because it treats private ranges as local.

- Allowed: `http` and `https` URLs, including private network addresses (RFC 1918 and unique-local ranges), which the PRD requires for on-premises design partners.
- Refused: loopback (`127.0.0.0/8`, `::1`), link-local (`169.254.0.0/16`, `fe80::/10`, including cloud metadata addresses), the unspecified address (`0.0.0.0/8`, `::`), and the rest of `::/8`. IPv4-mapped and NAT64 IPv6 addresses are checked as the IPv4 address they carry.
- Refused: the instance's own hosts. These are the host of `overwrite.cli.url` and each `trusted_domains` entry. A `*.domain` entry refuses every host below it. An IP entry also refuses a name that resolves to that address.
- Refused: a name with no A or AAAA record, and a name that cannot be converted for lookup.
- Resolution: the host is resolved once and every address is checked. The request connects only to the checked addresses (`CURLOPT_RESOLVE`), while the Host header and TLS name stay the URL's host. An IP-literal URL is checked as given.
- Redirects are not followed.
- Pinning limits: a configured HTTP proxy resolves the host itself, so the pinning does not apply when a proxy is used. A CNAME is followed for A records only.
- The secret is never returned by the API after saving, and never written to logs or to `last_response_excerpt`. The stored excerpt is at most 1,024 characters.

The security review must confirm this list before general availability (spec Assumptions). The review inputs are in [../security-review-inputs.md](../security-review-inputs.md).
