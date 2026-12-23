# HR Webhook Contract: Offboarding

## Inbound Event

`POST /apps/offboarding/hr/{connectorId}/events`

The endpoint accepts `application/json` with a bounded request body. Connector ID is a lookup key, not a credential. The raw body is authenticated before JSON parsing for live connectors.

### Canonical Event Body

```json
{
  "event_id": "hr-evt-20481",
  "event_type": "departure_created",
  "occurred_at": "2026-12-22T15:45:00Z",
  "leaver_email": "alex@example.org",
  "successor_email": "sam@example.org",
  "last_working_day": "2027-01-15",
  "cutoff_time": "18:00",
  "callback_url": "https://hr.example.org/nextcloud/status"
}
```

`event_type` is one of `departure_created`, `departure_updated`, or `departure_cancelled`. A cancellation must include `leaver_email` so the connector can resolve exactly one open HR-created plan; it does not need a successor. `cutoff_time` and `callback_url` are optional; omitted values use instance configuration and connector default callback respectively. Email values resolve against primary email and must match exactly one account as required by the event. The successor must be enabled and differ from the leaver. Product-specific field names are mapped by the administrator to this canonical shape.

### Signature

Live connector requests carry:

- `X-Offboarding-Timestamp`: Unix seconds in decimal form.
- `X-Offboarding-Signature`: `sha256=` followed by a lowercase hexadecimal HMAC-SHA256 digest.

Compute the digest over the UTF-8 bytes of `timestamp + "\n" + raw request body`, keyed by the connector secret. Verify the signature-header timestamp is within 300 seconds of server time and compare the digest in constant time. `occurred_at` is the HR event's business time and is not used as the replay-window timestamp. Reject absent, malformed, invalid, or expired signatures. Do not normalize JSON or re-serialize the body before verification.

Unsigned setup-connector submissions are accepted only as previews: validate and persist the event receipt/match result and return it without creating/updating/cancelling a plan or queueing cutoff. The first valid signed event transitions setup to live and is processed normally. Paused/deleted connectors do not process events.

### Inbound Results

Return `202 Accepted` after the receipt and processing result are durably stored. Return the same event result for a repeated `(connectorId, event_id)` without applying the action again. A valid signed delivery may promote a matching unsigned `preview` receipt once; all other duplicate deliveries return the original result. Responses contain an event receipt ID and state (`preview`, `received`, `unmatched`, `applied`, or `rejected`), plus a plan status only when a plan was safely matched and applied. Invalid authentication returns `401`; schema failures return `400`; unknown/paused/deleted connectors return a generic unavailable response without disclosing connector existence to unauthenticated clients.

## Status Polling

`POST /apps/offboarding/hr/{connectorId}/events/status` accepts `{"event_id":"hr-evt-20481"}` and returns the current receipt state, related plan status, current cutoff step where applicable, and latest callback attempt result. Poll requests use the same timestamp and HMAC headers computed over the exact raw JSON request body. They must be authorized against the connector and cannot retrieve a different connector's events.

## Outbound Status Callback

POST the following JSON to the event-specific callback URL when supplied, otherwise the connector's configured default:

```json
{
  "event_id": "hr-evt-20481",
  "callback_event_id": "status-uuid",
  "plan_id": "plan-uuid",
  "status": "failed",
  "step": "transfer_files",
  "message": "The file transfer needs an administrator retry."
}
```

Create a distinct `callback_event_id` for each plan status change and each durable callback delivery record. Sign outbound callbacks with the same timestamped HMAC format using the connector secret. Include `X-Offboarding-Timestamp`, `X-Offboarding-Signature`, `X-Offboarding-Event-Id` (the inbound event ID), and `X-Offboarding-Callback-Id`. HR receivers should deduplicate by callback ID and may poll when callbacks fail. Retry transient callback errors with increasing delays for up to 24 hours; persist every attempt and its sanitized result. Require HTTPS and enforce configured callback egress/host restrictions before sending.
