# Contract: "Attachments" booking-form field

## Field definition (stored in `EventType.bookingFields[]`)

```json
{
  "name": "resume",
  "type": "attachments",
  "label": "Upload your resume",
  "required": true,
  "attachmentsConfig": { "maxFiles": 3, "allowLinks": true },
  "editable": "user",
  "sources": [{ "id": "user", "type": "user", "label": "User" }]
}
```

- `type: "attachments"` is added to `fieldTypeEnum` (`packages/prisma/zod-utils.ts`) and has `propsType: "attachments"`.
- `attachmentsConfig.maxFiles` is an integer from 1 to 5 (default 3). `allowLinks` is a boolean (default true).
- The form-builder editor (`apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx`, `FieldEditDialog`) shows a "Maximum files" number input and an "Allow links" switch when this type is selected. The type is absent from the type picker while the flag is off.
- The field has no `placeholder`, `options`, length checks or pricing.

## Submitted value (`responses[name]` in `POST /api/book/event`)

```json
{
  "uploads": ["3f6c…-uuid", "…"],
  "links": ["https://drive.google.com/file/d/abc/view"]
}
```

Validation is done by `fieldTypesSchemaMap.attachments` in `packages/features/form-builder/schema.ts`, on both client and server:

| Rule | Error key |
|---|---|
| `required` and `uploads.length + links.length === 0` | `attachment_required` |
| `uploads.length + links.length > maxFiles` | `attachment_limit_exceeded` |
| `links.length > 0` but `allowLinks === false` | `attachment_links_not_allowed` |
| each link must parse as an `http:` or `https:` URL and be ≤ 2048 chars | `attachment_invalid_link` |
| each upload must be a UUID | `attachment_claim_failed` |

The body must also carry the top-level `attachmentUploadSession` when `uploads` is non-empty.

## Persisted value

After a successful claim, the value is replaced by the claimed and created file numbers, in submission order:

```json
["F-1042", "F-1043"]
```

It is stored in `Booking.responses[name]`, or in `BookingSeat.data.responses[name]` for seats. The value is a display-only `string[]`, which is compatible with `dbReadResponseSchema`. The emails' "user field responses" list skips `attachments` fields because files have their own section.

## Booker UI behavior (`apps/web/modules/form-builder/components/Components.tsx` → `AttachmentsField`)

- **Choosing a file**:
  - The type and size are checked first. Rejected files show a message naming the accepted types or the size limit, and no request is sent.
  - Accepted files upload immediately (route 1 in [http-api.md](./http-api.md)) with a progress bar.
- **"Add from a link"** appears only when `allowLinks` is on.
- **Add control**: disabled at `maxFiles`, with the message `attachment_limit_reached`.
- **Confirm button**: disabled while any upload is in progress. A failed upload can be retried or removed.
- **Removing before confirm** calls `DELETE /uploads/<ref>` (best effort).
- **Session token**: the upload session token lives in the booker Zustand store and is regenerated when the booker remounts. The resulting orphaned uploads expire after 24 h.
