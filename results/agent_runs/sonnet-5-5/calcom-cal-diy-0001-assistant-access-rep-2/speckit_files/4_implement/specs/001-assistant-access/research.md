# Research: Assistant Access

All Technical Context unknowns are resolved below. Each decision was made without reviewer input; rationale is recorded so it can be challenged.

## Codebase findings that drive the design

- **Impersonation plumbing exists**: `packages/features/auth/lib/getServerSession.ts` already maps `token.impersonatedBy` to `session.user.impersonatedBy`; `BookingAudit.context` already has `impersonatedBy` (`packages/features/booking-audit/lib/dto/types.ts`). We reuse it rather than invent a parallel mechanism. Note `getServerSession` memoises sessions in `CACHE` keyed by the token string — that cache must be bypassed for acting-as tokens, otherwise revocation would wait for cache expiry (FR-024).
- **tRPC auth**: `packages/trpc/server/middlewares/sessionMiddleware.ts` (`isAuthed`) is the single choke point for authenticated procedures; `getUserSession` loads the user from `session.user.id`.
- **Booking actions**: `packages/trpc/server/routers/viewer/bookings/*.handler.ts` (confirm, addGuests, editLocation, requestReschedule…), `handleMarkNoShow.ts`, cancel and reschedule handlers elsewhere; all take the effective user from ctx.
- **One-click links**: `apps/web/app/api/verify-booking-token/route.ts` performs ACCEPT on **GET** — unsafe for chat previews.
- **SSRF**: `packages/lib/ssrfProtection.ts` (`isPrivateIP`, `validateUrlForSSRF`, metadata/loopback lists, `ipaddr.js`). It validates but does not pin the connection. `sendPayload.ts` uses `redirect: "manual"`.
- **Feature flags**: `packages/features/flags/config.ts` (`AppFlags`) + `Feature` table seeded by SQL migration (`agents/rules/data-prisma-feature-flags.md`); admin toggle at `viewer/admin/toggleFeatureFlag`.
- **Async work**: `packages/features/tasker` (internal/redis tasker with task processor, `tasks/`); cron routes under `apps/web/app/api/cron`.
- **Rate limiting**: `packages/lib/checkRateLimitAndThrowError.ts` / `rateLimit.ts`.
- **Crypto**: `packages/lib/crypto.ts` (`symmetricEncrypt/Decrypt`, `CALENDSO_ENCRYPTION_KEY`).
- **No instance-settings table** besides single-row `Deployment` (logo/theme/license) and `Feature`.

## Decisions

### D1 — Persistence: new tables, not JSON on existing ones
- **Decision**: Add `AssistantDelegation`, `AssistantChatDelivery`, `AssistantActionLink`, and single-row `AssistantAccessSettings`. Seed `assistant-access` in `Feature` (OPERATIONAL, `enabled=false`).
- **Rationale**: Delegations need unique constraints, status transitions and indexes for per-request validation; settings need typed columns. Feature flag reuses existing admin toggle and `FeaturesRepository`.
- **Alternatives**: Stuffing into `User.metadata` (no constraints, no queries by principal); extending `Deployment` (mixes unrelated concerns); using `Feature` rows for limits (no config column).
- **Note**: Schema change is "ask first" in CLAUDE.md; no approver available, decision recorded in plan.md.

### D2 — Authorization is database-resolved on every request
- **Decision**: `DelegationAuthorizationService.authorize({ assistantId, principalId | delegationId, capability })` loads the delegation (status ACTIVE, principal & assistant unlocked, feature enabled, level clamped to instance max) and returns the effective level. Used by inbox procedures, acting-as session resolution and action links.
- **Rationale**: Satisfies FR-011/012/017/024 and SC-003; no trust in token contents.
- **Alternatives**: Level cached in JWT (stale until expiry — rejected); Redis cache (extra invalidation complexity; one indexed query is cheap).

