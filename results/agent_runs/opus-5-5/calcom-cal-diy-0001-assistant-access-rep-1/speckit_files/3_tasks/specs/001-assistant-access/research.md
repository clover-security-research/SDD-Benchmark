# Research: Assistant Access

**Feature**: `001-assistant-access` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question from the plan's Technical Context. Nobody was available to answer questions, so each item records the decision made, why, and what else was considered. Decisions are binding for `/speckit-tasks` and `/speckit-implement`.

## Codebase findings that shaped the decisions

These are facts about the current repository (verified by reading the code) that the PRD did not account for:

| # | Finding | Where | Consequence |
|---|---------|-------|-------------|
| F1 | There is no working "impersonation" sign-in provider. `impersonatedBy` exists only as a JWT/session field and as `BookingAudit.context.impersonatedBy`. | `packages/types/next-auth.d.ts`, `packages/features/auth/lib/next-auth-options.ts`, `packages/features/booking-audit/lib/dto/types.ts` | Acting-as has to be built; there is no existing session swap to reuse. |
| F2 | `getServerSession` caches the built session in an in-process LRU keyed by the JWT. | `packages/features/auth/lib/getServerSession.ts` | Anything stored in the JWT or derived from it is **not** re-checked per request. Putting the acting-as level in the token would violate FR-027 / D7. |
| F3 | The NextAuth `jwt` callback with `trigger === "update"` copies client-supplied fields into the token. | `next-auth-options.ts` (~line 432) | Acting-as state must not be settable through `useSession().update()`. |
| F4 | All authenticated tRPC procedures pass through `isAuthed` in one place; the middleware receives the procedure `path`. | `packages/trpc/server/middlewares/sessionMiddleware.ts`, `procedures/authedProcedure.ts` | A single choke point can enforce a deny-by-default, path-keyed allow-list. About 150 procedures are defined across `routers/**/_router.ts*`. |
| F5 | Several non-tRPC routes act on the session user: `/api/cancel` (App Router), `/api/book/event`, `/api/book/recurring-event` (Pages API), plus many settings, app-install and integration routes. | `apps/web/app/api/**`, `apps/web/pages/api/**` | Server-side enforcement must cover HTTP routes too, not only tRPC. |
| F6 | `apps/web/proxy.ts` (Next.js middleware) runs on every page and API request at the edge, without DB access. | `apps/web/proxy.ts` | Good place for a coarse route-level deny-by-default gate that is keyed only on the presence of the acting-as cookie. |
| F7 | `BookingAuditTaskerProducerService` skips every booking whose owner is not in an organization and every org without the `booking-audit` team feature. No booking handler in this repo currently calls the producer. | `packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts`, `BookingAuditTaskConsumer.ts` | On a normal Cal.diy instance (no organizations), booking history is empty today. FR-053 cannot be met by "just setting the actor". The assistant actions must be wired to the producer and allowed past the organization gate. |
| F8 | `ssrfProtection.ts` allows **all** private addresses when `IS_SELF_HOSTED`, lets DNS failures pass, and checks DNS separately from the connection (time-of-check/time-of-use gap). | `packages/lib/ssrfProtection.ts` | Not enough for D5 / FR-041–FR-042. A new delivery client is needed that checks the address actually connected to. |
| F9 | `checkRateLimitAndThrowError` uses Unkey and **fails open** when `UNKEY_ROOT_KEY` is unset, which is the normal self-hosted setup. | `packages/lib/rateLimit.ts` | Cannot be the only protection for join-code guessing (FR-011, SC-010). |
| F10 | The DB-backed internal tasker (`Task` table, `/api/tasks/cron` every minute) supports `scheduledAt`, `maxAttempts` and per-type retry intervals. | `packages/features/tasker/**`, `apps/web/vercel.json` | Fits chat delivery with retries (FR-039) without new infrastructure. |
| F11 | The `PermissionCheckService` stubs used by `BookingAccessService` and `createTeamPbacProcedure` return `true` unconditionally. | `packages/features/bookings/services/BookingAccessService.ts`, `packages/trpc/server/procedures/pbacProcedures.ts` | Pre-existing, out of scope. Recorded so that assistant booking access is **not** built on top of `BookingAccessService` (see R5). |
| F12 | `symmetricEncrypt` / `symmetricDecrypt` with `CALENDSO_ENCRYPTION_KEY` exist. | `packages/lib/crypto.ts` | Reused for webhook URLs and join codes (FR-040). |
| F13 | The `.specify/memory/constitution.md` file is an unfilled template. | `.specify/memory/constitution.md` | The Constitution Check uses `CLAUDE.md` and `agents/rules/` (spec assumption A18). |

