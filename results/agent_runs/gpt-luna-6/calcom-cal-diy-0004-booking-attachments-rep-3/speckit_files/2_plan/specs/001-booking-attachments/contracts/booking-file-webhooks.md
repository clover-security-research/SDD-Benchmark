# Booking File Notification Contract

Extend the existing booking-created and booking-rescheduled webhook payloads and add an attachment-changed event using the repository's current versioned booking webhook envelope.

## File item

Each file item contains:

```json
{
  "number": "F-123",
  "name": "resume.pdf",
  "size": 12345,
  "contentType": "application/pdf",
  "status": "ready",
  "url": "https://<application-origin>/api/booking-files/<opaque-id>/content?bookingUid=<booking-capability>"
}
```

`url` is the attendee-accessible application link, not a storage URL. It requires possession of the booking capability and remains subject to file retention. Failed/in-progress file entries have no downloadable URL until ready; include a status and a safe failure summary when available.

## Event behavior

- Booking-created notifications include current attendee files and copied event resources.
- Booking-rescheduled notifications repeat the booking's current file list.
- Attachment-changed notifications include the current file list and a change action/target identifying the affected file by its display number.
- Deliver notifications through existing webhook versioning and retry mechanisms. Do not include raw source URLs, object keys, bytes, storage credentials, or admin-only data.
- Calendar event descriptions contain file numbers and names only. Calendar and conferencing integrations never receive file bytes or direct links.
- Booking email renders number, name, size and attendee-accessible open link for ready files; first booking email includes resources. Reschedule messages repeat current files.