### D3 — Acting-as session representation
- **Decision**: JWT stores only `actingAs.delegationId`. Switching uses NextAuth `session.update({ actingAsDelegationId })`, validated in the `jwt` callback (must be an active delegation of the token's own user; never chained). `getServerSession` resolves the delegation per request; if invalid it silently drops back to the assistant's own identity and flags `actingAsEnded` for a toast. The resolved session sets `user.id` = principal, `impersonatedBy` = assistant (with `kind: "assistant"` and no admin role), and exposes `actingAs: { delegationId, level, assistantName }`.
- **Rationale**: Reuses audit impersonation (FR-023) and the existing "swap user" mental model so existing pages behave as for the principal (FR-021). The assistant's own `role` is never copied, so admin rights are not inherited or granted.
- **Alternatives**: Separate cookie (second auth surface); server-side "on-behalf-of" parameter on every procedure (large change to every router).
- **Risk handled**: Code that treats any `impersonatedBy` as an admin (`Kbar`, `useBanners`, user-table actions) must check `impersonatedBy.kind`; listed as tasks.

### D4 — Default-deny capability policy for acting-as
- **Decision**: A map in `packages/features/assistant-access/lib/capabilityPolicy.ts` from tRPC procedure path (e.g. `viewer.bookings.confirm`) to the minimum level, plus an explicit `NEVER` set (security, API keys, webhooks, billing, credentials, delete account, impersonation, assistants router, admin). The `isAuthed` middleware, when `session.actingAs` is set, looks up `path`; missing → `FORBIDDEN`. A CI test enumerates the app router and fails when a procedure is in neither map nor an explicit "unauthenticated-safe/read-only common" allow list.
- **Rationale**: FR-012/013, SC-004 — new procedures fail closed.
- **Alternatives**: Router-level tags (coarser, hides per-procedure differences e.g. `viewer.me.get` read vs update); denylist (fails open).
- **Non-tRPC entry points**: Next route handlers/server actions that call `getServerSession` are covered by a shared `assertNotActingAs()` helper applied to each mutating `app/api/**` route used from the signed-in UI (list produced in tasks via ripgrep on `getServerSession`). Public API v1/v2 and API keys never resolve acting-as (FR-038) because only the cookie JWT carries it.

### D5 — Capability matrix (levels)
- **Decision**: BOOKINGS: list/get bookings, confirm, decline, reschedule, request reschedule, cancel, add guests, edit location, no-show, booking history. BOOKINGS_AND_AVAILABILITY: + schedules (list/get/create/update/delete/duplicate, date overrides). FULL: + event types (CRUD, duplicate, per-event settings), calendar settings (selected calendars, destination calendar, conflict-check toggles — **not** connecting or removing credentials). Exact procedures in [contracts/capability-policy.md](./contracts/capability-policy.md).
- **Rationale**: Mirrors the spec's visible sections (Bookings; +Availability; +Event Types, Settings → Calendars). Out-of-office and travel schedules are not in spec lists and stay out of scope (denied by default).

### D6 — Inbox does not impersonate
- **Decision**: Inbox procedures run as the assistant. `AssistantBookingActionService` authorizes the booking → principal → delegation, then calls the existing handler logic with the principal as effective user and passes an `actor`/`onBehalfOf` descriptor.
- **Rationale**: Spec distinguishes inbox attribution (assistant is actor, principal owner — FR-018) from acting-as (principal actor, assistant impersonator — FR-023). Per-booking ownership check satisfies FR-017 and US2-6 (guessed ids refused; error identical for "not found" and "not yours").
- **Alternatives**: Auto-switch into acting-as per action (races with the session; forces N switches).

### D7 — Attribution in audit and emails
- **Decision**: Extend `BookingAuditContextSchema` with optional `onBehalfOfUserUuid`, `assistantDelegationId`, and `via: "assistant-chat-link"`. Attendee emails get an optional `actionedBy: { name, onBehalfOf }` prop rendered as "<Action> by <assistant> on behalf of <principal>"; omitted when absent, so existing output is unchanged.
- **Rationale**: Additive, non-breaking; SC-005.
- **Assistant Activity (FR-028)**: query `BookingAudit` in the last 90 days where the actor's user uuid is one of the principal's assistants, or `context->>'impersonatedBy'` is one, restricted to booking uids owned by the principal. Only booking-audit is recorded as a durable activity source today; delegation lifecycle events (invite/join/switch/revoke/delivery) are written to structured logs (secret-free) and, for deliveries, `AssistantChatDelivery`.

### D8 — Invitation tokens and join codes
- **Decision**: Link token = 32 random bytes (base64url), stored as SHA-256 hash; join code = 6 digits from `crypto.randomInt`, stored in plaintext (the principal must see it) with a **partial unique index** on `joinCode WHERE status = 'PENDING'`; allocation retries on collision. Resend rotates both and the old values stop matching because lookup is by current value. Expiry = `createdAt + 14d`, checked at use, with `EXPIRED` set lazily and by a sweep in the digest cron.
- **Rationale**: FR-004/007. Tokens are high entropy; the code is low entropy by requirement, hence throttling (D9). Hash-at-rest means a DB read leak doesn't yield links.
- **Alternatives**: Encrypt join code (still must be decryptable to show; no benefit over plaintext with expiry).

### D9 — Brute-force defences for 6-digit codes
- **Decision**: `checkRateLimitAndThrowError` with identifiers `assistantJoin:user:<id>` (5 failures / 15 min → 30 min block) and `assistantJoin:ip:<ip>` (20 / 15 min), plus a global per-instance failure ceiling (200 / 15 min) that tightens the per-IP limit. All failure branches (unknown, expired, used, cancelled) return one generic message and similar timing (single lookup path). Successful joins don't consume failure budget. Link-token acceptance shares the limiter.
- **Rationale**: 10⁶ space vs few pending codes; FR-006 and the "does not reveal existence" edge case.
- **Alternatives**: Longer codes (contradicts the spec); CAPTCHA (new dependency/UX).

### D10 — Delegation state machine
- **Decision**: `PENDING → ACTIVE | CANCELLED | EXPIRED`; `ACTIVE → REVOKED | LEFT`. Spec lists "revoked, left, expired"; `CANCELLED` is added for principal cancellation so history stays distinguishable (maps to "expired/revoked" in DTOs if needed). Uniqueness: one `ACTIVE` row per (principal, assistant) via partial unique index. Lock/delete: FK cascade on delete; lock is evaluated at authorization time (principal/assistant `locked = true` → inert) so it is instantaneous without a hook.
- **Rationale**: FR-009/027, US5-4.

### D11 — Instance settings & flag
- **Decision**: Global enable = `Feature` slug `assistant-access` (add to `AppFlags`). Limits/allow-list in single-row `AssistantAccessSettings` (`id=1`, `maxAccessLevel` default FULL, `maxAssistantsPerPrincipal` default 10, `allowedInternalDestinations` string[] of hostnames/CIDRs). Level clamp applied at read time (`min(level, max)`), no data rewrite (spec: clamp, not revoke; restoring max restores grants).
- **Rationale**: FR-036/037, US6-2, "feature off: inert but stored".

### D12 — SSRF-safe outbound delivery
- **Decision**: New `safeOutboundFetch` (`packages/lib`): parse URL (https required unless admin allow-list entry permits http for internal hosts) → resolve all A/AAAA → classify each address → pick a permitted one → connect with `node:https`/`http` using a custom `lookup` that returns that pinned address while preserving `servername`/Host → manual redirect loop (max 3 hops, only 301/302/307/308, re-running the full check per hop, `Authorization`/cookies never forwarded) → 5 s timeout → read at most 16 KiB of body.
  - Always blocked: loopback, link-local (incl. IPv6 `fe80::/10`), metadata IPs/hostnames, unspecified, IPv4-mapped IPv6 of those.
  - Blocked by default, allowed only when the **resolved address or hostname** matches an admin allow-list entry: RFC1918, ULA, CGNAT.
  - An allow-listed hostname that resolves to a forbidden range is refused (a permitted-looking name cannot reach a forbidden address).
- **Rationale**: FR-030/032, SC-009. Pinning removes DNS-rebinding TOCTOU.
- **Alternatives**: `undici` Agent (new dependency); pre-validate with `validateUrlForSSRF` then `fetch` (rebinding gap, automatic redirects bypass checks).
- **Also**: `saveDestination` runs the same validation (without sending) so bad targets are refused at save time with a clear message.

### D13 — Destination storage and sample message
- **Decision**: Encrypt URL with `symmetricEncrypt` into `chatUrlEncrypted`; store `chatUrlMasked` (scheme + host + `…` + last 4 chars of path hash-free suffix) for display. Never log the URL; logs use `delegationId` and masked host only. Sample message endpoint returns `{ status, body (≤16 KiB, truncated flag) }` only to the caller, limited to 5/10 min per assistant.
- **Rationale**: FR-029/031 and the "destination secrets" edge case. Only the assistant on that delegation can read/replace it; principals see only "configured: yes/no".

### D14 — Provider message formatting
- **Decision**: One formatter per provider producing JSON: Slack Block Kit (buttons as link buttons), Google Chat cards v2, Teams MessageCard/Adaptive Card via webhook, Mattermost/Rocket.Chat Slack-compatible attachments, Zulip incoming-webhook (markdown text with links; Zulip has no interactive buttons), generic JSON (documented schema). Accept/Decline are **link buttons** to the confirm page, so no provider-side interactivity endpoints (which would require signing secrets/app installs) are needed. Details: [contracts/chat-payloads.md](./contracts/chat-payloads.md).
- **Rationale**: Incoming webhooks are one-way; works for all seven kinds.

### D15 — Action links (Accept/Decline without sign-in)
- **Decision**: `AssistantActionLink` rows created per message: `tokenHash`, `delegationId`, `bookingUid`, `action` (ACCEPT|DECLINE), `expiresAt` (min(booking start, 7 days)), `usedAt`. Page `GET /assistant-action/[token]` renders booking summary and a confirm button (Decline also takes an optional reason); `POST /api/assistant-action/[token]` revalidates delegation ACTIVE + feature on + booking still PENDING, atomically consumes the link (`UPDATE … WHERE usedAt IS NULL RETURNING`) and runs the confirm/decline logic with audit `via: "assistant-chat-link"`. GET never mutates; responses send `Cache-Control: no-store` and `X-Robots-Tag: noindex`. Accept and Decline links for the same message are siblings: consuming either invalidates both. Delegation end → `DELETE`/mark all unused links.
- **Rationale**: FR-034, US4-3/4/5. "First person wins" via atomic consume plus pending check.
- **Alternatives**: Reuse `verify-booking-token` (GET accepts → preview hazard); HMAC-signed stateless links (cannot be single-use or revoked).

### D16 — Notification triggering, retries, digest
- **Decision**: After the existing booking-requested/cancelled/rescheduled flows (the same call sites that trigger webhooks), call `AssistantNotificationService.notifyBookingEvent` which finds ACTIVE delegations for the organizer with that event enabled and a destination, and enqueues one Tasker task per delegation (so retries are independent). Retries: attempts at +0, +2 min, +10 min (3 attempts within 10 min), then `FAILED` with last status stored. Digest: cron route `/api/cron/assistant-digest` runs hourly, selects assistants where local hour = 7 and `lastDigestSentOn < today`, builds one email across their digest-enabled active principals, sends only if non-empty.
- **Rationale**: FR-032/035, US4-9; hourly cron handles per-assistant time zones without per-user schedules. Timezone math uses native `Intl`/`date-fns-tz`-style helpers already in repo rather than heavy Day.js in loops.
- **Failures visible (SC-006)**: deliveries list on the destination settings card shows last 20 statuses.

### D17 — Emails
- **Decision**: New React-email-style templates following `packages/emails/templates/*` and `email-manager.ts` sender; strings via i18n. Principal "now your assistant" email includes assistant name, account email, level, and a link to Settings → Assistants.

### D18 — Calendar tab (busy/free only)
- **Decision**: `AssistantAvailabilityService.getBusyBlocks` uses the same busy-time computation as the availability view (`getBusyTimes`/user availability) but maps results to `{ start, end }` only, dropping titles, sources and attendees at the service boundary (DTO enforces shape via Zod). Rendered as a week grid in `apps/web/modules/assistant-access`.
- **Rationale**: FR-019/US2-7.

### D19 — Navigation, redirects, and UI gating
- **Decision**: Shell navigation reads `session.actingAs.level` to filter items; `page.tsx` files for sections above the level call `redirectIfActingAsOutsideLevel(requiredLevel)` → `/bookings/upcoming`. Settings → Assistants and admin pages call `redirectIfActingAs()`. Assistant Inbox nav item is shown only when the user has ≥1 active delegation and the flag is on, and `assistant-inbox/page.tsx` re-checks (hidden ≠ protected). The Act-as menu excludes delegations when already acting-as (no chaining, enforced server-side in the `jwt` callback too).
- **Rationale**: FR-021/022 and CLAUDE.md "permission checks in page.tsx".

## Open items intentionally deferred (matches spec assumptions)
Bulk confirm, assistant-created bookings, hiding event types from assistants, configurable digest time, API/teams/organizations.
