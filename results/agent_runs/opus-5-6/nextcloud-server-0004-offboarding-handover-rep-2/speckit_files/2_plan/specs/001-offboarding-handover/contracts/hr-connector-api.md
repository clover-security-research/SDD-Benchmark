# Contract: HR connector

For HR systems. No Nextcloud account is used; the signature is the only authentication.

## Signature

| Header | Value |
|---|---|
| `X-Nextcloud-HR-Timestamp` | Unix time in seconds |
| `X-Nextcloud-HR-Signature` | `sha256=` + lower-case hex HMAC-SHA256 |

| Request | Signed text |
|---|---|
| Send event | `<timestamp>.<exact request body>` |
| Poll | `<timestamp>.GET.<connectorId>.<eventId>` |

The timestamp may differ from the server's time by at most 300 seconds. `OCS-APIRequest: true` is not required.

## Send an event

`POST /ocs/v2.php/apps/offboarding/api/v1/hr/{connectorId}/events`

```json
{
  "eventId": "evt-2027-000123",
  "type": "leaver.created",
  "employee": {"email": "ben@example.org"},
  "lastDay": "2027-02-15",
  "successor": {"email": "ana@example.org"},
  "callbackUrl": "https://hr.example.org/hooks/nextcloud"
}
```

This is the standard form after mapping; a connector's field mapping translates other layouts.

| Field | created | updated | cancelled |
|---|---|---|---|
| `eventId`, `type`, `employee` | required | required | required |
| `lastDay`, `successor` | required | at least one | ignored |
| `callbackUrl` | optional | optional | optional |

A person is `{ "uid": "..." }` or `{ "email": "..." }`. `uid` wins.

| Status | Meaning |
|---|---|
| `202` | Accepted: `{"eventId", "status", "planId"}`; `planId` is null until known |
| `200` | This event ID was already accepted; same body, nothing changed |
| `400` | Correctly signed but malformed: `code`, `field` |
| `401` | Unknown connector, or missing, wrong or expired signature; identical in all cases, also during sample capture |
| `413` | Body over 64 KiB |
| `429` | Too many requests; `Retry-After` is set |
| `503` | Correctly signed, but the connector is paused |

A missing successor in a `leaver.created` event is not malformed. It is accepted with status `held` and shown to admins.

## Poll

`GET /ocs/v2.php/apps/offboarding/api/v1/hr/{connectorId}/events/{eventId}`

```json
{
  "eventId": "evt-2027-000123",
  "eventStatus": "processed",
  "planId": 12,
  "status": "executing",
  "step": "transfer_files",
  "message": "The handover is running.",
  "lastDelivery": {"at": 1802710860, "httpStatus": 500, "response": "...", "state": "failed"}
}
```

`404` for an event the connector never sent, only after a valid signature. `lastDelivery` is null before the first attempt.

## Callback sent by Nextcloud

`POST` to the event's callback address, or the connector's default.

```json
{
  "eventId": "evt-2027-000123",
  "planId": 12,
  "status": "completed",
  "step": null,
  "message": "The handover is complete."
}
```

- Sent on each change of plan status, for the event that last affected the plan.
- `message` is one of a fixed set of texts. It never has file, folder, share or group names or technical errors.
- Any `2xx` is success. Otherwise retried after 1, 5, 15 and 60 minutes, then hourly, for 24 hours in total. Times are rounded up to the next background run.
- HTTPS with a valid certificate only. Redirects: at most 3, each to an approved destination. `307` and `308` repeat the POST; other redirects count as failure.
- An unapproved address is recorded as blocked and not contacted.
