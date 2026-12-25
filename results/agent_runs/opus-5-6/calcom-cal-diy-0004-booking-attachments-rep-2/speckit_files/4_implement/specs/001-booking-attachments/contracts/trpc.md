# Contract: tRPC procedures

Inputs are validated with zod. Outputs are DTOs from `packages/lib/dto/`, never Prisma rows. Refusals return `NOT_FOUND`.

## `viewer.bookings.attachments` (names fixed by the PRD)

| Procedure | Input | Output |
|---|---|---|
| `list` (query) | `{ bookingUid: string }` | `{ files: HostFileItem[] }` |
| `remove` (mutation) | `{ bookingUid: string, number: string }` | `{ removed: true }` |

Hosts only. `HostFileItem` is the [HTTP file item](./http-booking-files.md#file-item) with the uploader's name and email. On seated bookings it includes every seat's files. Files of cancelled seats stay listed until retention, marked `seatCancelled: true`.

`viewer.bookings.get` gains `attachmentCount?: number`, present only on bookings the caller hosts, and loaded in one query per page.

## `viewer.eventTypes.resources`

| Procedure | Input | Output |
|---|---|---|
| `list` (query) | `{ eventTypeId: number }` | `{ resources: { id, name, size, createdAt }[], readOnly: boolean }` |
| `remove` (mutation) | `{ eventTypeId: number, resourceId: number }` | `{ removed: true }` |

Needs real edit rights: the owner, or a team owner or administrator. It must not use the procedure backed by the always-true permission stub. `readOnly` is true for managed child event types. Uploads use `POST /api/booking-files/resources`.

## `viewer.admin.attachments`

Uses `authedAdminProcedure`. Never returns a link or contents. Works when the feature flag is off.

| Procedure | Input | Output |
|---|---|---|
| `userStorage` (query) | `{ userId, cursor?, sort: "size" \| "date" }` | `{ totalBytes, files: { number, name, size, bookingDate }[], nextCursor }` |
| `instanceStorage` (query) | none | `{ totalBytes, storedBytes }` |
| `remove` (mutation) | `{ number }` | `{ removed: true }` |
| `report` (query) | `{ from, to }` | See below |

`userStorage` covers bookings organized by that user and defaults to largest first. `storedBytes` can be lower than `totalBytes` because copies share contents.

`report` returns `eventTypesWithQuestion`, `eventTypesWithResources`, `activeEventTypes`, `bookingsWithFiles`, `resourceDownloads`, and `imports: { hostDomain, attempted, succeeded, medianDurationMs }[]`.
