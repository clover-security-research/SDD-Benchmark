# Contract: Attachments question

## Question definition

An entry in `EventType.bookingFields`:

```json
{
  "name": "resume",
  "type": "attachments",
  "label": "Your resume",
  "required": true,
  "maxFiles": 3,
  "allowLinks": true
}
```

- `maxFiles` is 1 to 5, default 3. `allowLinks` defaults to true.
- An event type can have one Attachments question. Limits apply per booking or seat, so a second one would be ambiguous.
- Offered only in the event type booking form builder, and only when the feature is on. Not available in Routing Forms.
- Cannot be prefilled from the page address.

## Submitted answer

```json
{ "responses": { "resume": { "files": ["<staged id>"], "links": ["https://drive.google.com/…"] } } }
```

- `files.length + links.length` must not exceed `maxFiles`, counting files carried over on reschedule.
- A required question needs at least one entry or carried-over file. Hosts rescheduling are exempt.
- Links must be absolute `http` or `https` addresses without embedded credentials, up to 2,048 characters.
- The server removes the answer before saving or sending any response data.
- With the feature off, the question is not shown, not required, and any submitted answer is ignored.

## Booking errors

Existing error handling is used, and the form keeps its other answers.

| Error | Shown on the question |
|---|---|
| Missing required answer | Ask for a file or link |
| Too many entries | State the maximum |
| Upload expired, used, or for another event type | Ask to attach again |
| Links not allowed | State that links are off |

A booking that fails for another reason, such as a taken slot, leaves uploads usable.

## Interface behaviour

- Upload starts on selection, with progress, cancel and per-file errors. Confirm waits for uploads in progress.
- Selecting, removing, cancelling and entering links work by keyboard. Progress and errors are announced to screen readers.
- All text uses keys in `packages/i18n/locales/en/common.json`.
