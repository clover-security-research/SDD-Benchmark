# Contract: Acting-as resolution and enforcement policy

**Module**: `packages/features/assistant-access/lib/actingAsPolicy.ts` (pure data and functions, no I/O) and `packages/features/assistant-access/lib/service/ActingAsResolver.ts` (I/O through repositories).

**Requirements covered**: FR-017, FR-023 to FR-028, FR-030, SC-004, SC-005.

## 1. Cookie

| Property | Value |
|----------|-------|
| Name | `cal.acting-as` (`__Secure-` prefix when `WEBAPP_URL` is https) |
| Value | `v1.<delegationId>.<assistantUserId>.<issuedAtEpochSec>.<sig>` |
| `sig` | base64url(HMAC-SHA256(key, `v1.<delegationId>.<assistantUserId>.<issuedAt>`)), where `key = HKDF(NEXTAUTH_SECRET, "assistant-acting-as")` |
| Flags | `HttpOnly; Secure (https); SameSite=Lax; Path=/; Max-Age=43200` (12 h; it is re-issued on each `start`) |

The cookie is a pointer only. It is set and cleared exclusively by `assistantAccess.actingAs.start`/`stop`, and it is cleared by the resolver whenever resolution fails.

## 2. Resolution: `resolveActingAs({ sessionUser, cookieValue })`

The resolver returns `{ kind: "none" } | { kind: "active", ctx: ActingAsContext } | { kind: "ended", reason }`. It runs on **every** request that carries the cookie. There is no caching (FR-017, SC-004). The checks run in this order:

1. If there is no cookie, the result is `none`.
2. A bad signature, or `assistantUserId !== sessionUser.id`, ends resolution with `ended("invalid")`.
3. `sessionUser.impersonatedBy` set → `ended("impersonation")` (FR-026).
4. Flag `assistant-access` disabled (uncached read) → `ended("disabled")`.
5. A single query loads the delegation with `status`, `level`, `principal { id, uuid, name, email, timeZone, locked }`, `assistant { locked }`, and the settings `maxLevel`. If the delegation is missing, not ACTIVE, assigned to another assistant, or either user is locked, the result is `ended("revoked")`.
6. Otherwise the result is `active` with `level = min(delegation.level, settings.maxLevel)`.

`ended` clears the cookie, by setting `Set-Cookie` on the response for tRPC and route handlers or through `cookies().delete` in a page. It also sets a short-lived `cal.acting-as-ended=1` flash cookie, and the banner shows "Your access to <principal> has ended" (Story 3, scenario 3).

## 3. Areas and levels

```ts
type Area = "bookings" | "availability" | "event_types";
const LEVEL_AREAS = {
  BOOKINGS: ["bookings"],
  BOOKINGS_AVAILABILITY: ["bookings", "availability"],
  FULL: ["bookings", "availability", "event_types"],
} as const;
```

## 4. tRPC classification (`TRPC_POLICY: Record<string, Classification>`)

```ts
type Classification =
  | { runAs: "principal"; area: Area }
  | { runAs: "assistant" }          // own identity, allowed while acting
  | { runAs: "never" };             // refused while acting (explicit)
```

Enforcement happens in `isAuthed` (`packages/trpc/server/middlewares/sessionMiddleware.ts`) after `getUserSession`:

- `kind === "none"`: the request is unchanged.
- `kind === "ended"`: the request fails with `FORBIDDEN`, cause `ACTING_AS_ENDED`.
- `kind === "active"`:
  - `principal` with an area inside the level: `ctx.user` becomes `getUserFromSession(principal)`, with `ctx.actingAs = ctx` and `ctx.actor = assistant`.
  - `principal` with an area outside the level: `FORBIDDEN`, cause `ASSISTANT_ACCESS_REFUSED`, and an `ACTING_AS_REFUSED` event is logged.
  - `assistant`: the request is unchanged, and `ctx.actor` is the assistant.
  - `never`, or the path is missing from the map: `FORBIDDEN`, cause `ASSISTANT_ACCESS_REFUSED`, and `ACTING_AS_REFUSED` is logged.

**Exhaustiveness test** (`actingAsPolicy.exhaustive.test.ts`): it enumerates `Object.keys(appRouter._def.procedures)` and asserts that every path is a key of `TRPC_POLICY`. It also asserts that no path matching the always-refused patterns below is classified `principal`.