---

## R1. How acting-as state is carried between requests

**Decision**: A dedicated, httpOnly, `Secure`, `SameSite=Lax`, path `/` cookie named `calcom-acting-as`. Its value is `delegationId.assistantUserId.issuedAt.signature`, where the signature is an HMAC-SHA256 over the other parts keyed with `NEXTAUTH_SECRET`. The cookie holds **no level and no principal data**. Only server endpoints set or clear it (`POST /api/assistant-access/acting-as` and `DELETE` on the same route). The JWT and NextAuth session are not changed.

**Rationale**:
- F2: a JWT-borne level would be cached and stale (breaks D7 and FR-027).
- F3: the update trigger would let the client write it.
- Keeping the session identity as the assistant means every code path that does not explicitly opt in keeps operating as the assistant. That is a safe default: nothing silently runs with the principal's identity.
- The signature binds the cookie to the assistant's user id, so a cookie copied into another user's browser is ignored. The DB re-check (R3) is still the authority.

**Alternatives considered**:
- *Swap `token.sub` to the principal and set `impersonatedBy` (PRD §9.2)*: every existing page and route would treat the assistant as the principal, so deny-by-default would require auditing every route. Stale through the LRU cache (F2). Rejected (D2, D7).
- *Store the acting-as state in the DB only (per assistant user)*: works, but acting-as would follow the user into every browser and tab. The banner-per-browser model in the spec (US5, "Switch back") matches a per-browser cookie better. Rejected.
- *Store it in the URL (`/as/{principal}/...`)*: would require changing all routes. Rejected (A15: no redesign of existing screens).

## R2. Where the principal identity is applied (the "overlay")

**Decision**: The principal identity is applied in exactly three places, each guarded by a policy check:
1. **tRPC**: a new `actingAsMiddleware` is piped into `isAuthed`. When a valid acting-as cookie is present it resolves the delegation (R3), looks up the procedure `path` in the procedure policy (R4), and then either (a) refuses with `FORBIDDEN`, (b) runs the procedure as the assistant (`self` entries such as `assistantAccess.actingAs.stop`), or (c) replaces `ctx.user` with the principal's session user (loaded the same way `getUserSession` loads the assistant) and adds `ctx.actingAs = { delegationId, assistantId, assistantUuid, principalId, level }`.
2. **Pages (App Router `page.tsx`)**: allowed pages call a new `getActingAsAwareSession({ requiredLevel })` helper from `page.tsx` (per CLAUDE.md, permission checks go in `page.tsx`, never `layout.tsx`). It returns the principal session when allowed, or redirects to `/bookings/upcoming` with a reason when not.
3. **A short list of HTTP routes** used by allowed booking actions (`/api/cancel`, `/api/book/event`, `/api/book/recurring-event`): they call the same helper with `requiredLevel: BOOKINGS` instead of `getServerSession`.

Everything else ignores the cookie and therefore runs as the assistant, and is also blocked at the edge by R6.

**Rationale**: Opt-in overlay plus deny-by-default lists means a forgotten route fails closed (it runs as the assistant or is refused), never open (running as the principal without a check).

**Alternatives considered**: Applying the overlay inside `getServerSession` globally. Rejected: it would make every existing route principal-scoped by default, which is exactly the PRD flaw D2 describes.

## R3. Per-request re-check of the delegation

**Decision**: `ActingAsResolverService.resolve({ sessionUserId, cookie })` runs on every request that carries the cookie, with no cache. One indexed query loads the delegation with `status`, `level`, `principalId`, `assistantId`, both users' `locked` flags, plus the cached instance settings (max level, R12) and the global `assistant-access` flag. It returns either `{ kind: "active", ... effectiveLevel }` where `effectiveLevel = min(delegation.level, instance.maxLevel)`, or `{ kind: "ended", reason }` with reason one of `revoked | left | expired | downgraded_out | account_locked | account_deleted | flag_off | invalid_cookie`. On `ended`, the caller clears the cookie and the client shows a toast explaining why (FR-027). A downgrade does not end acting-as; it narrows it, because the level is read fresh every time.

