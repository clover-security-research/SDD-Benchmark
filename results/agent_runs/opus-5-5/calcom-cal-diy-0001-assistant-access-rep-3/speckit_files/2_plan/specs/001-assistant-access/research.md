# Research: Assistant Access

**Feature**: `001-assistant-access` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question raised by the spec and the Technical Context. No stakeholders were available, so each decision below was made by the planner and is recorded here with its rationale. Decisions marked **(security)** close gaps found while reading the existing code. Reviewers should look at those first.

## Codebase facts this plan depends on

These facts were checked against `HEAD` (`ae027bb70e`) and shape most of the decisions below.

| # | Fact | Where |
|---|------|-------|
| F1 | Admin impersonation was **removed** from this fork (provider, banner and `Impersonations` table). Only the `impersonatedBy` JWT/session field and some dead consumers remain. | `packages/types/next-auth.d.ts`, `packages/features/auth/lib/getServerSession.ts:127-145`, migration `20260319100000_drop_impersonations_table` |
| F2 | `getServerSession` caches sessions in an in-process LRU keyed by the JWT. A cache hit skips every DB check, including `locked`. | `packages/features/auth/lib/getServerSession.ts:26,57-62` |
| F3 | tRPC `isAuthed` resolves the user through `getUserSession` → `UserRepository.findUnlockedUserForSession` on every call. | `packages/trpc/server/middlewares/sessionMiddleware.ts`, `packages/features/auth/lib/userFromSessionUtils.ts` |
| F4 | The same tRPC procedure can be reached under several path strings. Each sub-router is mounted at its own endpoint (`/api/trpc/bookings` → path `confirm`) and also inside `viewer` (`bookings.confirm`). Path strings are ambiguous: `get` exists in many routers. | `apps/web/pages/api/trpc/*/[trpc].ts`, `packages/trpc/server/createNextApiHandler.ts` |
| F5 | `initTRPC` is created without a `meta` type, and no procedure uses `.meta()`. | `packages/trpc/server/trpc.ts` |
| F6 | API v2's NextAuth strategy identifies the user by the JWT's **`email`** claim. | `apps/api/v2/src/modules/auth/strategies/next-auth/next-auth.strategy.ts`, `api-auth.strategy.ts:113-116` |
| F7 | The NextAuth `jwt` callback's `trigger === "update"` branch copies client-supplied `email`, `name`, `username`, `upId` and `profileId` into the token. | `packages/features/auth/lib/next-auth-options.ts:432-442` |
| F8 | Booking actions each have their own authorization: `BookingAccessService.doesUserIdHaveAccessToBooking` (confirm, no-show), organizer equality (request reschedule, add guests), `bookingsProcedure` (edit location), none (cancel by uid + CSRF). | `packages/trpc/server/routers/viewer/bookings/*`, `packages/features/bookings/lib/handleCancelBooking.ts` |
| F9 | `BookingAccessService` and `get.handler.ts` use a local `PermissionCheckService` stub that always returns `true`. Case 3 ("team permission") therefore grants access to any user for bookings whose event type has a `teamId`. | `packages/features/bookings/services/BookingAccessService.ts:6-11` |
| F10 | Booking audit infrastructure exists (`BookingAudit`, `AuditActor`, producer/consumer, per-action services, viewer, `BookingHistory` tab behind the `booking-audit` flag), but **nothing writes audit rows today**. `BookingAuditContextSchema` has `impersonatedBy?: string` (user uuid). | `packages/features/booking-audit/**`, `apps/web/modules/booking-audit/components/BookingHistory.tsx` |
| F11 | `ssrfProtection.validateUrlCore` allows **any** http(s) URL, including private IPs, when `IS_SELF_HOSTED` is true, which is the normal case for Cal.diy. Existing webhook sending uses plain `fetch` with no timeout and no DNS pinning. | `packages/lib/ssrfProtection.ts:108-166`, `packages/features/webhooks/lib/sendPayload.ts:299-326` |
| F12 | Unkey rate limiting **allows every request** when `UNKEY_ROOT_KEY` is unset, and on errors. | `packages/lib/rateLimit.ts:36-42` |
| F13 | The legacy tasker (`Task` table, polled each minute by `/api/tasks/cron`) works on every self-hosted install. Trigger.dev taskers fall back to synchronous execution when `ENABLE_ASYNC_TASKER` is off, which is the default. | `packages/features/tasker/**`, `packages/lib/tasker/Tasker.ts` |
| F14 | Hourly crons are GitHub Actions calling `/api/cron/<name>` with `CRON_API_KEY` (pattern: `changeTimeZone`). | `apps/web/app/api/cron/changeTimeZone/route.ts`, `.github/workflows/cron-*.yml` |
| F15 | The troubleshooter and `availability.user` show external event titles (`mode: "overlay"`) only when `user.id === ctx.user.id`. In acting-as mode, if `ctx.user` were the principal, that check would pass and titles would leak. | `packages/trpc/server/routers/viewer/availability/user.handler.ts:26-35`, `calendarOverlay.handler.ts` |
| F16 | Booking fields have `hidden`, `editable` and `sources`, but no "show in notifications" flag. | `packages/prisma/zod-utils.ts:1054-1085` |
| F17 | Instance-level settings: only the singleton `Deployment` (id = 1), used for license and theme. No key/value settings table exists. | `packages/prisma/schema.prisma` (`model Deployment`) |
| F18 | Travel schedules are only writable through `me.updateProfile`. Selected (conflict-check) calendars are toggled through the App Router route `/api/availability/calendar`. | `packages/trpc/server/routers/viewer/me/updateProfile.schema.ts`, `apps/web/app/api/availability/calendar/route.ts` |
| F19 | Teams and organizations are not active in Cal.diy (`"No teams in cal.diy"`). Workflows tables were dropped. | `bookings/[status]/page.tsx:42`, migration `20260319000000_drop_workflow_tables` |

