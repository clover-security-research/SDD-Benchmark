# Contract: Webhooks, emails and calendars

## Webhooks

`BOOKING_CREATED`, `BOOKING_RESCHEDULED` and `BOOKING_ATTACHMENTS_CHANGED` payloads include:

```json
{
  "attachments": [
    {
      "number": "F-1042",
      "name": "resume.pdf",
      "size": 48211,
      "contentType": "application/pdf",
      "url": "https://<host>/api/booking-files/F-1042?booking=<uid>"
    }
  ]
}
```

| Rule | Detail |
|---|---|
| Included | Files that are `READY`. Resources only once released |
| `contentType` | From the extension, not the uploader |
| Seated: attendee files | `url` carries that file's own seat |
| Seated: resources | `url` carries the seat that triggered the event if confirmed, otherwise any confirmed seat |
| Instance-wide webhooks (`platform = true`) | No `attachments` key |
| All other triggers | No `attachments` key |
| Custom templates | `attachments` is available as a variable |
| Zapier | Its fixed payload is unchanged |

`BOOKING_ATTACHMENTS_CHANGED` uses the usual booking payload with the full current list. It fires after commit when files are added, replaced, removed or reused, or an import finishes (success or failure). Files submitted with the booking are covered by `BOOKING_CREATED`; their imports fire the new trigger. Retention expiry doesn't fire it. It isn't sent to instance-wide webhooks, as it would carry no useful content.

A `url` gives the same access as the attendee's own link, including changes before the start time. The webhook settings page says so.

## Emails

| Recipient | Files listed | Link |
|---|---|---|
| Host | All, including who sent each on seated events | No credential; host signs in |
| Attendee or guest, non-seated | All attendee files, plus released resources | Booking link |
| Seat holder | Own files, plus resources if that seat is confirmed | Own seat link |

- Each line shows number, name, size and Open. Pending links show the host name and "still being fetched"; failed ones show "Couldn't fetch".
- Applies to request, confirmation, reschedule, seat, payment-confirmed and reassigned-host emails.
- With pending links, emails wait until imports finish or 90 seconds after booking.
- New email: the one-time reuse code. It names no files.

## Calendar descriptions

`F-1042 resume.pdf`, one per line, no links.

| Event | Lists |
|---|---|
| Non-seated | Ready attendee files, plus resources once released |
| Seated | Resources only, and only if every active seat is confirmed |

The description is refreshed without calendar invitations being re-sent by cal.diy when files change or a payment completes.

## Never included anywhere

Staged references, pasted links, remote server text, other seats' files in anything an attendee receives, and resource uploader email when the event type hides the organizer's email.
