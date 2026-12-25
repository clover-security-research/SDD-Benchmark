# Contract: Webhooks, emails and calendars

## Webhooks

`BOOKING_CREATED`, `BOOKING_RESCHEDULED` and the new `BOOKING_ATTACHMENTS_CHANGED` carry `payload.attachments`. Signing is unchanged. The field is additive, and is an empty array when there are no files.

```json
{
  "triggerEvent": "BOOKING_ATTACHMENTS_CHANGED",
  "createdAt": "2027-02-10T09:30:00.000Z",
  "payload": {
    "uid": "bk_abc",
    "bookingId": 991,
    "eventTypeId": 12,
    "attachments": [
      {
        "number": "F-1042",
        "name": "resume.pdf",
        "size": 48211,
        "contentType": "application/pdf",
        "url": "https://cal.example.com/api/booking-files/F-1042?booking=bk_abc"
      }
    ]
  }
}
```

- `payload` otherwise matches the standard booking payload.
- Only `READY` files are listed. `contentType` is as declared by the sender and is untrusted.
- Links use `?booking=` for non-seated bookings and `?token=` for seated ones. A link works until the file is removed or expires.
- Seated payloads list all seats' files, because subscribers act for the host.
- `BOOKING_ATTACHMENTS_CHANGED` is sent once per completed change: added, replaced, removed, reused, imported, or resources delivered after the first notification. Failed imports, retention and moves on reschedule do not send it. Administrator deletion does.
- With the feature off, `attachments` is omitted and the new trigger does not fire.
- Custom payload templates may use the field. Zapier payloads include it.
- Stored or scheduled payloads must not be written to logs.

## Emails

| Recipient | Files listed | Link |
|---|---|---|
| Hosts | All files on the booking | `/api/booking-files/F-<n>`, needs a session |
| Non-seated attendee and guests | All files; resources once unlocked | `?booking=<uid>` |
| Seat attendee | Own files and unlocked resources | `?booking=<uid>&seat=<seat uid>` |

- Each entry shows number, name, size and an Open link. Importing files show "still being fetched"; failed ones show "Couldn't fetch". Neither has a link.
- Applies to request, confirmation, payment-confirmed and reschedule emails, in HTML and text.
- The one-time code email contains only the code and its expiry.
- Seat attendees' "view booking" link opens their own seat.
- Held emails follow [the jobs contract](./operations.md#jobs).

## Calendars

- Descriptions and ICS files list `F-<n>` and name only, without links.
- Entries shared between seats list resources only, and carry no seat identifier.
- Later changes refresh the entry once, best effort. A calendar failure never fails the file change.
- Zoom and Google Meet descriptions follow the same rule.
