# Phase 0 Research: Assistant Access

All Technical Context unknowns are resolved below. Because nobody was available to answer questions, each decision was made by the planner and is recorded with its rationale. Items marked **Needs sign-off** touch areas where `CLAUDE.md` says to "ask first" (schema changes, new dependencies, multi-package changes).

## Codebase findings that drive the design

| Area | What exists today | Consequence |
|---|---|---|
| Session | `packages/features/auth/lib/getServerSession.ts` builds the session from the NextAuth JWT and keeps an in-memory `CACHE` keyed by the token. It already maps `token.impersonatedBy` to `session.user.impersonatedBy`. The old `impersonation-auth` provider is gone, but the claim and its plumbing remain. | Reuse the `impersonatedBy` shape for attribution. The cache MUST be bypassed for acting-as tokens, otherwise FR-022 (re-check on every request) fails. |
| tRPC auth | `sessionMiddleware.ts` → `isAuthed` → `getUserSession(ctx)` (`userFromSessionUtils.ts`), which loads the user by `session.user.id`. | The one choke point for acting-as: resolve the principal here and swap `ctx.user`. |
| Booking audit | `BookingAuditContextSchema` already has `impersonatedBy?: string`. `BookingAudit` rows carry `context` JSON. `BookingHistory.tsx` and `BookingAuditViewerService` already read `impersonatedBy`. | Attribution (FR-013, FR-023, FR-028) extends an existing field. No new audit table. |
| SSRF | `packages/lib/ssrfProtection.ts` (ipaddr.js, DNS resolution, blocked ranges, metadata hosts). `IS_SELF_HOSTED` relaxes some checks. | Build the chat-delivery guard on its helpers, adding an `allowPrivateNetwork` option, per-hop checks and address pinning. |
| Encryption | `packages/lib/crypto.ts` (`symmetricEncrypt`/`symmetricDecrypt`, `CALENDSO_ENCRYPTION_KEY`). | Use it for the stored chat URL (FR-037). |
| Rate limiting | `packages/lib/rateLimit.ts` uses Unkey and is **silently disabled when `UNKEY_ROOT_KEY` is unset**. | Cannot be the only defence for 6-digit codes on self-hosted instances. Add a DB-backed attempt counter. |
| Flags | `packages/features/flags/config.ts` (`AppFlags`) plus `Feature` rows seeded by migration (`agents/rules/data-prisma-feature-flags.md`). Admin UI at `settings/(admin-layout)/admin/flags`. | The master switch is a new `assistant-access` flag, off by default. |
| Instance settings | `Deployment` is a single-row table for logo, theme and license. | Do not overload it. Add a small single-row settings table. |
| Async work | `packages/features/tasker` (internal and Redis tasker, `tasks/`), plus `apps/web/app/api/cron/*` routes. | Chat delivery with retries is a tasker task. The daily digest is a cron route. |
| Booking actions | `viewer/bookings` handlers (confirm, requestReschedule, addGuests, editLocation) and `loggedInViewer/markNoShow`. Each authorises against `ctx.user`. | If `ctx.user` is the principal, existing authorisation passes unchanged, which gives FR-017 ("no assistant-specific variants"). |
| Availability view | `apps/web/modules/troubleshooter/*` and `packages/features/troubleshooter`. | Reuse it for the Calendar tab, with a busy/free-only data path. |
| Page gating | `apps/web/proxy.ts` (edge; no DB) and `CLAUDE.md` ("permission checks in `page.tsx`, never `layout.tsx`"). | Edge proxy does a coarse, stateless allowlist. Authoritative level checks live in `page.tsx` and the server. |

## Decisions

### D1. Acting-as is a re-validated session overlay, not a login as the principal
- **Decision**: Switching writes only `actingAs: { principalId }` to the assistant's own JWT, via the NextAuth `update` trigger after the server verifies an active delegation. On every request, `getServerSession` re-reads the delegation, level, flag, instance max level and both accounts' state. If all hold, it returns a session whose `user` is the principal and sets `user.impersonatedBy` to the assistant and `user.actingAs = { level, delegationId }`. Otherwise it drops the overlay and returns the assistant's own session (the "very next request" behaviour of FR-022).
- **Rationale**: No principal credentials or tokens are minted. The assistant's own authentication and 2FA stay the only authentication (spec Assumptions). Revocation needs no token invalidation. It reuses the `impersonatedBy` plumbing that audit and history already understand.
- **Alternatives**: (a) Mint a session for the principal: revocation needs token blacklisting and it bypasses assistant 2FA, so rejected. (b) Role-based assistant access in every handler: this touches hundreds of handlers, so rejected.