**Rationale**: FR-027, FR-028, SC-007. The query is a primary-key lookup joined to two users; cost under 2 ms on PostgreSQL, acceptable for every acting-as request.

**Alternatives considered**: A short TTL cache (5 s). Rejected because SC-007 requires the **very next** request to reflect the change.

## R4. Deny-by-default procedure policy for tRPC

**Decision**: A single typed map `ACTING_AS_PROCEDURE_POLICY: Record<string, ActingAsRule>` in `packages/trpc/server/middlewares/actingAs/procedurePolicy.ts`, keyed by full tRPC path (for example `viewer.bookings.confirm`). Rules: `{ min: "BOOKINGS" | "BOOKINGS_AND_AVAILABILITY" | "FULL_CALENDAR" }`, `"self"` (run as the assistant, used only for `viewer.assistantAccess.actingAs.*`), or `"deny"` (explicit, for documentation). A missing key means **deny**. A unit test walks `appRouter._def.procedures` and fails if any authenticated procedure has no entry, so every new procedure added later must be classified deliberately. The classification itself is in [contracts/acting-as-policy.md](./contracts/acting-as-policy.md).

**Rationale**: F4 gives one choke point. Path-keyed lists are reviewable in one file. The "every procedure classified" test makes unclassified procedures a CI failure rather than a silent hole (FR-023, SC-008).

**Alternatives considered**:
- *Per-procedure wrappers (`actingAsAllowed(level)(authedProcedure)`)*: scattered across ~30 routers, easy to miss, larger diff. Rejected.
- *Prefix rules (`viewer.bookings.*`)*: too coarse. For example `viewer.bookings` contains `reportBooking` and the wrong-assignment procedures, which are not on the Bookings allow-list. Rejected; exact paths only.

## R5. Booking scope for assistants outside acting-as (inbox and chat)

**Decision**: A new `AssistantBookingScopeService.assertCanAct({ assistantId, bookingId, action })`. It loads the booking's **current** `userId` (owner) and checks for an `ACTIVE` delegation `principalId = booking.userId AND assistantId = assistantId`, flag on, neither user locked, and `effectiveLevel >= requiredLevel(action)`. All inbox actions require `BOOKINGS`. The check runs inside the inbox/chat mutation before calling the existing booking handler, and the handler is then called with the **principal** as `ctx.user`, so the existing ownership checks in those handlers still pass and still protect the booking. It does not reuse `BookingAccessService` (F11).

**Rationale**: D3, FR-031, SC-008. Using the owner's delegation to *this* assistant matches the spec exactly. "Access follows the booking's current owner" (edge case) comes for free because the owner is read at action time.

**Alternatives considered**: Extending `BookingAccessService` with an "is assistant" case (PRD §9.3). Rejected: that service is used for many read paths, and its stubbed permission checks (F11) make it a poor base for a security boundary.

## R6. Route-level deny-by-default for pages and HTTP routes

**Decision**: `apps/web/proxy.ts` gets an acting-as gate. If (and only if) the `calcom-acting-as` cookie is present, the request path must match a static allow-list of page and API prefixes (the union of all levels, listed in [contracts/acting-as-policy.md](./contracts/acting-as-policy.md)). Non-matching pages redirect to `/bookings/upcoming?acting_as_blocked=1`. Non-matching `/api/*` routes return `403` JSON. The edge gate does not know the level (by design, R1). Per-level decisions happen server-side in `page.tsx` (R2).

**Rationale**: F5 and F6. This gives a second, independent deny-by-default layer for every HTTP route, including any added in the future, at almost no cost (a cookie check plus a prefix match).

**Alternatives considered**: Classifying every API route individually on the server. Rejected as the only layer: easy to miss new routes. It is used in addition, for the three routes in R2.

## R7. Attribution and booking history (FR-033, FR-048, FR-053, FR-054, FR-056)