### Initial classification (non-exhaustive excerpt; the code is the source of truth)

| Pattern (tRPC path) | Classification |
|---|---|
| `viewer.bookings.get`, `.find`, `.getBookingAttendees`, `.getBookingDetails`, `.confirm`, `.requestReschedule`, `.addGuests`, `.editLocation`, `.getBookingHistory` | `principal: bookings` |
| `viewer.loggedInViewerRouter.markNoShow` | `principal: bookings` |
| `viewer.me.get` (reduced projection, research D4) | `principal: bookings` |
| `viewer.slots.*` (used by the reschedule booker) | `principal: bookings` |
| `viewer.availability.list`, `.schedule.*`, `.user`, `.calendarOverlay`, `viewer.ooo.*`, `viewer.holidays.*`, `viewer.travelSchedules.*` | `principal: availability` |
| `viewer.eventTypes.*`, `viewer.eventTypesHeavy.*`, `viewer.calendars.connectedCalendars`, `viewer.calendars.setDestinationCalendar` | `principal: event_types` |
| `viewer.i18n.*`, `features.*`, `viewer.public.*`, `viewer.assistantAccess.assistant.*`, `.actingAs.*`, `.inbox.*`, notification subscriptions | `assistant` |
| `viewer.assistantAccess.principal.*`, `viewer.me.updateProfile`, `viewer.me.*` (other), `viewer.auth.*` (password, 2FA), `viewer.apiKeys.*`, `viewer.oAuth.*`, `viewer.webhook.*`, `viewer.apps.*`, `viewer.credentials.*`, `viewer.calendars.setDestinationReminder`, `viewer.deploymentSetup.*`, `viewer.admin.*`, `viewer.users.*`, account deletion, data export, `loggedInViewerRouter.stripeCustomer`, `.unlinkConnectedAccount`, `.addSecondaryEmail` | `never` |

Every procedure that is not listed above is classified explicitly when the policy is written. Unknown paths default to refused.

## 5. Server pages: `getActingAwarePageSession({ area })`

`apps/web/lib/assistant-access/getActingAwarePageSession.ts` is called from `page.tsx` only (repository rule). It returns `{ session, userId, actingAs }`:

- The page receives `userId` = the principal id when acting and the area is within the level.
- If the area is outside the level, the page calls `redirect("/bookings/upcoming")` (FR-025).
- If resolution ends, the cookie is cleared and the page redirects to `/assistant-inbox?actingAsEnded=1`.

Pages that opt in:

| Route | Area |
|-------|------|
| `/bookings/[status]`, `/booking/[uid]/logs`, `/reschedule/[uid]` (`apps/web/app/reschedule/[uid]`, via `apps/web/lib/reschedule/[uid]/getServerSideProps.ts`) | bookings |
| `/availability`, `/availability/[schedule]`, `/availability/troubleshoot`, `/settings/my-account/out-of-office` | availability |
| `/event-types`, `/event-types/[type]`, `/settings/my-account/calendars` (install/remove hidden and refused) | event_types |

All other pages keep `getServerSession`, so they render the assistant's own identity. `apps/web/proxy.ts` additionally redirects any non-listed page path to `/bookings/upcoming` while the cookie exists. This is a UX layer and is not relied on for security.

## 6. REST routes: `resolveActingAsForRoute({ req, area })`

The routes that opt in are `/api/cancel` (bookings), `/api/book/event` (reschedule only; bookings), and `/api/availability/calendar` (event_types). Other REST routes ignore the cookie and act as the assistant's own identity. They never touch principal data.

## 7. Privacy rules bound to `ctx.actingAs`

- `viewer.availability.user`: `isOwnAvailability = user.id === ctx.user.id && !ctx.actingAs`. This forces `"slots"` mode, so no titles are returned (FR-028).
- `viewer.calendars.connectedCalendars`: when acting, the response omits `credential` objects and error details; only calendar names and selection are returned (FR-030).
- `viewer.me.get`: reduced projection when acting (research D4).

## 8. Attribution

Any handler running with `ctx.actingAs` passes it to `DelegatedActionAuditService.record(...)` and sets `calEvent.actedOnBehalfOf`. See [data-model.md](../data-model.md) for the `BookingAudit.context.assistant` schema.