---

## R1. Feature flag and instance settings

**Decision**: Add `"assistant-access": boolean` to `AppFlags` (`packages/features/flags/config.ts`) and seed it with a SQL migration (`INSERT INTO "Feature" … 'assistant-access', false, 'RELEASE' … ON CONFLICT DO NOTHING`). It is toggled from the existing Settings → Admin → Features page. Instance limits go in a new singleton table, `AssistantAccessSettings` (id = 1), edited on a new page, Settings → Admin → Assistant Access. When the row is missing, the defaults apply: maximum level `FULL`, 10 assistants per principal, empty allowlist.

**Rationale**: This reuses the existing flag administration (FR-001). A dedicated table keeps the feature removable and avoids overloading `Deployment` (F17), which is license and theme state. The flag is read with the **uncached** `FeaturesRepository.checkIfFeatureIsEnabledGlobally`, on every acting-as resolution and in every delivery job, so that turning it off takes effect on the next request (US7-1, FR-017).

**Alternatives considered**: Columns on `Deployment` were rejected because they mix concerns and make migration and rollback harder. Environment variables were rejected because the spec requires admins to change limits at runtime. The cached flag repository was rejected because its TTL would delay revocation beyond "next request".

## R2. Invitation link token and 6-digit join code **(security)**

**Decision**:
- **Link token**: 32 random bytes from `crypto.randomBytes`, encoded as base64url. Only its SHA-256 hash is stored (`inviteTokenHash`, unique, nullable). The token appears only in the invitation email.
- **Join code**: generated with `crypto.randomInt(0, 1_000_000)` and zero-padded to 6 digits. Two values are stored:
  - `joinCodeLookup`: HMAC-SHA256(code), keyed from `CALENDSO_ENCRYPTION_KEY` through a domain-separated HKDF. Unique and nullable, used for lookup.
  - `joinCodeEncrypted`: the code encrypted with `symmetricEncrypt`, so that only the principal can see it in their list (FR-006).
- Both columns are set to `NULL` whenever the invitation leaves `PENDING` (joined, awaiting confirmation, cancelled, expired). Postgres allows many `NULL`s under a unique index, so codes are unique **among pending invitations** only.
- A collision on insert (unique violation) is retried up to 5 times.
- Resend and reject-confirmation rotate both the token and the code.

**Rationale**: If the database leaks, it does not yield usable links. Codes stay unique without a partial index. Lookup costs O(1). All of this works with the existing `symmetricEncrypt` and the existing environment key.

**Alternatives considered**: Storing the code in plaintext was rejected because a DB read would reveal live codes. A bcrypt hash of the code was rejected because it cannot be used for unique lookup. Reusing `VerificationToken` was rejected because it has no relation or state machine and is used by auth flows.

## R3. Join flow and state machine

**Decision**: States are `PENDING → (ACTIVE | AWAITING_CONFIRMATION | CANCELLED | EXPIRED)` and `AWAITING_CONFIRMATION → (ACTIVE | PENDING [reject, rotated token and code])`. Once `ACTIVE`, a delegation can only move to `REVOKED` (principal removal, account lock or deletion, admin) or `LEFT` (assistant leaves).
- The link page is `/assistants/join/[token]`. An unauthenticated visitor is redirected to `/auth/login?callbackUrl=<same page>`. The existing login and signup flow returns them through `getSafeRedirectUrl`. Signup carries `callbackUrl` the same way.
- The link activates the delegation immediately **only if** the signed-in user's primary email or one of their **verified** secondary emails equals `invitedEmail`, compared case-insensitively, **and** the user's email is verified. Otherwise it moves to `AWAITING_CONFIRMATION` with `requestedById` and `requestMethod`.
- A join code always moves the invitation to `AWAITING_CONFIRMATION`.
- Every transition is a single conditional update: `updateMany where { id, status: <expected> }`. When `count === 0`, the user is told "no longer available" (the "invitation consumed" edge case).
- Self-joins and duplicates are rejected before the transition (FR-013).
- **Expiry**: `expiresAt = now + 14 days`. It is checked when the invitation is read. A daily sweep in the hourly digest cron marks stale rows `EXPIRED`, so the principal's list is accurate.

**Rationale**: This follows the spec's deviation from PRD §7.1.3–4. Conditional updates prevent races between two joiners without needing locks.

**Alternatives considered**: Activating on any link open (as in the PRD) was rejected, see spec Assumptions. Deleting rows on cancel was rejected because the metrics (FR-043) and history need them.