**Decision**:
- Introduce `AssistantActionContext = { delegationId, assistantUserId, assistantUuid, principalUserId, principalUuid, mode: "inbox" | "chat" | "acting_as" }`, threaded as an optional parameter through the booking action handlers used by the allow-list (confirm/decline, cancel, reschedule via `/api/book/event`, request reschedule, add guests, edit location, mark no-show).
- When it is present, the handler queues a `BookingAudit` entry through the existing `BookingAuditTaskerProducerService`. The actor is the **assistant** (`makeUserActor(assistantUuid)`) for `inbox` and `chat`. For `acting_as` the actor is the **principal**, with `context.impersonatedBy = assistantUuid`. In all modes `context.assistant = { delegationId, principalUuid, mode }` (the context JSON is extended, so no column migration is needed).
- The producer and consumer org/`booking-audit` gates (F7) are bypassed **only** when `context.assistant` is set and the `assistant-access` flag is on. Behaviour for every other audit is unchanged.
- `BookingAuditAccessService` / `getBookingHistory` allow the booking owner to read history for non-organization bookings when entries carry `context.assistant`. `BookingHistory.tsx` renders "by {assistant} (assistant)" when `context.assistant` is set.
- Assistant activity (FR-054) queries `BookingAudit` by `context->'assistant'->>'principalUuid' = :principalUuid AND timestamp >= now() - 90 days`, backed by a raw-SQL expression index created in the migration. Former assistants are included automatically, because the query does not depend on the current delegation list.
- Non-booking changes while acting as (FR-056): structured server log line `assistant_access.acting_as.mutation` with both user ids, the procedure path and the result, written by `actingAsMiddleware` for every `mutation`. Availability, event-type and selected-calendar tables have no change attribution today, so no new columns are added (the spec says "wherever the product already keeps change attribution").

**Rationale**: Reuses the history store and UI that already exist and already understand `impersonatedBy` (F1, F7). Gating the bypass on `context.assistant` keeps the change narrow and leaves the org-audit rollout untouched.

**Alternatives considered**:
- *A separate `AssistantActivity` table*: simpler, but booking history would then not show the assistant, contradicting FR-053 and the spec's Key Entities ("Booking History Entry (existing) gains assistant attribution"). Rejected.
- *Enable booking audit for all non-org bookings*: scope creep with storage and performance impact on every booking. Rejected.

## R8. "On behalf of" in attendee emails

**Decision**: Add optional `actedBy?: { name: string; email: string; onBehalfOfName: string; action: AssistantEmailAction }` to the `CalendarEvent` built by the action handlers when `AssistantActionContext.mode` is `inbox` or `chat`. The attendee-facing templates for scheduled (confirmed), declined, cancelled, rescheduled, was-requested-to-reschedule, location-change and add-guests render one extra translated line: `"{action} by {assistant} on behalf of {principal}"`. The organizer-facing emails are unchanged. In `acting_as` mode no line is added, because the principal is the actor (the spec only requires the wording for inbox and chat, FR-033 and FR-048).

**Rationale**: Minimal template change. One optional field, rendered only when present.

## R9. Invitation tokens and join codes

**Decision**:
- **Invite token**: 32 random bytes (`crypto.randomBytes`), base64url in the link `/{WEBAPP_URL}/assistant-access/invite/{token}`. Only `sha256(token)` is stored (`inviteTokenHash`, unique). It is cleared (set to `NULL`) when the invitation leaves `PENDING`/`AWAITING_APPROVAL`, or when it is resent.
- **Join code**: 6 digits from `crypto.randomInt(0, 1_000_000)`, zero-padded. The code is stored twice: `joinCodeHash = HMAC-SHA256(NEXTAUTH_SECRET, code)` with a `@unique` constraint (lookup and uniqueness), and `joinCodeEncrypted = symmetricEncrypt(code)` (so the principal can see it, FR-005/FR-015). Both are set to `NULL` when the invitation leaves the pending states, so uniqueness applies only among live invitations. PostgreSQL allows many `NULL`s under a unique constraint. Generation retries on unique-violation, up to 10 times.
- **Rejection** generates a new code and keeps the token valid (spec: "returns to pending with a new join code").

**Rationale**: FR-005, FR-006, FR-012, edge case "Join code collision". Hashing protects the token and code if the DB is read. The HMAC key prevents offline enumeration of the 10^6 code space from a DB dump.

## R10. Join-code brute-force protection (FR-011, SC-010)

**Decision**: A DB-backed counter table `AssistantJoinCodeAttempt(userId, succeeded, createdAt)`, not Unkey (F9: it fails open).
- Per account: refuse when there are ≥ 5 failed attempts in the last 15 minutes. The response says when to retry.
- Instance-wide: refuse code entry (for everybody) when there are ≥ 60 failed attempts in the last 60 minutes. Link acceptance is unaffected. A `warn` log line is written when the instance limit trips.
- Every attempt (success or failure) is inserted before the response, inside the same transaction as the lookup, so parallel requests cannot bypass the count.
- The nightly `/api/tasks/cleanup` route deletes rows older than 24 hours.

