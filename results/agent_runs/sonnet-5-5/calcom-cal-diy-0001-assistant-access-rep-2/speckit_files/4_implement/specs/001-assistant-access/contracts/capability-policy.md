# Contract: Acting-as capability policy (default deny)

Source of truth: `packages/features/assistant-access/lib/capabilityPolicy.ts`. Evaluated by the `isAuthed` middleware when `session.actingAs` is present, using the request's tRPC `path`. The assistant's current level comes from the database (never the token).

Rules:
1. Path in `ALLOW[level]` for the effective level or a lower one → allowed.
2. Path in `NEVER` → `FORBIDDEN` at every level.
3. Any other path → `FORBIDDEN` (fail closed).
4. A unit test walks the merged app router; every procedure must appear in exactly one of `ALLOW` (with a level), `NEVER`, or `ACTING_AS_SHELL_READS` (harmless reads the shell needs, e.g. `viewer.me.get`, feature flags, i18n). A new procedure that is in none fails CI.

## Levels

| Level | Adds (cumulative) |
|---|---|
| `BOOKINGS` | `viewer.bookings.get`, `find`, `getBookingDetails`, `getBookingAttendees`, `getBookingHistory`, `confirm` (accept + decline via `confirmed: false`), `requestReschedule`, `addGuests`, `editLocation`, `markNoShow`/no-show handlers, cancel and reschedule handlers used by the bookings list, booking filter segments (read), `viewer.me.get` shell read |
| `BOOKINGS_AND_AVAILABILITY` | `viewer.availability.schedule.*` (get, list, create, update, delete, duplicate, setDefault), `viewer.availability.listSchedules`, date-override edits |
| `FULL` | `viewer.eventTypes.*` (CRUD, duplicate, update, per-event-type read queries), `viewer.calendars.setDestinationCalendar`, `viewer.calendars.connectedCalendars` (**read; credential fields omitted**), selected-calendar toggles, conflict-check settings |

## `NEVER` (any level, FR-013)

`viewer.auth.*` (password, 2FA, sessions), `viewer.me.updateProfile` email/username/password paths, `viewer.me.deleteMe`, `viewer.apiKeys.*`, `viewer.webhook.*`, `viewer.credentials.*`, app install/uninstall/credential routes under `viewer.apps.*` and `viewer.calendars.deleteCredential`, billing/payments routes, `viewer.admin.*`, impersonation, `viewer.assistants.*` (including `setActingAs`, which also blocks chaining), OAuth client management, `viewer.me.*` mutations other than shell-safe ones.

## Non-tRPC surfaces

| Surface | Rule |
|---|---|
| `app/api/**` route handlers that call `getServerSession` and mutate | Call `assertNotActingAs()` unless explicitly listed as level-gated (none in v1) |
| Pages (`page.tsx`) | `redirectIfActingAsOutsideLevel(level)` → `/bookings/upcoming`; Settings → Assistants/security/developer/billing pages use `redirectIfActingAs()` |
| Public API v1/v2, API keys | Never acting-as (only cookie JWT carries it) |
| Server actions | Same helper as route handlers |

## Page → level map (navigation and redirect)

| Page | Min level |
|---|---|
| `/bookings/*` | BOOKINGS |
| `/availability/*` | BOOKINGS_AND_AVAILABILITY |
| `/event-types/*` | FULL |
| `/settings/my-account/calendars` | FULL |
| everything else under `/settings`, `/apps`, `/workflows`, `/insights`, etc. | not available while acting-as |

## Verification (maps to SC-004)

- Matrix test: for each level × each policy entry, assert allow/deny through a real tRPC caller with an acting-as session.
- Bypass test: Bookings-level assistant calls `viewer.eventTypes.update` directly → `FORBIDDEN`.
- Revocation test: delete delegation mid-session → next call returns to the assistant's own identity and the principal's data is unreachable.