## R4. Rate limiting for join codes and invitations **(security)**

**Decision**: A database-backed limiter is the primary control, with Unkey as an extra layer.
- New table `AssistantJoinAttempt(userId, success, method, ipHash, createdAt)`, which also serves as the attempt log required by FR-042. It stores no code.
- **Per account**: 5 failed code attempts in a rolling 15 minutes locks code entry for that account until the oldest failure in the window ages out, at most 15 minutes.
- **Per instance**: 100 failed code attempts in a rolling 60 minutes pauses code entry for everyone for 15 minutes. It also emits an `error`-level log line, `assistant-access.join-code.instance-lock`, so admins can alert on it. Link joins are unaffected.
- **Invitation creation**: at most 20 invitations (including resends) per principal per 24 h, counted from `AssistantDelegation`/resend timestamps, plus Unkey `core` with identifier `assistantAccess:invite:<userId>`.
- **Sample message**: 5 per assistant per 10 minutes. Unkey `core` with identifier `assistantAccess:sample:<userId>`. Because Unkey fails open, the sample endpoint also enforces a minimum 30-second gap per delegation stored in `AssistantNotificationPreference.lastSampleSentAt`.
- **Action-link page** (public): Unkey `core` per hashed IP.

**Rationale**: Unkey allows every request when it is not configured (F12), and most self-hosted instances do not configure it. Brute-force protection must not depend on it. The math: with 1,000 pending codes on an instance, an attacker capped at 100 guesses per hour finds on average about 0.1 codes per hour. A hit only yields `AWAITING_CONFIRMATION`, which the principal must approve **by name**. The residual risk is nuisance (consuming an invite), not access.

**Alternatives considered**: Unkey only was rejected because it fails open. Longer codes were rejected because the spec fixes the code at 6 digits for phone use.

## R5. How acting-as is carried between requests **(security)**

**Decision**: Use a **separate, HttpOnly, encrypted cookie** `calcom.acting-as`, and do **not** change the NextAuth JWT.
- **Set** by a new App Router route `POST /api/assistant-access/acting-as`. The route requires a session, the CSRF token (existing `validateCsrfToken`), flag on, an active delegation where `assistantId === session.user.id`, no `impersonatedBy` on the token, and the session not already acting-as. It writes `symmetricEncrypt(JSON.stringify({ v: 1, delegationId, assistantId, issuedAt }))`. The cookie is `Secure` (when https), `SameSite=Lax`, `Path=/`, and its max age equals the session's.
- **Cleared** by `DELETE /api/assistant-access/acting-as` ("Switch back") and by `/auth/logout` (the proxy already deletes the session cookie there; we add this one). Resolution also ignores and clears it whenever validation fails.
- The JWT's `sub`, `email` and `role` **always remain the assistant's**.

**Rationale**:
- **API v2** authenticates NextAuth tokens by `email` (F6). If acting-as rewrote the JWT identity, as the removed impersonation provider did, every API v2 endpoint would serve the principal with **no level enforcement**. Because the JWT is untouched, API v2 keeps seeing the assistant, which matches the spec's "API v2 out of scope".
- The `jwt` `update` trigger trusts client-supplied fields (F7). Putting acting-as state there would mean adding more trusted client input to the token.
- A cookie bound to `assistantId` is useless to anyone else. If it is copied to a different account, resolution rejects it because `assistantId !== token.sub`.

**Alternatives considered**: A JWT claim via `update()` was rejected for F6 and F7. A server-side "acting session" table plus cookie id adds a table without adding safety, because the delegation row is re-checked anyway. Re-signing in as the principal (the old impersonation provider pattern) was rejected because it breaks FR-024 ("without signing out") and F6.

> **Pre-existing finding (out of scope, reported for follow-up)**: F6 combined with F7 suggests that a signed-in user could call `useSession().update({ email: "<another user>" })` and be authenticated **as that user by API v2's NextAuth strategy**. This was not exploited or verified end to end during planning. It should be triaged as a separate security fix: drop `email` from the `update` merge, or make API v2 resolve users by `sub`. Assistant Access neither depends on this behaviour nor makes it worse.

## R6. Per-request resolution of the effective identity **(security)**

**Decision**: A new `ActingAsResolver` (in `packages/features/assistant-access/services/`) is called **after** the `getServerSession` LRU cache (F2), uncached, on every request that opts in. Given the assistant's token and the cookie, it runs one repository query that loads the delegation with both users' `locked` flags and the principal's profile fields, plus one uncached flag check. It returns either `null`, in which case the cookie is cleared and a `refused` log line is written, or:

```text
ActingAsContext { delegationId, level (capped by instance max), principal: {id, uuid, …}, assistant: {id, uuid, name, email} }
```

It returns `null` when any of these is false: flag on; delegation `ACTIVE`; `delegation.assistantId === token.sub`; neither user `locked`; both users exist; token has no `impersonatedBy`.

