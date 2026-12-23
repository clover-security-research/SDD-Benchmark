# HR Event and Callback Contract

## Inbound event

The connector accepts JSON via POST to `/apps/offboarding/events/{connectorId}`. Requests are limited to the configured body-size bound and parsed as UTF-8 JSON. The event identifier is unique per connector.

Example body:

    {
      "eventId": "hr-evt-2026-000123",
      "type": "create",
      "leaverEmail": "person@example.org",
      "successorEmail": "successor@example.org",
      "lastWorkingDay": "2026-12-31",
      "cutoffTime": "18:00",
      "callbackUrl": "https://hr.example.org/nextcloud/events"
    }

`type` is `create`, `update`, or `cancel`. Email matching uses primary email addresses and succeeds only when each address resolves to exactly one account. Missing or ambiguous matches are recorded as unmatched and do not mutate a plan. Create/update events use the same plan validation, one-open-plan rule, timing, permissions, and cutoff behavior as manual requests. Cancel events are rejected after cutoff begins.

## Signature and connector lifecycle

Live connectors require both headers:

- `X-Nextcloud-Offboarding-Timestamp`: Unix timestamp in seconds.
- `X-Nextcloud-Offboarding-Signature`: `sha256=` followed by the lowercase hexadecimal HMAC-SHA256 digest.

The signed message is the exact timestamp string, a period, then the exact raw request-body bytes. The receiver uses the connector secret, constant-time comparison, and an injected clock; timestamps more than five minutes from server time are rejected. Setup connectors accept unsigned requests for mapping tests. A valid, recent signed request atomically switches a setup connector to live. All subsequent requests require signatures. Paused/deleted connectors reject new events. Secret rotation does not change lifecycle state.

The first accepted event with a new event ID and its plan mutation commit in one database transaction. Repeated IDs return an acknowledgement identifying the original event outcome and do not repeat effects. Signature/lifecycle failures do not alter plans.

## Acknowledgement

An accepted request returns HTTP 202 with JSON fields `eventId`, `status`, and `message`. Status is `applied`, `unmatched`, `duplicate`, or `rejected`. Acknowledgements do not include user data beyond the matched/unmatched status. Duplicate deliveries identify the original event and do not schedule a second callback.

## Outbound callback

For each status change to an HR-created plan, send a JSON callback containing `eventId`, `planId`, `status`, `step`, and a safe `message`. The event-specific callback URL takes precedence over the connector default after passing the administrator-managed HTTPS host allowlist. Callback requests are queued after plan transaction commit. Failed deliveries retry with increasing delay for up to 24 hours.

The latest callback attempt records attempt time, HTTP status, delivery state, and at most the first 2 KiB of response text. Callback logs and API responses must not expose connector secrets. Redirects are disabled, response size and request time are bounded, and outbound host validation is applied at delivery time as well as event acceptance.

## Status polling and log

An authenticated HR operator can query an event by connector ID and event ID using the same timestamp/signature scheme as inbound requests. The response includes processing outcome, linked plan ID if any, latest callback time/status, and the capped response excerpt. Connector administration can inspect at most the most recent 500 events with their processing and latest callback states.