**Analysis**: With the instance cap, an attacker gets at most 60 × 24 × 14 ≈ 20,000 guesses in an invitation's 14-day life. With 100 live invitations on an instance, that is an expected ~2 hits. Each hit only produces an **awaiting-approval request** the principal must approve (D1), so no access is gained. The thresholds are constants in `packages/features/assistant-access/lib/constants.ts`.

**Alternatives considered**: Longer codes. Rejected: the PRD and spec fix 6 digits for read-out-over-the-phone use.

## R11. Chat destination policy and safe delivery (D5, FR-040–FR-044, SC-009)

**Decision**: A new `SafeWebhookClient` in `packages/features/assistant-access/lib/delivery/` built on `node:http` / `node:https` `request()` (no new dependency), with:
- A custom `lookup` function passed to the request. It resolves the hostname, and **every** resolved address is checked by `ChatDestinationPolicy.isAddressAllowed(address, hostname)` before the socket connects. Because the check runs inside the connection's own lookup, the checked address is the address used (no DNS-rebinding gap, unlike F8). If any resolved address is refused, the connection fails.
- Policy (pure function, unit-tested with `ipaddr.js`, already a dependency of `@calcom/lib`):
  - Always refused, even if listed: `unspecified`, `loopback`, `linkLocal` (includes 169.254.169.254), IPv4-mapped forms of these, `metadata.google.internal`, `metadata.google.com`, `localhost`, and the IPv6 metadata address `fd00:ec2::254`.
  - Allowed by default: addresses whose `ipaddr.js` range is `unicast` (public).
  - Allowed only if listed by an admin: `private`, `uniqueLocal`, `carrierGradeNat` addresses whose IP falls in an admin CIDR, **or** whose request hostname exactly matches (case-insensitive, trailing dot stripped) an admin-listed hostname.
  - Anything else (`reserved`, `benchmarking`, `multicast`, `broadcast`, …) refused.
- Only `http:` and `https:` schemes. Port is unrestricted (internal chat servers commonly use non-443 ports), but the address checks above still apply.
- Redirects: `redirect: manual`; follows up to 5 `3xx` with `Location`. Each hop is re-parsed and re-checked by the same lookup. `303` and `301/302` after POST are **not** converted to GET; the client stops and reports the status, because chat webhooks never legitimately redirect POST to GET.
- Timeouts: 3 s connect, 5 s total. Response body read up to 2,048 bytes, then the socket is destroyed.
- Request headers: only `Content-Type: application/json`, `User-Agent: Cal.diy-AssistantAccess/1.0`. No cookies, no `Authorization`, no forwarded or internal headers (FR-044).
- Save-time validation uses the same policy against a fresh DNS resolution (not only the sync URL check), so a disallowed host is refused at save (FR-042). Send-time validation is the lookup hook.
- "Send a sample message" response: `{ status, bodyExcerpt }` where `bodyExcerpt` is the first 2 KB decoded as UTF-8 with replacement characters, returned as a plain string and rendered as text (never `dangerouslySetInnerHTML`). It is returned only after a successful connection to an allowed destination. Rate-limited to 10 sample sends per user per 10 minutes, using a DB count over the delivery log (R13), not Unkey.

**Rationale**: Closes F8's gaps (self-hosted private access, DNS-failure-pass, time-of-check/time-of-use) for this feature only, without changing the behaviour of the existing webhooks product.

**Alternatives considered**:
- *Reuse `validateUrlForSSRF`*: insufficient (F8). Rejected.
- *`undici` `Agent` with `connect.lookup`*: equivalent, but adds a direct dependency to `packages/features` (CLAUDE.md: ask before adding dependencies). Rejected for now.
- *Egress proxy*: an infrastructure requirement that self-hosters can't be assumed to have. Rejected.

## R12. Instance settings storage and caching