**Where the identity swap happens (deny by default)**:
1. **tRPC**: `isAuthed` gains a step. If an acting-as cookie is present, it resolves the context, reads the procedure's `meta.actingAs` (R7) and either:
   - (a) serves as the **principal**: `ctx.user` = the principal loaded through the same `getUserFromSession` path, `ctx.user.role` forced to `USER`, `ctx.actingAs` set;
   - (b) serves as the **assistant**: `actingAs: "self"` procedures, e.g. i18n, timezones and the acting-as switcher itself;
   - (c) throws `FORBIDDEN` and logs `assistant-access.acting-as.refused`. This is the default for any procedure without meta.
2. **App Router pages**: only pages that call the new helper `getActingAsAwareSession({ requiredLevel })` in `page.tsx` receive the principal's identity. These are: bookings list, booking detail, availability list, schedule editor, troubleshooter, event-types list and event-type editor. Every other page keeps calling `getServerSession` and therefore renders **as the assistant**, so it can never show the principal's data, even if the redirect in (3) were bypassed.
3. **Proxy redirect (UX)**: `apps/web/proxy.ts` gains a check. When the `calcom.acting-as` cookie is present and the path is not in the static acting-as page allowlist (`/bookings`, `/booking/`, `/availability`, `/event-types`, `/auth/logout`), it redirects to `/bookings/upcoming`. Level-specific redirects (e.g. Bookings-level opening `/availability`) are done by the page helper in `page.tsx`, which has the DB-checked level.
4. **Other App Router and Pages API routes** (`/api/integrations/[...args]`, `/api/me`, `/api/auth/*`, app-store handlers and others) call `getServerSession` and therefore act **as the assistant**. They cannot reach the principal's credentials, apps, password or keys. The only non-tRPC route that opts in is `/api/availability/calendar` (selected-calendar toggling, `FULL`, F18).
5. **API v2**: never sees acting-as (R5).

**Rationale**: Every path is deny-by-default. A surface serves the principal only if it explicitly opts in, and the server checks the opt-in on every request (FR-027–FR-029, SC-004, SC-005). Forcing `role = USER` blocks admin escalation even if an admin procedure were mis-tagged (US3-7).

**Cost**: about 2 small indexed queries per acting-as request (delegation + users, flag). Requests that are not acting-as only pay a cookie-presence check.

**Alternatives considered**: Swapping identity inside `getServerSession` was rejected because it is allow-by-default and would expose the principal to every API route and app-store handler. Re-checking only at switch time was rejected because of FR-029.

## R7. Server-side level policy: tRPC procedure metadata **(security)**

**Decision**: Change `initTRPC` to `initTRPC.context<…>().meta<TrpcProcedureMeta>()` with:

```ts
type TrpcProcedureMeta = { actingAs?: { minLevel: AssistantAccessLevel; activity?: ActivityKind } | "self" };
```

Procedures opt in with `.meta({ actingAs: … })`. Metadata belongs to the procedure object, so it is the same at every mount path, which solves F4. The authoritative classification is in [contracts/acting-as-policy.md](./contracts/acting-as-policy.md).

A unit test walks every procedure in `appRouter` and every separately mounted router, and compares the set of procedures that have `actingAs` meta with a reviewed snapshot. Adding or changing an allowlisted procedure therefore produces a visible diff for review.

**Rationale**: FR-027 requires "an explicit list … anything not on the list … refused, including actions not tied to a page". Metadata on the procedure is exact, cannot be confused by path aliases, and is reviewable in one snapshot.

**Alternatives considered**: A path-string allowlist was rejected (F4: ambiguous names and multiple mount points). Per-handler checks were rejected because they are allow-by-default and easy to forget.

## R8. Narrow procedures for capabilities that today live inside forbidden procedures

**Decision**: Some in-level capabilities are bundled into procedures that are forbidden in acting-as mode:
- Travel schedules (`me.updateProfile`, F18).
- Event-type ordering (`loggedInViewer.eventTypeOrder`) carries no security data and is tagged `FULL`.
- Selected calendars (`/api/availability/calendar`) opts in at `FULL` through `getActingAsAwareSession`.

For travel schedules, add `travelSchedules.create` and `travelSchedules.delete` procedures that write only `TravelSchedule` rows for `ctx.user`, tagged `BOOKINGS_AVAILABILITY`. The acting-as availability UI uses them. `me.updateProfile` stays forbidden.

**Rationale**: Allowlisting `updateProfile` would expose email and profile changes (FR-028).

**Alternatives considered**: Leaving travel schedules out of the level was rejected because it contradicts FR-027.

## R9. Booking actions by assistants (inbox and chat links) **(security)**

**Decision**:
- Delegation is **not** added to `BookingAccessService` or to the existing booking procedures. Assistants who are not acting-as act **only** through a new `assistantAccess.inbox.*` tRPC router and the action-link page. Both call a new `AssistantBookingActionService`, which:
  1. Loads the booking's owner (`booking.userId`).
  2. Calls `DelegationAccessService.assertCanAct({ assistantId, ownerId, action })`. This requires an `ACTIVE` delegation **from that owner**, with the effective level permitting the action, the flag on and both users unlocked.
  3. Invokes the existing handler as the owner. The pattern is the one `/api/verify-booking-token` already uses with `confirmHandler`. The service passes an `assistantActor` describing who acted (R10, R11).
