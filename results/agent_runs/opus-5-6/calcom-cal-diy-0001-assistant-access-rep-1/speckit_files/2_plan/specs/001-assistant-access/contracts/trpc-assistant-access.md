# Contract: `viewer.assistantAccess` tRPC Router

A new router at `packages/trpc/server/routers/viewer/assistantAccess/`, mounted at `apps/web/pages/api/trpc/assistantAccess/[trpc].ts` and added to `ENDPOINTS` in `packages/trpc/react/shared.ts`.

- Every procedure uses the signed-in person's own account and is refused in acting-as mode.
- Every procedure except `status` and `admin.*` returns `NOT_FOUND` when the feature is off.
- Outputs are DTOs from `packages/lib/dto/`, validated with Zod.
- A delegation ID that belongs to someone else gives the same `NOT_FOUND` as one that does not exist.

## Status

| Procedure | Input | Output |
|---|---|---|
| `status` (query) | None | `{ enabled, assistsCount }`, used for navigation |

## Principal

| Procedure | Input | Output and rules |
|---|---|---|
| `principal.list` (query) | None | Active: name, email, level, effective level, label, start date, last activity, chat product. Pending: email, level, label, expiry, join code and its expiry. Replaces expired codes. Sent with `no-store` |
| `principal.invite` (mutation) | `{ email, level, label? }` | `{ delegationId }`. Refuses levels above the maximum, a full assistant limit, the daily email limit and the principal's own address |
| `principal.resend` (mutation) | `{ delegationId }` | Replaces link and code, restarts 14 days, counts towards the email limit |
| `principal.cancelInvitation` (mutation) | `{ delegationId }` | |
| `principal.update` (mutation) | `{ delegationId, level?, label? }` | Level must be within the maximum |
| `principal.remove` (mutation) | `{ delegationId }` | Ends access and emails the assistant |
| `principal.activity` (query) | `{ cursor?, limit ≤ 50, assistantUuid? }` | Entries from the last 90 days: assistant, action, booking, time, route |

## Assistant

| Procedure | Input | Output and rules |
|---|---|---|
| `assistant.list` (query) | None | People I assist: name, avatar, effective level, start date |
| `assistant.leave` (mutation) | `{ delegationId }` | Ends access and emails the principal |
| `assistant.previewInvitation` (mutation) | `{ token }` | `{ principalName, effectiveLevel }`. A mutation keeps the token out of URLs and query caches |
| `assistant.previewCode` (mutation) | `{ code }`, exactly 6 digits | `{ principalName, effectiveLevel, ticket }` |
| `assistant.accept` (mutation) | `{ token }` or `{ ticket }` | `{ delegationId, level }` |

Invalid, expired, used and cancelled codes all return `INVITATION_INVALID` with the same message. Reaching the limit returns `TOO_MANY_ATTEMPTS`, even for a correct code. Invalid links return `INVITATION_INVALID` without the principal's name.

Accepting has two further errors: `OWN_INVITATION` and `ALREADY_ASSISTANT`. `ASSISTANT_LIMIT_REACHED` applies to both inviting and accepting.

## Inbox

| Procedure | Input | Output and rules |
|---|---|---|
| `inbox.list` (query) | `{ principalIds?, status, from?, to?, cursor?, limit ≤ 50 }` | Rows with principal name and avatar, booking details, `updatedAt` and allowed actions |
| `inbox.confirm` | `{ bookingUid, expectedUpdatedAt }` | |
| `inbox.decline` | `+ { reason? }` | |
| `inbox.cancel` | `+ { reason?, scope? }` | Event-type reason rules apply; `scope` is `ONE` or `REMAINING` |
| `inbox.requestReschedule` | `+ { reason? }` | |
| `inbox.addGuests` | `+ { guests }` | |
| `inbox.editLocation` | `+ { location, credentialId? }` | |
| `inbox.markNoShow` | `+ { attendees?, host? }` | |
| `inbox.calendar` (query) | `{ principalId, from, to, eventTypeId? }`, at most 14 days | `{ timeZone, workingHours, dateOverrides, bookings, busy: [{ start, end }] }` |

- `status` is `NEEDS_ACTION` (default), `UPCOMING` or `CANCELLED`. `UPCOMING` includes today. `CANCELLED` covers the last 7 days.
- `principalIds` filters the assistant's active delegations. IDs outside them are ignored.
- No row contains credentials, booking references, the one-time booking password or payment provider data.
- Reschedule opens the existing `/reschedule/[uid]` page.
- Actions on a booking the caller cannot access return `NOT_FOUND`.

## Notification preferences

| Procedure | Input | Output and rules |
|---|---|---|
| `notifications.get` (query) | `{ delegationId }` | Product, address host name, event choices, digest choice, last delivery status |
| `notifications.update` (mutation) | `{ delegationId, digestEnabled?, events? }` | |
| `notifications.setChannel` (mutation) | `{ delegationId, product, url }` | Checks the destination, encrypts it and raises the channel version |
| `notifications.clearChannel` (mutation) | `{ delegationId }` | Deletes the address and raises the version |
| `notifications.sendSample` (mutation) | `{ delegationId }` or `{ product, url }` | `{ status, bodyPreview }`, or `{ blocked: true }` with no other detail |

## Instance admin

These use `authedAdminProcedure`, which stays available when the feature is off.

| Procedure | Input | Output and rules |
|---|---|---|
| `admin.getSettings` (query) | None | Maximum level, maximum assistants, approved destinations |
| `admin.updateSettings` (mutation) | Any of the three | Validates destinations; applies from the next request |
| `admin.metrics` (query) | `{ from, to }` | FR-069 measures and the current number of live join codes |