### D2. Server-side level enforcement is default-deny at the tRPC and route layer
- **Decision**: A new `actingAsPolicy` module maps tRPC procedure paths, server-action names and `/api/**` route patterns to a minimum level (`BOOKINGS` < `AVAILABILITY` < `FULL`) or to `NEVER` (FR-020 operations). A middleware in `isAuthed` consults it whenever `session.user.actingAs` is set. Anything not listed is refused. A unit test fails if a new procedure is added and not classified.
- **Rationale**: SC-003 demands 100% enforcement including direct requests. Allow-by-listing means a forgotten new endpoint fails closed.
- **Alternatives**: Deny-list of sensitive operations: it fails open for anything added later.

### D3. Page gating has two layers
- **Decision**: (1) `proxy.ts` decodes the JWT, and when `actingAs` is present it redirects any page path outside the union allowlist (bookings, availability, event-types, inbox-free pages) to `/bookings/upcoming`. No DB access, and it is only a coarse shield. (2) Each allowed section's `page.tsx` calls `assertActingAsLevel(section)`, which does the authoritative DB-backed check and redirect (per `CLAUDE.md`, never in `layout.tsx`). Sidebar items are filtered from `session.user.actingAs.level`.
- **Rationale**: Page server components can read Prisma directly with the swapped session. Default-deny on paths plus the page-level check closes that gap without editing every settings page.
- **Alternatives**: Only per-page checks: unknown pages fail open.

### D4. Data model: new tables, one new flag; no change to `User`, `Booking` or `Webhook`
- **Decision**: Add `AssistantDelegation`, `AssistantJoinAttempt`, `AssistantChatActionToken` and a single-row `AssistantAccessSettings`. Seed the `assistant-access` flag. Details in `data-model.md`. **Needs sign-off** (schema change).
- **Rationale**: The delegation row carries both the relationship and the assistant's per-principal notification preferences, since the spec defines them as one entity. Keeping this out of `Webhook` avoids exposing team or organisation webhook semantics and event triggers to a different trust model.
- **Alternatives**: Reuse `Webhook` for chat: it has no per-assistant ownership, delivers raw payloads, and its UI and permissions model is team and user scoped.

### D5. Join codes and link tokens
- **Decision**: The link token is 32 random bytes (base64url). Only its SHA-256 hash is stored, so a database read cannot replay links. The join code is 6 digits from `crypto.randomInt`, stored in clear because the principal's list must display it (FR-001). A partial unique index `(joinCode) WHERE status='PENDING'` gives FR "unique among pending". Resend rotates both. Accept is a single conditional `UPDATE … WHERE status='PENDING' AND expiresAt > now()` and checks the affected row count, so concurrent accepts yield exactly one assistant.
- **Rationale**: Codes cannot be hashed because they must be shown. Low entropy is compensated by rate limiting and lockout (D6), the short lifetime, single use and the acceptance email.

### D6. Brute-force protection works without Unkey
- **Decision**: Every join attempt (link or code, success or failure) inserts an `AssistantJoinAttempt` row. Before evaluating a code, count failures: ≥5 per user in 15 min, or ≥200 globally in 15 min, returns a generic "try again later" and does not evaluate the code. All failures return one non-revealing message. Unkey (`checkRateLimitAndThrowError`) is layered on top when configured. Old rows are pruned by the digest cron.
- **Rationale**: The attacker model for SC-006 is a signed-in user guessing 10⁶ values. 5 per 15 min per user, plus a global ceiling, bounds expected success well below 1% per 10,000 attempts, even with many accounts, because of the global cap.
- **Alternatives**: Unkey only: disabled on self-hosted. Redis only: not required by the stack.

### D7. Chat delivery (SSRF-safe sender)
- **Decision**: New `AssistantChatSender` in `packages/features/assistant-access/lib/chat/`. It (1) parses the URL (http/https only), (2) resolves DNS itself, (3) rejects loopback, link-local, unspecified and metadata addresses always, and private/CGNAT/ULA ranges unless the instance setting allows internal destinations, (4) connects to the **validated IP** with the original `Host`/SNI, which prevents DNS rebinding between check and use, (5) follows at most 3 redirects manually and re-runs steps 1–4 on every hop, (6) uses a 10 s timeout and a 64 KB response cap. It extends `ssrfProtection.ts` helpers rather than duplicating them. A new dependency is not needed (`undici` or Node `http` with `lookup`/custom agent). **Needs sign-off** only if `undici` is not already resolvable from `packages/features`.
- **Rationale**: FR-035/036 and SC-010. Per-hop validation and pinned addresses are the only reliable defence against redirect and rebinding tricks.

