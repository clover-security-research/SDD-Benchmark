# Contract: Webhooks

## Additive field on existing payloads

`BOOKING_CREATED` and `BOOKING_RESCHEDULED` payloads gain one optional field. No existing field is renamed, removed or changed. The field is absent when the feature is off and an empty array when the booking has no ready files.

```json
"attachments": [
  {
    "number": "F-1042",
    "name": "resume.pdf",
    "size": 482113,
    "contentType": "application/pdf",
    "url": "https://<instance>/api/booking-attachments/files/1042?token=<signed>"
  }
]
```

- `contentType` is the type declared by the uploader or remote server, for information; the retrieval response's own headers follow the file's extension.
- Only `READY` files are listed.
- `url` returns the file's bytes to whoever presents it until the token expires (7 days) or the file is removed. The token is an HMAC over the booking id, the attachment id and the expiry; it cannot be derived from the booking `uid` or a seat link, and it grants read access to that one file only.
- `attachments` is also available as a variable in custom payload templates.

## New trigger: `BOOKING_ATTACHMENTS_CHANGED`

Fires when a file on a booking is added, replaced, removed or reused, and when a link import finishes or fails. Subscribable wherever booking triggers are (user, team and event-type webhooks); listed in the webhook form with a translated label.

```json
{
  "triggerEvent": "BOOKING_ATTACHMENTS_CHANGED",
  "createdAt": "2027-02-09T10:00:00.000Z",
  "payload": {
    "bookingUid": "…",
    "eventTypeId": 123,
    "change": "ADDED | REPLACED | REMOVED | REUSED | IMPORTED | IMPORT_FAILED",
    "changedNumber": "F-1042",
    "attachments": [ /* current list, same shape as above */ ]
  }
}
```

Delivery, signing with the subscriber secret, retries and scheduling use the existing webhook infrastructure unchanged. An import failure carries no remote detail.