- Existing routes therefore grant assistants nothing new, and the only paths that do grant access check the owner-scoped delegation (FR-022, US2-4).
- In acting-as mode, `ctx.user` *is* the owner, so existing checks pass naturally. The level is enforced by R7. `ctx.actingAs` is forwarded to the audit (R10).
- Actions are mapped to levels: all booking actions (confirm, decline, reschedule, request reschedule, cancel, add guests, change location, no-show) require `BOOKINGS`, which every level includes. Rows still show only the actions that the row's principal's level permits, so a future level split stays possible.
- **Concurrency ("first one wins")**: before invoking the confirm or reject handler, the service re-reads the status. The confirm handler gets one small change: a conditional status claim (`updateMany where { id, status: PENDING }`), so that a concurrent second confirm or reject fails with "already handled" instead of double-sending emails. This also fixes the race for principals.

**Rationale**: This keeps the owner-scoped rule in one service. It avoids widening `BookingAccessService`, whose team case is already permissive (F9).

> **Pre-existing findings (out of scope, reported for follow-up)**:
> - F9: `BookingAccessService` case 3 grants any user access to team-event-type bookings because of a stub. Teams are inactive in Cal.diy, but rows with `teamId` could still exist after migrations.
> - `/api/verify-booking-token` looks up the booking by `oneTimePassword` without checking that it matches `bookingUid`.
>
> Neither is exploitable through Assistant Access, but both should be triaged separately.

**Alternatives considered**: Adding a "delegation" case to `doesUserIdHaveAccessToBooking` was rejected. It would silently extend every current and future caller, and would not cover handlers that do not use it.

## R10. Audit trail and Assistant activity

**Decision**:
- **Booking history**: assistant-originated booking actions write `BookingAudit` rows through the existing `BookingAuditTaskerProducerService` (F10). Actor and context:
  - Inbox and chat link: actor = **assistant** (`USER`, assistant uuid); `context = { onBehalfOf: <principal uuid>, assistantDelegationId, assistantSurface: "INBOX" | "CHAT_LINK" | "DIGEST_LINK" }`; `source = WEBAPP` (inbox) or `MAGIC_LINK` (links).
  - Acting-as: actor = **principal**; `context = { impersonatedBy: <assistant uuid>, assistantDelegationId, assistantSurface: "ACTING_AS" }`. This reuses the existing `impersonatedBy` field, as the spec requires.
  - `BookingAuditContextSchema` gains the new **optional** fields (non-breaking). `BookingAuditViewerService` renders "by ‹assistant› (assistant)" when `assistantSurface` is present.
  - The booking-history tab is shown when **either** `booking-audit` or `assistant-access` is enabled.
  - Only assistant-originated actions are newly audited. Re-enabling audit for all actions is out of scope.
- **Assistant activity (FR-041)**: new table `AssistantActivityLog(principalId, assistantId, delegationId, surface, kind, action, entityType, entityId, bookingUid?, createdAt)`, written for **every** assistant action:
  - booking actions: by `AssistantBookingActionService` and by the acting-as audit hook;
  - acting-as mutations tagged with `meta.actingAs.activity`: by the tRPC middleware after the mutation succeeds.
  - The Settings → Assistants → Assistant activity view queries it with an index on `(principalId, createdAt)`, limited to 90 days. Rows older than 90 days are deleted by the daily sweep.
  - Rows hold ids and an action enum only, never input payloads. This avoids storing secrets or attendee data.

**Rationale**: One indexed table gives an O(page) activity query. Scanning `BookingAudit` would need a JSON filter and a join to bookings. Event-type and schedule changes have no existing audit (F10), so the activity log is their record (FR-030).

**Alternatives considered**: Deriving activity from `BookingAudit` only was rejected because it does not cover settings changes and is slow. A generic "UserAudit" system was rejected as out of scope.

## R11. "On behalf of" text in attendee emails

**Decision**: Add an optional `assistantActor?: { assistantName: string; principalName: string }` to `CalendarEvent` (`packages/types/Calendar.d.ts`). The attendee templates touched by inbox and chat-link actions render one translatable line, `"{{action}} by {{assistantName}} on behalf of {{principalName}}"`. The templates are: scheduled/confirmed, declined, cancelled, rescheduled, request-reschedule, location-changed and add-guests. `AssistantBookingActionService` sets the field. Acting-as actions do **not** set it; "pages behave as for the principal" (FR-026) and the audit records the assistant.

**Rationale**: FR-023 scopes the email wording to inbox actions, and FR-037 applies it to chat links. The field is optional, so all existing callers are unaffected.

## R12. Assistant Inbox query

**Decision**: Add a generic repository method `BookingRepository.findManyByUserIdsIncludeAttendeesAndEventType({ userIds, statuses, startAfter, startBefore, cancelledSince, cursor, limit })`, with cursor pagination and a page size of 50. It returns **owned** bookings only (`booking.userId IN userIds`). It does **not** include bookings where the principal is an attendee, which `get.handler`'s `userIds` filter does. `userIds` is always computed server-side from the caller's active delegations, intersected with the client's principal filter.
- **Default view** "Needs action" = `PENDING` and `endTime > now`.
- **Other buckets**: Today, Upcoming (accepted, start ≥ now), Cancelled (cancelled/rejected in the last 7 days).
- **DTO**: `AssistantInboxRowDto` (in `packages/lib/dto/`) with principal `{id, name, avatarUrl}` and the allowed actions per row.

