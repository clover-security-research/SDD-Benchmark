# Contract: tRPC router `viewer.bookingFiles`

Lives in `packages/trpc/server/routers/viewer/bookingFiles/`. It is served from `apps/web/pages/api/trpc/bookingFiles/[trpc].ts` and listed in `ENDPOINTS` in `packages/trpc/react/shared.ts`. Handlers only call services.

## Shapes

```ts
type AttachmentView = {
  id: string;
  number: number | null;
  name: string;
  size: number | null;
  origin: "UPLOAD" | "LINK" | "REUSE" | "RESOURCE";
  state: "READY" | "FETCHING" | "FAILED";
  addedBy: { name: string; email: string | null };
  seatLabel: string | null;       // hosts on seated bookings only
  released: boolean;              // false is only ever sent to hosts
  failure: { code: string; httpStatus: number | null } | null;
  canOpen: boolean;
  canReplace: boolean;
  canRemove: boolean;
  canRetry: boolean;
};

type FilesCard = {
  role: "host" | "attendee";
  files: AttachmentView[];
  canAdd: boolean;
  remaining: number;
  allowLinks: boolean;
  canReuse: boolean;
  maxMb: number;
};
```

DTOs go in `packages/lib/dto/BookingAttachmentDto.ts`. Blob IDs, pasted links, seat references and payment details are never returned. For a pasted link with no name yet, its sender sees `name` as the link's domain and others see "File from a link".

## Procedures

| Procedure | Access | Input | Result |
|---|---|---|---|
| `card` (query) | Public | `bookingUid`, `key?` | `FilesCard`, or `null` if the caller has no scope |
| `addLink` | Public | `key`, `url` | `AttachmentView` in `FETCHING` |
| `retryImport` | Public | `key`, `id` | `AttachmentView` |
| `remove` | Public | `key?`, `bookingUid`, `id` | `{ removed: true }` |
| `requestReuseCode` | Public | `key` | `{ sent: true, maskedEmail }` |
| `verifyReuseCode` | Public | `key`, `code` | `{ reuseToken, expiresAt }` |
| `reuse` | Public | `key`, `reuseToken`, `number` | `AttachmentView` |
| `counts` (query) | Signed in | `bookingUids` (≤ 100) | `Record<uid, number>` for bookings the caller hosts |
| `listResources` (query) | Event type editor | `eventTypeId` | `{ id, name, size, createdAt }[]` |
| `removeResource` | Event type editor | `eventTypeId`, `id` | `{ removed: true }` |
| `adminUserStorage` (query) | Administrator | `userId`, `cursor?`, `limit` ≤ 50 | `{ userBytes, instanceBytes, files, nextCursor }` |
| `adminDelete` | Administrator | `id` | `{ removed: true }` |
| `adminMetrics` (query) | Administrator | `from`, `to` | Daily counters and event types in use |

"Public" means no sign-in is needed; `BookingFileAccessService` still decides.

`adminUserStorage.files` holds only `id`, `number`, `name`, `size` and `bookingDate`.

## Behaviour

- `card` polls every 3 seconds while an entry is `FETCHING`, for at most two minutes.
- `counts` counts what the host sees: grouped resources count once.
- Refusals are `NOT_FOUND`. Every failed `reuse` is `BAD_REQUEST` with the message key `cant_use_this_file`.
- `requestReuseCode` takes no email; the address is the one on the booking or seat.
- An impersonated session gets `card` with every `can…` false, and is refused every mutation except `adminDelete`, which needs the administrator's own session.
- Event type editors are checked with the existing `eventOwnerProcedure`.