### D8. Retry and scheduling
- **Decision**: Delivery runs as a tasker task `assistantChatDelivery`, with up to 3 attempts at roughly 1, 3 and 6 minutes of exponential backoff (about 10 minutes total) and the final failure logged. The sample message bypasses the tasker and calls the sender inline, returning `{status, body(≤2 KB)}`. The daily digest is `apps/web/app/api/cron/assistant-digest/route.ts`, run hourly, and sends to assistants for whom the local hour is 07 and whom no digest has been sent today (a `lastDigestOn` date column makes it idempotent).
- **Rationale**: Follows the existing tasker and cron patterns. Hourly cron covers all time zones without per-user scheduling.

### D9. Chat Accept/Decline links
- **Decision**: One-time token per (delegation, booking, action), 32 random bytes, hash stored in `AssistantChatActionToken`, expiry = min(booking start, 7 days). The link opens a minimal page `/assistant-access/chat-action/[token]` that shows booking details and a single confirm button, which POSTs. The GET itself never mutates.
- **Rationale**: Slack, Teams and Mattermost unfurlers prefetch URLs, so a mutating GET would confirm bookings by itself. It is still one click for a human. The token is rejected if the delegation is not ACTIVE, the feature is off, the booking is no longer pending, or the token is used. The action runs through the same shared confirm/decline service, with actor = principal, `impersonatedBy` = assistant and `actionSource` = a new `ASSISTANT_CHAT` source recorded in the audit data.

### D10. Inert rendering of untrusted text in chat formats
- **Decision**: Per-format renderers escape control syntax: Slack `& < >` and mention tokens, plus a zero-width break after `@`/`#`/`!` triggers, Teams/Google Chat as plain `text` blocks (no markdown or card HTML from user text), Mattermost/Rocket.Chat/Zulip with markdown escaping and `@`-mention neutering, and generic JSON as raw strings. Buttons and links are generated only from server-built URLs. Strings are length-capped. Fuzz-style unit tests cover each renderer.
- **Rationale**: FR-032 and the final edge case.

### D11. Inbox actions reuse existing handlers with a principal-scoped context
- **Decision**: `assistantInbox` tRPC procedures take `{bookingUid}`, resolve the booking owner, require an ACTIVE delegation to that owner at ≥ `BOOKINGS` (checked in a single repository query, so non-served bookings are indistinguishable from nonexistent), then call the existing action handler with a context whose `user` is the principal and whose audit context carries `impersonatedBy = assistant`. Concurrency (FR "exactly one action") is achieved by the existing status guard, since confirm/decline already refuse non-PENDING bookings. Add a conditional update where it is not already atomic.
- **Rationale**: A single audited code path for every route into the booking mutation. No re-implemented business rules.

### D12. Attendee email wording
- **Decision**: Add an optional `onBehalfOf?: { assistantName: string; principalName: string }` to the calendar event / email props used by `attendee-scheduled-email`, `attendee-declined-email`, `attendee-cancelled-email`, `attendee-rescheduled-email`, `attendee-location-change-email` and `attendee-add-guests-email`. Templates render "Confirmed by Maria Costa on behalf of Dr. Erik Lund" only when it is set. Locale strings go in `en/common.json`.
- **Rationale**: Backward compatible; no redesign (spec Assumptions).

### D13. Calendar tab (busy/free only)
- **Decision**: A new `assistantInbox.getPrincipalBusyTimes` procedure that returns only `{start, end}` intervals, derived from the principal's existing busy-time computation. The troubleshooter UI is reused with titles stripped at the server, so the client never receives external event details.
- **Rationale**: FR-015: privacy is enforced where data is produced, not in the UI.

### D14. Product metrics (FR-043)
- **Decision**: Structured logs under sub-logger prefix `assistant-access` with fields `event`, `delegationId`, `via` (`link`/`code`/`chat`/`inbox`/`acting-as`) and latency. Time-to-confirm is derivable from audit timestamps. No new analytics dependency.

### D15. Scope and PR split
Estimated size is far above the 500-line / 10-file guideline in `CLAUDE.md`, so implementation must be split (see "PR slicing" in `plan.md`). The feature is flag-gated, so slices can merge dark.

## Open items (none blocking)
- Confirm the `ASSISTANT_CHAT` action source can be added to `ActionSourceSchema` without a DB enum migration (it is a Zod union over a JSON column per `bookingAuditTask.ts`; verify at implementation).
- Verify `undici` availability for IP-pinned requests; otherwise use Node `https.request` with a custom `lookup`.