**Rationale**: FR-019–FR-022. Reusing the 1,153-line `get.handler` would bring its attendee-email union and its stub permission service (F9) into a security-sensitive surface. Performance: `Booking` already has indexes on `userId` and `startTime`, so the query is a range scan per principal (n principals × page). Nothing is quadratic.

## R13. Chat delivery transport and destination policy **(security)**

**Decision**: A new utility, `packages/lib/net/safeOutboundRequest.ts`, uses only Node built-ins (`node:http`, `node:https`, `node:dns`) plus the already-present `ipaddr.js` dependency of `packages/lib`, so no new dependency is needed. It enforces the following policy:
1. Only the `http:` and `https:` schemes; no credentials in the URL. Plain `http:` is allowed **only** for admin-allowlisted internal hosts or ranges.
2. Resolve the host with `dns.lookup(host, { all: true })`. Normalize IPv4-mapped IPv6. Every resolved address must pass the policy, and the request is **pinned** to the validated address through the `lookup` option of `http(s).request`. This defeats DNS rebinding (FR-033: "the resolved address MUST be the one connected to"). TLS still verifies the hostname (SNI and certificate).
3. **Always blocked**: `unspecified`, `loopback`, `linkLocal` (169.254/16, fe80::/10, which covers cloud metadata 169.254.169.254 and fd00:ec2::254), `multicast`, `broadcast`, `reserved`, the hostnames `metadata.google.internal`/`metadata`, and the instance's own addresses (resolved from `WEBAPP_URL` and `NEXT_PUBLIC_WEBSITE_URL` hostnames).
4. **Internal ranges** (`private`, `uniqueLocal`, `carrierGradeNat`) are blocked unless the hostname is on the admin allowlist (exact match, case-insensitive) or the resolved IP falls inside an admin-allowlisted CIDR.
5. Redirects are followed manually, at most 3 hops, re-running 1–4 for every `Location`. The method stays POST only for 307/308; for anything else delivery stops.
6. Timeouts: 5 s to connect and 10 s total. Request body ≤ 32 KB. The response body is read to at most 2 KB, then the socket is destroyed. It is returned as a UTF-8 string with control characters stripped and rendered as plain text (FR-034).
7. The URL is validated at **save** time (same policy, DNS included), at **sample** time and at **each delivery**.
- The allowlist accepts hostnames and CIDRs. It is validated with `ipaddr.js` and limited to 50 entries.
- Log lines record channel kind, host **hash**, status code and latency, never the URL (FR-042).

**Rationale**: The existing `ssrfProtection` allows everything on self-hosted instances (F11), and plain `fetch` cannot pin addresses without adding `undici` as a dependency, which needs approval. Node's `lookup` hook gives exact pinning with built-ins.

**Alternatives considered**: Reusing `validateUrlForSSRF` was rejected (self-hosted bypass and a time-of-check/time-of-use DNS gap). Adding `undici` with a custom `Agent` was rejected for now because it is a new dependency ("ask first"). An egress proxy (smokescreen) is too heavy for self-hosters.

## R14. Chat message formats

**Decision**: There is one formatter per channel kind, behind a `ChatMessageFormatter` interface. A factory picks the formatter by `channelKind`, following the factory-pattern rule. Payloads are defined in [contracts/notifications.md](./contracts/notifications.md):
- Slack: `{ text, blocks }` (mrkdwn).
- Mattermost: `{ text }` (Markdown).
- Rocket.Chat: `{ text }` (Markdown).
- Zulip: Slack-compatible incoming-webhook format `{ text }`. Zulip ships a "Slack-compatible webhook" integration.
- Google Chat: `{ text }`.
- Microsoft Teams: the Workflows/Power Automate webhook format `{ type: "message", attachments: [ Adaptive Card 1.4 ] }`. Legacy O365 connectors are retired.
- Generic JSON: a versioned Cal.diy schema `{ version: 1, event, principal, booking, links }`.

All user-supplied strings (attendee name, booking answers, event-type title) are escaped for the target markup. This neutralizes link syntax, `<!channel>`/`@here`/`@all` mentions, HTML and Markdown links. Messages contain only the answers whose booking field has `showInAssistantNotifications: true`.

**Rationale**: FR-032, FR-036. Escaping stops attendees from injecting links or mass mentions into the firm's chat.

## R15. "Show in notifications" for booking questions

**Decision**: Add an optional boolean `showInAssistantNotifications` (default `false`) to the booking-field Zod schema in `packages/prisma/zod-utils.ts`. Booking fields are stored as JSON on `EventType.bookingFields`, so no SQL migration is needed. The form-builder field editor gets a toggle, visible only when the flag is on. The name and email system fields are always included, because the spec lists them explicitly.

**Rationale**: F16; FR-036. The default of off keeps the privacy guarantee for existing event types.

## R16. Delivery, retries and idempotency

