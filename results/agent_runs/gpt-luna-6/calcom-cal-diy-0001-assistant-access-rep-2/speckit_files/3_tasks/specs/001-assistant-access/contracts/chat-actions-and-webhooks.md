# Assistant Chat Actions and Webhook Contract

## Outbound notification request

The notification service sends one provider-shaped POST for each selected booking event. It checks the delegation and preferences immediately before sending, then builds its payload from an explicit allowlist.

### Common notification data

```json
{
  "event": "request.created",
  "principal": { "name": "Principal Name" },
  "eventType": "Consultation",
  "start": "2027-02-15T09:30:00-05:00",
  "end": "2027-02-15T10:00:00-05:00",
  "timeZone": "America/New_York",
  "attendee": { "name": "Attendee Name", "email": "attendee@example.test" },
  "notificationAnswers": [{ "question": "Reason for visit", "answer": "Follow-up" }],
  "actions": {
    "accept": "https://cal.example.test/api/assistant-access/actions/<opaque-token>",
    "decline": "https://cal.example.test/api/assistant-access/actions/<opaque-token>",
    "reschedule": "https://cal.example.test/booking/<existing-management-link>",
    "cancel": "https://cal.example.test/booking/<existing-management-link>"
  }
}
```

The JSON above illustrates the common information contract; the Discord adapter maps it to Discord embed/component fields and the generic JSON adapter sends the common object. Only question answers specifically marked for notification display may appear. Do not include event description, private calendar event metadata, internal notes, credentials, or unmarked answers. On events that do not need confirmation, omit Accept and Decline actions.

Use event values `request.created`, `booking.canceled`, and `booking.rescheduled`. Dates include the principal's timezone offset and include the IANA timezone name separately. `principal` includes only name/display identity, not email unless product copy later requires it.

## Webhook configuration and sample send

- Provider values: `DISCORD` and `GENERIC_JSON`.
- URL must be HTTP or HTTPS. Internal service destinations are supported as required by FR-022; cloud metadata endpoints are always rejected.
- Validate on save and again at each send. Resolve DNS at send time, apply the hosting-mode private-address policy, and validate every redirect destination before following it. Limit redirects, connection/overall time, and bytes read. Do not forward authorization headers or secrets across redirects.
- A sample send uses synthetic data only. Return the HTTP status, success indicator, and a bounded response excerpt. Redact secrets and do not make delivery failures change booking state.
- Failure of one assistant's delivery must not prevent other notification recipients or booking work from proceeding.

## Sign-in-free Accept and Decline

1. A message contains separate opaque action capabilities for Accept and Decline. Each token is high entropy, bound to one delegation, one booking, one action, expiry, and single use; only a keyed digest is stored.
2. Opening the link with `GET /api/assistant-access/actions/{token}` renders a minimal action page and does not mutate booking state.
3. The page submits `POST /api/assistant-access/actions/{token}` with no action data beyond optional decline reason. The action encoded in the token cannot be changed by the client.
4. Before action, the service confirms that the capability is unexpired and unused, the delegation and both accounts remain eligible, and the booking still requires the requested action. It then invokes the existing booking action service and consumes the token atomically.
5. A repeated, expired, revoked, or no-longer-eligible request returns a generic unavailable result without revealing attendee or principal details.

The explicit confirmation page protects against link preview scanners that fetch GET URLs. The recipient does not need a Cal.diy account or session; the message's action link is the scoped authority.

## Daily digest

When enabled, send at 07:00 using the assistant's current account timezone. Include only active delegations with `dailyDigestEnabled`, re-read preferences and active state at execution, and group the assistant's eligible booking events across served principals. Apply the same payload allowlist and private-calendar rules as individual notifications. Delivery is idempotent for assistant, local date, and event set.