**Decision**: A singleton table `AssistantAccessInstanceSettings` (`id = 1`) with `maxLevel`, `maxAssistantsPerPrincipal`, `allowedHostnames String[]`, `allowedCidrs String[]`, `updatedAt`, `updatedById`. It is edited in a new admin page `/settings/admin/assistant-access` through admin-only tRPC procedures. Reads go through `AssistantAccessSettingsService`, which caches the row in memory for 30 s. **Exception**: R3 and R5 read `maxLevel` uncached, together with the delegation (same query), so a lowered cap takes effect on the next request. When an admin lowers `maxLevel`, the service also updates existing delegations above the cap to the cap in the same transaction and queues "level changed" emails (A11).

**Rationale**: FR-003, edge cases on lowering caps. A typed table is safer than adding JSON to the `Feature` row.

## R13. Chat notification pipeline, retries and the delivery log

**Decision**:
- **Trigger points**: after a booking is created as unconfirmed (`BOOKING_REQUESTED`), cancelled, or rescheduled, the existing post-booking code paths call `AssistantNotificationService.enqueueForBooking({ bookingId, event })`. That loads active delegations for the owner whose preferences subscribe to the event and have a channel, and creates one internal-tasker task `assistantChatDelivery` per delegation, with `maxAttempts: 3`.
- **Retries**: `tasksConfig.assistantChatDelivery = { minRetryIntervalMins: 2, maxAttempts: 3 }`. With the existing tasker's back-off (retry interval × attempts), the attempts land at about 0, 2 and 6 minutes, which is "about 10 minutes with increasing gaps" (FR-039).
- **At send time** the task handler re-checks: flag on, delegation `ACTIVE`, neither user locked, preference still subscribed, then re-reads the booking (FR-039: "messages for a delegation that is no longer active MUST NOT be sent"; SC-007). Removal also calls `tasker.cancelWithReference(referenceUid = "assistant-delegation:{id}")` to drop queued tasks early. The send-time re-check is the actual guarantee.
- **Delivery log**: a small table `AssistantNotificationDelivery` (delegationId, kind `booking_requested | booking_cancelled | booking_rescheduled | sample`, attempt, outcome `sent | failed | refused | skipped`, httpStatus, latencyMs, createdAt). It backs the sample rate-limit and the principal's "last activity" timestamp. Structured logs carry the same fields without URL, token or code (FR-055). Rows older than 30 days are deleted by `/api/tasks/cleanup`.

**Rationale**: F10. No new queue infrastructure. The send-time re-check closes the race between queueing and removal.

## R14. Chat Action Links (D4, FR-047–FR-050)