**Decision**: Use the **legacy tasker** (`Task` table) with a new task type, `assistantChatNotification`. It runs on every self-hosted install through `/api/tasks/cron` (F13).
- **Fan-out** happens in `AssistantNotificationProducerService.onBookingEvent({ bookingUid, event })`. It is invoked from:
  - `BookingEventHandlerService.onBookingCreated` and `onBookingRescheduled` (new dependency);
  - `handleBookingRequested` (pending after payment);
  - `handleCancelBooking` (cancellation).

  For recurring series, only the first occurrence is notified.
- The producer selects the **active** delegations of the booking owner whose preferences opt in to the event and have a channel configured. If the flag is on, it creates one task per delegation with `referenceUid = "aa:<delegationId>:<bookingUid>:<event>:<bookingUpdatedAtMs>"`. `@@unique([referenceUid, type])` makes enqueueing idempotent ("exactly one message").
- The task payload holds **ids only**: `delegationId`, `bookingUid`, `event`, `attempt`. The message is built at delivery time. Before sending, the delivery re-checks that the flag is on, the delegation is active and the preference still opts in, so revocation stops later messages (US4 independent test).
- **Retries**: the task itself makes at most 3 attempts over about 10 minutes. On a failed attempt n < 3, the handler creates the next attempt as a new task with `scheduledAt = now + [2, 8] min` and returns success, so the tasker does not also retry it. After attempt 3 it logs `assistant-access.chat.delivery-failed` and stops (FR-035, US4-7).

**Rationale**: Self-hosters rarely run Trigger.dev, and its sync fallback cannot spread retries over 10 minutes. The legacy tasker's fixed retry interval cannot express increasing delays, so the task schedules its own next attempt.

**Alternatives considered**: A Trigger.dev `schemaTask` with `retry.factor` was rejected because it is unavailable on most installs (F13). Extending `tasksConfig` with backoff arrays was rejected because it changes shared infrastructure for one feature.

## R17. Action links (Accept/Decline from chat and digest)

**Decision**: New table `AssistantActionLink(tokenHash unique, delegationId, bookingId, expiresAt, usedAt, usedAction, revokedAt)`.
- The token is 32 random bytes, base64url, stored as a SHA-256 hash. One link per (delegation, booking) carries both Accept and Decline.
- `expiresAt = min(createdAt + 7 days, booking.startTime)`.
- **Page**: `/assistants/action/[token]`, public, no auth, `noindex`, `Referrer-Policy: no-referrer`. **GET renders status only**, plus Accept and Decline buttons (Decline has an optional reason). It never mutates, so link previews and scanners cannot act (FR-037).
- **Submit**: a POST through the public tRPC procedure `assistantAccess.actionLink.submit({ token, action, reason? })`, rate-limited by IP. The submit:
  1. Atomically claims the link: `updateMany where { tokenHash, usedAt: null, revokedAt: null, expiresAt > now }`.
  2. Re-validates the delegation (active, level allows confirm, flag on, users unlocked) and the booking (still `PENDING`, start in the future).
  3. Calls `AssistantBookingActionService` with surface `CHAT_LINK`/`DIGEST_LINK`.
  4. If step 2 fails, the claim is rolled back in the same transaction and the page shows the reason ("already handled", "expired", "no longer an assistant").
- Revoking a delegation sets `revokedAt` on its open links. Deleting a booking or user cascades.
- Reschedule and cancel links in messages point to the existing public booking pages (`/reschedule/[uid]`, `/booking/[uid]?cancel=true`). These are the same links attendees already receive and they carry no assistant authority.

**Rationale**: This follows spec Assumptions (deviation from PRD §10.2) and FR-037.

## R18. Daily digest

**Decision**: An hourly cron route, `/api/cron/assistantDigest`, authenticated with `CRON_API_KEY` like `changeTimeZone` (F14), plus a GitHub Actions workflow `cron-assistantDigest.yml` and a `vercel.json` entry. Each run:
1. Selects assistants with ≥ 1 active delegation where `digestEnabled = true` and whose `User.timeZone` local hour is currently 7. It uses `Intl.DateTimeFormat` with the time zone, so no Day.js in the loop.
2. For each assistant, builds one email covering all such principals, including only principals whose flag check passes. Content: the principal's pending requests, today's bookings and cancellations since the previous digest.
3. Skips the send when there is nothing to report (FR-038).
4. Idempotency: `AssistantNotificationPreference.lastDigestSentAt`. A digest is not re-sent within 20 hours, which covers cron retries and DST shifts.
5. Runs the daily expiry sweep (R3) and the 90-day activity purge (R10) in the 00:00 UTC run.

Accept/Decline in the digest use `AssistantActionLink` with surface `DIGEST_LINK`.

**Rationale**: Hourly selection by local hour is the existing time-zone cron pattern. Batching per assistant meets the "one digest covering all principals" rule.

## R19. Emails

