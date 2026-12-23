# HR Connector API Contract

Version 1 endpoints are app OCS routes under `/ocs/v2.php/apps/offboarding/api/v1`. Unless stated otherwise, responses use the standard OCS v2 envelope and JSON content type. Authentication and connector scope are enforced by the signed API controller and service, not by UI checks.

## Authentication

For every request to a live connector, including polling:

- `X-Offboarding-Timestamp`: Unix timestamp in seconds.
- `X-Offboarding-Signature`: `sha256=<hex HMAC>`.
- Signature input: the exact timestamp header value, a newline, the uppercase HTTP method, a newline, the exact request path and query string, a newline, and the exact request body bytes. For an empty GET body, the body portion is empty.
- HMAC: HMAC-SHA256 using the connector secret; compare signatures in constant time.
- Reject timestamps more than five minutes from the instance's current time.

A connector in `setup` accepts an unsigned delivery to support mapping tests. Its first request with a valid signature transitions it to `live`. A paused or deleted connector rejects events and polls. Never include the secret or signature input in responses, audit details, or logs.

## Event payload

```json
{
  "eventId": "termination-12345",
  "eventType": "termination.created",
  "employee": { "primaryEmail": "alex@example.org" },
  "successor": { "primaryEmail": "sam@example.org" },
  "lastWorkingDay": "2027-02-28",
  "cutoffTime": "18:00",
  "callbackUrl": "https://hr.example.org/nextcloud/events/termination-12345"
}
```

`eventId` is non-empty and unique per connector. `eventType` is `termination.created`, `termination.updated`, or `termination.cancelled`. The employee primary email is required. Successor primary email and date/time are required for create and update events and omitted for cancellation. The connector's custom/product mapping maps source fields to this canonical shape. Emails must match exactly one account by primary email. The cutoff time is interpreted in the instance timezone; omission uses the configured default. `callbackUrl` is optional and overrides the connector default.

## Endpoints

### Submit event

`POST /ocs/v2.php/apps/offboarding/api/v1/connectors/{connectorId}/events`

Headers: `Content-Type: application/json`, `OCS-APIRequest: true`, and signature headers above, except the unsigned setup exception.

Responses:

- `202 Accepted`: event recorded. The `data` object contains `eventId`, `processingStatus`, and `message`. Matching and plan updates may complete asynchronously.
- `200 OK`: the same event ID and payload digest were already accepted; return the existing event status without applying it again.
- `409 Conflict`: the event ID was previously used with different content. Record `review_required`; do not apply the new content.
- `400 Bad Request`: malformed event or invalid field mapping.
- `401 Unauthorized`: invalid/missing signature for a live connector or invalid timestamp.
- `403 Forbidden`: connector paused or not permitted to process.
- `404 Not Found`: connector does not exist or is deleted.

An unmatched/ambiguous user is accepted and recorded as `unmatched` in the connector delivery log; it does not create/update a plan. The status is available through polling.

### Poll event result

`GET /ocs/v2.php/apps/offboarding/api/v1/connectors/{connectorId}/events/{eventId}`

Send `OCS-APIRequest: true` and authenticate using the same connector signature headers. The response `data` object contains:

```json
{
  "eventId": "termination-12345",
  "planId": 321,
  "processingStatus": "applied",
  "planStatus": "scheduled",
  "step": null,
  "message": "Plan created",
  "lastCallbackAttempt": {
    "attemptedAt": "2027-02-01T10:05:00Z",
    "status": "failed",
    "httpStatus": 503,
    "responseExcerpt": "temporarily unavailable"
  }
}
```

`planId`, `step`, and callback metadata are nullable. `responseExcerpt` is limited to the first 2 KiB and sanitized. Unknown event IDs return `404`.

### Delivery log and connector administration

The authenticated offboarding-admin OCS API exposes connector create/read/update/pause/resume/delete/rotate operations and `GET /connectors/{connectorId}/deliveries?limit=...&before=...`. Results are newest-first and capped to the 500 most recent events per connector. Secret creation returns plaintext once; all later reads return only whether a secret is configured and its version. Rotation replaces the secret atomically and preserves live state.

### Callback

For each status change on an HR-created plan, send an HTTPS `POST` to the event-specific callback URL, or the connector default when no event URL is present. The JSON body is:

```json
{
  "eventId": "termination-12345",
  "planId": 321,
  "status": "failed",
  "step": "transfer_files",
  "message": "The transfer step failed; administrator retry is available",
  "occurredAt": "2027-02-28T18:00:00Z"
}
```

Treat any 2xx response as success. Persist status code and a sanitized response excerpt capped at 2 KiB. Retry failures after 1, 5, 15, and 60 minutes, then hourly until 24 hours after the first attempt. Connector polling remains available after callback retries expire.

## Security and data handling

- Resolve leaver and successor by unique primary email only; never use display-name or partial-email fallback.
- Reject duplicate event identifiers with changed payload digest for review without applying them.
- Restrict callback URLs to allowed schemes and non-private destinations, validate redirects/DNS results, and use the platform HTTP client and certificate bundle.
- Do not log signatures, secrets, full email addresses, or complete callback response bodies. The delivery log returns only the minimal sanitized payload needed for administrator review.
- Apply the normal offboarding permission rules to resulting plans. An HR connector does not bypass enabled-successor, cutoff immutability, or one-open-plan-per-leaver invariants.