**Decision**:
- When a message for a request needing confirmation is built, two `AssistantChatActionLink` rows are created (accept, decline), each with a 32-byte random token. Only its `sha256` is stored. Each row records `bookingId`, `delegationId`, `action`, and `expiresAt = min(booking.startTime, now + 14 days)`.
- Link target: `GET /assistant-access/booking-action/{token}`, an App Router page. The page is **read-only**: it requires sign-in (redirects to login with `callbackUrl`), resolves the link, checks the viewer is the principal or an assistant with an `ACTIVE` delegation from the booking owner at `BOOKINGS` or above (R5), and renders the booking summary with **Confirm** / **Decline (reason)** buttons. It never mutates on `GET`, so link-preview bots and pre-fetchers can't act.
- The buttons call `viewer.assistantAccess.chatAction.perform` (tRPC POST, protected by the existing CSRF posture of tRPC mutations), which re-validates everything, marks the link used, and calls the existing confirm handler with `AssistantActionContext.mode = "chat"` (or no context when the principal acts).
- Delegation ended → link refused (the row's `delegationId` must still be `ACTIVE`). Booking already decided → the page shows who acted and when, from the latest booking-audit entry or `booking.status` + `updatedAt` as a fallback (FR-050). Concurrency: the confirm handler already refuses non-pending bookings. The perform mutation checks `status = PENDING` inside a transaction (`SELECT ... FOR UPDATE` via `$queryRaw` on the booking row) so the second actor sees "already confirmed by {name}".
- **Reschedule and Cancel links** in messages point to the existing `/reschedule/{uid}` and `/booking/{uid}?cancel=true` pages (A16).

## R15. Chat message formats

**Decision**: One `ChatMessage` model (principal, event type, start/end in the principal's time zone, attendee summary or `null` when the principal turned attendee details off (FR-046), "show in notifications" booking answers, action URLs). One formatter per channel kind:

| Kind | Payload |
|------|---------|
| Slack | Incoming-webhook `{ text, blocks }` with a `section` and an `actions` block of URL buttons |
| Google Chat | `{ text, cardsV2 }` with `buttonList` widgets using `openLink` |
| Microsoft Teams | Workflows/Power Automate webhook `{ type: "message", attachments: [AdaptiveCard 1.4 with Action.OpenUrl] }` |
| Mattermost | Slack-compatible `{ text, attachments }`. Buttons are rendered as Markdown links, because Mattermost interactive buttons need an integration URL that posts back, which D4 forbids |
| Rocket.Chat | `{ text, attachments: [{ title, text, actions: [{ type: "button", url }] }] }` |
| Zulip | Slack-compatible incoming webhook endpoint (`/api/v1/external/slack_incoming`) with Markdown links |
| Generic JSON | `{ version: 1, event, principal, booking, attendee?, answers?, actions: { accept?, decline?, reschedule, cancel } }` |

All text is built from translated strings in the **assistant's** locale (FR-057). Booking answers are included only for booking fields marked "show in notifications" (R15a).

**R15a** (sub-decision): this fork's booking-field schema (`packages/features/form-builder/schema.ts`) has **no** "show in notifications" property. The plan adds an optional boolean `showInNotifications` (default `false`) to the field schema. It is stored inside the existing `EventType.bookingFields` JSON, so no DB migration is needed. It is exposed as a "Show in notifications" toggle in the booking-question editor. Default `false` means no answers leave the instance until a principal opts a field in. This is the privacy-preserving default (G4, D8). System fields (name, email) are governed by FR-046, not by this flag.

Full shapes are in [contracts/chat-payloads.md](./contracts/chat-payloads.md).

## R16. Daily digest scheduling

**Decision**: New cron route `GET /api/cron/assistant-digest` (protected by the existing `CRON_API_KEY` pattern used by other `/api/cron/*` routes), scheduled every 15 minutes in `apps/web/vercel.json` (self-hosters already call the other crons on a schedule). Each run selects assistants with at least one `ACTIVE`, digest-enabled delegation whose local time (user `timeZone`, falling back to the instance default, then `UTC`) is in `[07:00, 07:15)` and whose `AssistantDigestState.lastSentLocalDate` is not today's local date. It sends one email per assistant, grouping all principals. Nothing to list → no email, but the state is still updated. Batches of 100 users per run.

**Rationale**: FR-051, A12. The 15-minute window tolerates a missed tick and handles the 30/45-minute-offset time zones. The per-date state prevents duplicates.

## R17. Busy-only calendar view and Troubleshooter (D6, FR-035, FR-036, SC-011)

**Decision**:
- New query `viewer.assistantAccess.calendar.week({ principalId, weekStart })` (runs as the assistant, scope-checked like R5 at any level). It returns the principal's working hours and date overrides (from the default schedule), the principal's Cal.diy bookings in the week (same fields as the inbox), and external busy intervals **mapped server-side to `{ start, end }` only**. Titles, descriptions, locations and attendees are dropped before the response leaves the server, so they never reach the browser.
- Busy times come from the same `getBusyCalendarTimes` path the troubleshooter uses, for the principal's selected calendars.
- Troubleshooter while acting as: the procedures it calls (`viewer.availability.user`, `viewer.availability.calendarOverlay`) are classified `BOOKINGS_AND_AVAILABILITY`. When `ctx.actingAs` is set, their handlers pass results through the same `toBusyOnly()` mapper. A unit test asserts that no `title` or `source`-detail field survives.

## R18. Inbox query and performance (FR-030, FR-034, SC-004)

**Decision**: `viewer.assistantAccess.inbox.list` runs as the assistant. It:
1. loads the assistant's `ACTIVE` delegations (≤ instance max principals per assistant; there is no cap on the assistant side, but in practice tens),
2. queries `Booking` with `userId IN (:principalIds)` and a status/date filter, keyset-paginated on `(startTime, id)` with a page size of 25, and selects only the row fields (title, start/end, status, attendee name/email, event type title, location, `userId`).

Filters: principal multi-select (intersected with the active set, so a tampered id is dropped), status `needs_action | upcoming | today | cancelled_recent`, date range. "Cancelled recent" means `status = CANCELLED AND updatedAt >= now() - 7 days` (A9). The existing `Booking(userId, status, startTime)` style indexes are used. The plan adds no new booking index until measurement shows a need.

**Rationale**: 14 principals × 50 upcoming = 700 rows max, paginated to 25. A single indexed `IN` query is well within the 2 s p95 budget.

## R19. Feature flag

**Decision**: Add `"assistant-access": boolean` to `AppFlags` in `packages/features/flags/config.ts` and seed it with a migration `seed_assistant_access_feature` (`enabled = false`, type `OPERATIONAL`), following `agents/rules/data-prisma-feature-flags.md`. Checked through `FeaturesRepository.checkIfFeatureIsEnabledGlobally("assistant-access")`. When off: every `viewer.assistantAccess.*` procedure throws `NOT_FOUND`, the inbox and settings nav items are hidden, `actingAsMiddleware` treats any acting-as cookie as ended (`flag_off`), the tasker handler skips, and the digest cron does nothing. Delegation rows are kept (US4 scenario 6).

## R20. Account lock and deletion (FR-018, FR-028)

**Decision**:
- **Belt**: R3 and R5 check `locked` on both users on every request and every delivery, so a lock takes effect immediately even if no hook runs.
- **Braces**: `lockUserAccount.handler.ts` (admin) and the watchlist blocking path call `AssistantDelegationService.endAllForUser(userId, "account_locked")`, which sets status `ENDED` with `endedReason`, cancels queued tasks and sends the "removed"/"left" emails. Unlocking does **not** restore delegations.
- **Deletion**: FK `principalId → User` is `onDelete: Cascade`. `assistantId → User` is `onDelete: SetNull`, and the snapshot `assistantUserUuid` keeps activity attribution (R7 does not need it, because the history query is keyed on the principal). A delegation with `assistantId = NULL` is never treated as active (the resolver requires a non-null match).

## R21. Splitting into reviewable PRs (CLAUDE.md size limits)

**Decision**: The feature is far above 500 lines, so it ships as a stack of PRs behind the flag. Each PR is mergeable on its own with the flag off:

1. Schema, migration, flag seed, repositories, DTOs.
2. Invitation and delegation services plus `viewer.assistantAccess` settings procedures (no UI).
3. Settings → Assistants UI (principal and assistant views) and invite/approval pages, plus emails.
4. Acting-as: cookie route, resolver, `actingAsMiddleware`, procedure policy plus the "all procedures classified" test, edge gate in `proxy.ts`, banner.
5. Acting-as page guards (`page.tsx`) and the HTTP routes in R2, plus busy-only troubleshooter.
6. Booking scope service, inbox procedures, attribution context, audit wiring, "on behalf of" emails.
7. Inbox UI and Calendar tab.
8. Destination policy, `SafeWebhookClient`, preferences UI, sample send, admin settings page.
9. Notification pipeline, chat formatters, chat action links page and mutation.
10. Digest cron and email, assistant activity view, cleanup jobs.

PR 4 must merge before or together with any UI that lets users start acting as. The switch-in endpoint stays behind the flag and refuses until the policy test exists.

## R22. Testing approach

**Decision**:
- **Vitest unit tests** (co-located `*.test.ts`) for: destination policy (IPv4/IPv6/mapped/CIDR/hostname/redirect cases), `SafeWebhookClient` against a local test server with a fake `lookup`, join-code generation and lockout counting, invitation state machine, resolver outcomes, procedure-policy completeness, scope service, formatters (snapshot per kind), busy-only mapper, digest window computation (including +05:45 and DST days).
- **Integration tests** (`*.integration-test.ts`, real DB like `features.repository.integration-test.ts`) for repositories and the invitation, approval, revocation and lowering-cap transactions.
- **Playwright E2E** in `apps/web/playwright/assistant-access/*.e2e.ts` for US1–US5 and the security scenarios in SC-008 (direct tRPC calls with the acting-as cookie at each level) and SC-010. E2E runs only with the `ready-for-e2e` label (per `agents/rules/ci-check-failures.md`).
- **No test bypass in the destination policy.** Unlike `ssrfProtection.ts`, which allows `localhost` when `NEXT_PUBLIC_IS_E2E=1`, the chat policy has no environment-based exception, because such a switch would itself be an SSRF hole if set in production. Unit and integration tests inject a fake resolver into `SafeWebhookClient`. E2E tests run the receiver on the CI host's private-interface address and add it to the admin allow-list in test setup.
- Coverage target ≥ 80% for new code (`agents/rules/testing-coverage-requirements.md`).
