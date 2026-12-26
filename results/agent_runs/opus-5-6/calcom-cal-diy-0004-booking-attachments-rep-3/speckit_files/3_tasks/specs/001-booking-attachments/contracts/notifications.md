# Contract: Emails, calendar events and webhooks

## Who sees what

| Channel | Files listed | Link |
|---|---|---|
| Attendee email, unseated | All attendee files; released resources | `/api/booking-files/{n}?key={booking uid}` |
| Attendee email, seated | Own seat's files; own released resources | `/api/booking-files/{n}?key={own seat reference}` |
| Host email | All files on the booking; released resources, once each | `/api/booking-files/{n}`, sign-in required |
| Calendar event and ICS, unseated | All files; released resources | None |
| Calendar event and ICS, seated | Resources released to **every** current seat, once each | None |
| Webhook, unseated | All stored files; released resources | `…?key={booking uid}&download=1` |
| Webhook, seated | The seat concerned only | `…?key={that seat's reference}&download=1` |

Webhook links use `download=1` so a subscriber always receives the file itself; opening an SVG would return the picture page.

## Emails

- A **Files** section with number, name, size and Open link, in scheduled, requested, rescheduled, seat, reassigned and organizer emails. It is left out when empty.
- An entry still importing reads "*name or domain* – being fetched"; a failed one reads "Couldn't fetch". Neither has a link. The domain is shown only to the person who pasted it.
- Unreleased resources are not mentioned.
- Names are escaped in HTML and have line breaks removed in plain text.

## Calendar

```text
Files:
F-1042 – resume.pdf
F-1043 – floor-plan.png
```

Left out when the event type hides calendar notes. Only stored files are listed.

## Webhooks

`BOOKING_CREATED` and `BOOKING_RESCHEDULED` gain one field, present (possibly empty) whenever the flag is on. No existing field changes.

```json
{
  "attachments": [
    {
      "number": 1042,
      "name": "resume.pdf",
      "size": 48213,
      "contentType": "application/pdf",
      "url": "https://cal.example.com/api/booking-files/1042?key=…&download=1"
    }
  ]
}
```

### New trigger `BOOKING_ATTACHMENTS_CHANGED`

```json
{
  "triggerEvent": "BOOKING_ATTACHMENTS_CHANGED",
  "createdAt": "2027-02-09T10:00:00.000Z",
  "payload": {
    "uid": "<booking uid>",
    "bookingId": 123,
    "eventTypeId": 45,
    "title": "Interview",
    "startTime": "…",
    "endTime": "…",
    "seatReferenceUid": null,
    "reason": "added",
    "attachments": []
  }
}
```

- `attachments` is the full current list for the scope, not a difference.
- `reason` is `added`, `replaced`, `removed`, `reused`, `imported`, `import_failed` or `released`.
- For a seated booking there is one notification per seat affected. Removing a grouped resource sends one per seat that could see it.
- Sent after the change commits, through the existing webhook sender, so signing and retries are unchanged. Not sent for retention deletions.
- The Zapier payload gains the same field. Custom templates can use `{{attachments}}`.
- Offered in the webhook form only when the flag is on; listed in the webhook documentation.
