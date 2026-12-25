# Contract: tRPC procedures and booking submission

Input schemas are Zod; outputs are the DTOs in [data-model.md](../data-model.md). Services throw `ErrorWithCode`; routers rely on the existing error conversion middleware. "Neutral not-found" means a `NOT_FOUND` error with the fixed message `Not found`, identical for every access failure (research.md D6).

## `publicViewer.attachments.*` — booking-link holders

All inputs include `bookingUid: string` and optional `seatReferenceUid: string`. A wrong uid or a seat that does not belong to the booking is a neutral not-found.

| Procedure | Kind | Input (besides the link) | Output | Notes |
|-----------|------|--------------------------|--------|-------|
| `list` | query | — | `{ files: BookingAttachmentDto[]; question: AttachmentQuestionDto \| null; canAdd: boolean; maxFileSizeBytes: number }` | Only files this viewer may see. `files` is empty and `canAdd` false while the switch is off. `question` is `null` when the event type has no Attachments question. |
| `addLink` | mutation | `url: string` | `BookingAttachmentDto` (`state: "IMPORTING"`) | Requires `allowLinks`. Same preconditions as Add in http-api.md. |
| `remove` | mutation | `number: number` | `{ ok: true }` | Attendee-added files of this viewer only; resources and others' files → neutral not-found. |
| `requestReuseCode` | mutation | — | `{ ok: true }` | Sends a code to the attendee email recorded on the booking or seat. Same output whether or not an email was sent or a limit was hit. |
| `reuse` | mutation | `number: number`, `code: string` | `BookingAttachmentDto` | Any failure (wrong code, unknown number, other owner, resource, not ready, limit reached, rate limit) → one `BAD_REQUEST` with message key `cant_reuse_this_file`. |

## `viewer.attachments.*` — signed-in hosts

| Procedure | Kind | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `listForBooking` | query | `bookingUid` | `{ files: BookingAttachmentDto[] }` | All files on the booking, with seat attendee name and email per file and `sourceUrl` for link files. Not a host → neutral not-found. Works while the switch is off. |
| `remove` | mutation | `number` | `{ ok: true }` | Any file on a booking the user hosts. Works while the switch is off. |
| `resources.list` | query | `eventTypeId` | `{ resources: EventTypeResourceDto[]; maxFileSizeBytes: number }` | Requires permission to edit the event type; otherwise neutral not-found. |
| `resources.remove` | mutation | `eventTypeId`, `resourceId` | `{ ok: true }` | Same permission. |
| `resources.reorder` | mutation | `eventTypeId`, `resourceIds: string[]` | `{ ok: true }` | Same permission. |

"Permission to edit the event type" reuses the check the event type update procedure already applies.

`viewer.bookings.get` gains `attachmentCount: number` per booking (count of files visible to a host), used for the paperclip.

## `viewer.admin.attachments.*` — instance administrators (`authedAdminProcedure`)

| Procedure | Kind | Input | Output |
|-----------|------|-------|--------|
| `storageForUser` | query | `userId`, `cursor?`, `limit?` | `{ totalBytes: number; files: AdminStorageFileDto[]; nextCursor?: number }` |
| `instanceTotal` | query | — | `{ totalBytes: number }` (physical: sum of stored content) |
| `deleteFile` | mutation | `number` | `{ ok: true }` — recorded in the activity history with actor kind `ADMIN` |

No procedure in this router returns a URL or content. Being an administrator does not make `viewer.attachments.*` or the file route succeed.

## Booking submission (existing create-booking endpoints)

Additive change to the request body:

```ts
attachments?: Array<
  | { type: "upload"; ref: string }   // ref from POST /api/attachments/uploads
  | { type: "link"; url: string }     // http(s), ≤ 2048 chars
>  // ≤ 5 entries
```

Server rules, applied whatever the page displayed:

1. Switch off, or event type without an Attachments question → a non-empty `attachments` is refused.
2. Required question and empty `attachments` → refused with the existing "required field" error shape for that field name.
3. More entries than `maxFiles` → refused.
4. Any `link` entry while `allowLinks` is false → refused.
5. Every `upload` ref must be unclaimed, unexpired and made for this event type; duplicates within the submission count as a failure. Otherwise the whole submission is refused with one message (`attachment_upload_invalid`) that does not say which rule failed.
6. A reschedule submission must not contain `attachments`.
7. Values submitted under the question's name inside `responses` are discarded.

The booking response is unchanged apart from the booking now having files. Link entries are returned by `list` as `IMPORTING` immediately.

## Booking form field (event type `bookingFields`)

```ts
{ type: "attachments", name: string, label: string, required: boolean, maxFiles?: 1|2|3|4|5 /* default 3 */, allowLinks?: boolean /* default true */, ... }
```

The public event query omits fields of this type while the switch is off.
