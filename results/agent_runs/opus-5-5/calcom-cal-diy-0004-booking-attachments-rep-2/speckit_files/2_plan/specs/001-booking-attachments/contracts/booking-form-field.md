# Contract: "Attachments" booking-form field

## Field definition (stored in `EventType.bookingFields`)

```json
{
  "name": "resume",
  "type": "attachments",
  "label": "Upload your resume",
  "required": true,
  "maxFiles": 3,
  "allowLinks": true,
  "editable": "user",
  "sources": [{ "label": "User", "id": "user", "type": "user" }]
}
```

| Key | Type | Default | Validation |
|---|---|---|---|
| `type` | `"attachments"` | — | New member of `fieldTypeEnum` (`packages/prisma/zod-utils.ts`) |
| `maxFiles` | int | 3 | 1–5 (FR-001). Lowering it later affects new additions only |
| `allowLinks` | boolean | true | When false, "Add from a link" is hidden and links are rejected server-side (US4-6) |
| `required`, `label`, `name`, `hidden` | existing | | Existing `baseFieldSchema` semantics |

These options are **not** supported for this type: `options`, `minLength`, `maxLength`, `price` and `variantsConfig`.

The type is offered in the form builder only when the `booking-attachments` flag is on. It is available for every event type kind (FR-001).

## Submitted value (`responses[name]` in `/api/book/event` and `/api/book/recurring-event`)

```json
{ "uploads": ["<uploadRef>", "<uploadRef>"], "links": ["https://drive.google.com/file/d/…/view"] }
```

Validated in `getBookingResponsesSchema` (both client and server):
- `uploads.length + links.length ≤ maxFiles`.
- `required` ⇒ the total is at least 1.
- `links` must be `[]` unless `allowLinks`.
- Each `uploadRef` matches `^[A-Za-z0-9_-]{43}$`.
- Each link is an absolute `http(s)` URL of at most 2048 characters with no credentials.

Server-side claim then enforces that each reference:
- exists;
- is unclaimed and unexpired;
- belongs to this `eventTypeId` and `fieldName` (research R4).

If any reference fails, booking creation fails with `ATTACHMENT_CLAIM_FAILED`. The error carries `{ fileName }` of the failing upload so the form can name it (edge case "same upload submitted twice").

**Reschedule submissions**: `uploads` and `links` must be empty, because files carry over (research R13).

## Persisted value

The attachments field is **omitted** from `Booking.responses` and from `BookingSeat.data.responses`. Renderers that iterate `bookingFields` skip `type === "attachments"`:
- `getLabelValueMapFromResponses`
- `bookings-single-view.tsx` responses block
- `getCalEventResponses`
- webhook `responses`

The attachment list is rendered from `BookingAttachment` instead.

## Booker UI behaviour (US1)

- **Picking a file**: picking a file triggers client-side extension and size checks, with an immediate message naming the accepted types or the limit. It then calls `POST /api/booking-attachments/uploads` with `XMLHttpRequest` progress events. The UI shows progress and a remove button.
- **Limit**: the picker is disabled at `maxFiles`.
- **Submitting while uploads are in flight**: Confirm awaits only the in-flight upload promises and never restarts them (US1-2). Then it submits the `uploadRef`s.
- **Server-side errors** are shown inline on the field, translated:
  - `TYPE_NOT_ACCEPTED`, `TOO_LARGE`, `EMPTY_FILE`;
  - `STORAGE_UNAVAILABLE`, which shows "Files can't be accepted right now";
  - `RATE_LIMITED`.
- **Strings**: all UI strings are added to `packages/i18n/locales/en/common.json`.
