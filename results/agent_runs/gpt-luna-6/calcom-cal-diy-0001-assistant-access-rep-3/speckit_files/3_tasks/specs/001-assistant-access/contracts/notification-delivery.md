# Notification Delivery Contract

## Event message

Assistant notifications use a normalized internal payload before provider-specific formatting:

```json
{
  "event": "booking.requested | booking.cancelled | booking.rescheduled | assistant.digest",
  "principal": { "id": "opaque-user-id", "name": "display name" },
  "booking": {
    "uid": "opaque-booking-reference",
    "eventName": "event name",
    "startTime": "ISO-8601 timestamp",
    "timeZone": "principal IANA time zone",
    "attendee": { "name": "attendee name", "email": "attendee email" },
    "notificationAnswers": []
  },
  "links": {
    "accept": "expiring single-use action URL, only for requests needing confirmation",
    "decline": "expiring single-use action URL, only for requests needing confirmation",
    "booking": "existing booking management URL"
  }
}
```

The actual external payload is adapted for the selected provider. It identifies the principal, booking, principal-local time, attendee, and only question answers that the booking configuration permits in notifications. It contains no unrelated booking responses, private calendar-event details, or server-side destination credentials.

## Delivery semantics

- Booking events and test messages are best-effort asynchronous deliveries. A delivery failure does not roll back a booking action or block inbox use.
- The test procedure returns `success` or `failure` plus a sanitized status/response summary. It must not include raw response bodies, request headers, or secrets.
- Digests are due at 07:00 in the assistant's current IANA time zone and are idempotent per delegation and assistant-local date. A changed time zone affects future due-time calculation.
- Before each event notification or digest send, the dispatcher checks current feature enablement, active delegation, recipient preferences, and valid destination configuration.
- Revoke, leave, account lock, or account deletion prevents later sends. Work already queued must re-check current state at dispatch time.
- Provider failures are recorded as bounded diagnostic categories and handled by the configured retry policy.

## Destination handling

Destinations and adapter secrets are encrypted at rest and never returned by list/read procedures. The application sends requests server-side through one delivery component. It must enforce the deployment's outbound network policy, use bounded timeouts and request sizes, and avoid following redirects to a different destination. Private/self-hosted endpoints are supported when permitted by the instance's explicit egress configuration. Delivery diagnostics must not expose sensitive response content or destination credentials.