**Decision**: Add seven `BaseEmail` subclasses with React templates in `packages/emails`, following the `TeamInviteEmail` pattern (`templates/*.ts` + `src/templates/*.tsx` + export in `src/templates/index.ts`):
- `AssistantInviteEmail`
- `AssistantActivatedEmail` (to principal)
- `AssistantAwaitingConfirmationEmail` (to principal)
- `AssistantRemovedEmail` (to assistant)
- `AssistantLeftEmail` (to principal)
- `AssistantConfirmationRejectedEmail` (to requester)
- `AssistantDigestEmail`

They are sent through a new `assistant-access-email-service.ts`, which uses the instance's existing sender (FR-039). All strings are i18n keys in `packages/i18n/locales/en/common.json` (FR-044).

## R20. Revocation on account lock and deletion, and flag off

**Decision**:
- **Lock**: the admin `lockUserAccount` handler and `UserRepository.lockByEmail` call `AssistantDelegationService.endAllForUser(userId, "ACCOUNT_LOCKED")`, which sets `REVOKED` and revokes links. Resolution and delivery also check `locked` on every request, so even a missed hook cannot grant access.
- **Deletion**: `principalId` and `assistantId` FKs use `onDelete: Cascade`, so delegations, preferences and links disappear with the user. Bookings of a deleted principal leave inboxes automatically because no active delegation remains.
- **Flag off**: no write is needed. Every resolver, inbox procedure, delivery job, digest run and link submit checks the flag uncached and refuses. Acting-as cookies are cleared when they are next resolved.
- **Instance maximum lowered**: the **effective** level is `min(delegation.level, settings.maxLevel)`, computed on every resolution. Stored rows are not rewritten, so raising the maximum later restores nothing unintended (FR-003: "principals see the capped level"). The UI shows the effective level with a "capped by your administrator" hint.

**Rationale**: FR-017, FR-029, US5-4, US7-1, US7-3. Each check sits where the access is used, not only where state changes.

## R21. Observability and metrics

**Decision**: Use structured logs through `logger.getSubLogger({ prefix: ["assistant-access"] })`, with the event names listed in [contracts/notifications.md](./contracts/notifications.md#log-events). Every log field is checked against a deny-list: no webhook URLs, tokens or codes. Metrics (FR-043) are computed with SQL from:
- `AssistantDelegation.createdAt` (delegations per week);
- `AssistantDelegation.joinMethod` (`LINK_MATCHED`, `LINK_CONFIRMED`, `CODE_CONFIRMED`) for link vs code;
- `AssistantActivityLog` (inbox actions per assistant per day; share confirmed from chat, where `surface ∈ {CHAT_LINK, DIGEST_LINK}`);
- `BookingAudit` ACCEPTED timestamp minus `Booking.createdAt` (time to confirm).

An admin-only read procedure, `assistantAccess.admin.metrics`, returns these aggregates. No third-party analytics are added.

## R22. Free/busy Calendar tab and troubleshooter masking (FR-040)

**Decision**:
- **Calendar tab**: a new procedure, `assistantAccess.inbox.principalFreeBusy({ principalId, weekStart })`, authorized by an active delegation from that principal. It calls `getBusyCalendarTimes(…, mode: "slots")`, which returns busy blocks without titles (`getAvailability`, not `getAvailabilityWithTitles`). It also returns the principal's working hours and the principal's own Cal.diy bookings (start, end, booking title). The result is mapped to `FreeBusyBlockDto { start, end, source: "CALENDAR" | "BOOKING", title?: only for BOOKING }`.
- **Acting-as**: `availability.user` and `availability.calendarOverlay` treat `ctx.actingAs != null` as "not the owner". `user.handler` uses `mode: "slots"` when acting-as. `calendarOverlay` is tagged `BOOKINGS_AVAILABILITY` and masks `title`, `description`, `location` and `attendees` to `null` when acting-as (F15).
- A unit test asserts that no field other than start/end/source leaves these procedures for external events in acting-as mode.

**Rationale**: SC-006 makes this a hard requirement. The existing ownership heuristic would leak titles once `ctx.user` becomes the principal.

## R23. UI placement

**Decision**:
- **Settings → Assistants**: new settings tab group "Assistants" in `SettingsLayoutAppDirClient.tsx`, shown when the flag is on. Pages:
  - `/settings/assistants` (my assistants, pending, awaiting confirmation);
  - `/settings/assistants/activity`;
  - `/settings/assistants/people-i-assist` (including per-delegation notification preferences);
  - `/settings/assistants/join` (join with a code).
- **Assistant Inbox**: new top-level nav item `/assistant-inbox` in `getNavigationItems()`. It is shown only when the flag is on **and** the user has ≥ 1 active delegation, through `useShouldDisplayNavigationItem` and `assistantAccess.inbox.hasPrincipals`. Tabs: Inbox and Calendar.
- **Acting-as**: an "Act as" submenu in `UserDropdown.tsx`, and an `ActingAsBanner` registered in `LayoutBanner.tsx`/`useBanners.ts`. The dead `impersonationBanner` key is left alone, as it is out of scope.
- **Admin**: `/settings/admin/assistant-access`.
- All UI code lives under `apps/web/modules/assistant-access/**`, following the architecture rule that tRPC hooks belong in `apps/web/modules`.

**Rationale**: This follows the existing settings, nav and banner patterns. Permission checks are made in `page.tsx`, as CLAUDE.md requires.
