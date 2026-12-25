# Contract: Webhooks, emails and calendar description

## Webhook payloads

All changes are additive to payload version `2021-10-20`; no existing field changes.

### File entry

```json
{
  "number": "F-1042",
  "name": "resume.pdf",
  "size": 183422,
  "contentType": "application/pdf",
  "status": "ready",
  "failureReason": null,
  "isResource": false,
  "url": "https://cal.example.com/api/attachments/files/1042?b=<bookingUid>"
}
```

| Field | Notes |
|-------|-------|
| `number` | `F-<n>`. |
| `name` | Normalised file name; `null` while a link is importing. |
| `size` | Bytes; `null` while importing or failed. |
| `contentType` | The type reported when the file arrived, restricted to a syntactically valid `type/subtype`; otherwise `application/octet-stream`. Descriptive only. |
| `status` | `ready`, `importing`, `failed`. |
| `failureReason` | One of the fixed codes in data-model.md, or `null`. |
| `url` | The single file route. Carries the booking uid only; never a seat uid. `null` unless `status` is `ready`. |

Never present: the pasted link, any text from a remote server, storage keys or credentials, uploader-supplied identity.

### `BOOKING_CREATED`, `BOOKING_RESCHEDULED`

`payload.attachments: FileEntry[]` — every file on the booking, as a host sees it. Empty array when there are none. On reschedule the entries have the same numbers as before, with `url` pointing at the new booking.

### `BOOKING_ATTACHMENTS_CHANGED` (new trigger)

Sent after a file is added, replaced, removed or reused, and when a link import finishes (either way). Not sent for retention deletions.

```json
{
  "triggerEvent": "BOOKING_ATTACHMENTS_CHANGED",
  "createdAt": "2027-02-09T10:00:00.000Z",
  "payload": {
    "bookingId": 123,
    "uid": "<bookingUid>",
    "eventTypeId": 45,
    "change": { "action": "added", "number": "F-1043" },
    "attachments": [ /* FileEntry[] — current list */ ]
  }
}
```

`change.action` is one of `added`, `replaced`, `removed`, `reused`, `imported`, `import_failed`. Subscribers are selected the same way as for other booking triggers on that event type. The trigger appears in the webhook form's event list with an i18n label.

## Emails

Confirmation and reschedule emails (attendee, organizer, team members, per-seat) gain a **Files** block after the booking questions.

| Recipient | Files listed |
|-----------|--------------|
| Organizer and hosts | All files on the booking, each with who added it. |
| Attendee, non-seated | All attendee-added files, plus resources when released. |
| Attendee, seated | That seat's files, plus resources when released. No other seat's files, names or emails. |

Each line: number, name, human-readable size, and an Open link. Attendee links are `…/api/attachments/files/<n>?b=<bookingUid>[&s=<seatReferenceUid>]`. Host links add `host=1`. Failed or still-importing link entries are listed as "Couldn't fetch" / "Still fetching" with no link. Emails that precede confirmation (request sent, awaiting payment) list no resources for attendees.

Timing: bookings with at least one pasted link send their confirmation emails when all imports finish or 90 seconds after creation, whichever is first. All other bookings are sent exactly as today.

## Calendar event description

A `Files` section appended by `getRichDescription`, one line per file: `F-1042 resume.pdf`. No sizes, links or uploader details. On seated bookings only released resources are listed. Written when the calendar event is created or rescheduled; not rewritten when files change afterwards.

## Text safety

File names in emails (HTML and plain text), calendar descriptions and the app are rendered as text: React escaping where available, otherwise the shared `toInertText` helper. Webhook payloads carry the normalised name as a JSON string.
