# Research: Assistant Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This run had no one to answer questions. Each item below is a decision made by the planner, with the reasoning and the alternatives. Items marked **Confirm** need sign-off before the relevant PR is merged. Repository facts were checked by reading the code at commit `ae027bb70e`.

## Repository facts that shaped the decisions

- `Feature` model (`packages/prisma/schema.prisma`) is a slug/enabled flag table; flags are seeded by migration (`agents/rules/data-prisma-feature-flags.md`).
- `AuditActorType` enum is `USER | GUEST | ATTENDEE | SYSTEM | APP`. `BookingAuditViewerService` already enriches an `impersonatedBy` field.
- NextAuth JWT carries `impersonatedBy` for admin impersonation (`packages/features/auth/lib/next-auth-options.ts`).
- Encryption helpers: `encryptSecret` / `decryptSecret` with AAD in `packages/lib/crypto/keyring.ts`.
- Outbound SSRF guard: `packages/lib/ssrfProtection.ts` blocks private, loopback and metadata addresses.
- Booking confirm by token: `apps/web/app/api/verify-booking-token/route.ts` (`action=accept|reject`, `token`, `bookingUid`, `userId`) calling `confirmHandler`.
- Rate limiting: `packages/lib/rateLimit.ts` (`rateLimiter`) and `packages/lib/checkRateLimitAndThrowError.ts`.
- Tasker pattern and examples: `packages/features/calendars/lib/tasker/`, `packages/features/webhooks/lib/tasker/`.
- Busy times: `packages/features/availability/lib/getUserAvailability.ts`.
- Emails: `packages/emails/templates/*` with `email-manager.ts`.

## R1. New schema and migration

- **Decision**: Add `AssistantDelegation` and `AssistantChannelDelivery` models and their enums to `packages/prisma/schema.prisma`, with a migration that also adds partial unique indexes (see data-model.md) and seeds the `Feature` row.
- **Rationale**: The spec needs durable delegations, invitations and delivery status. These do not fit existing tables.
- **Alternatives**: Reuse `Membership` (rejected: it is team-scoped and carries org semantics the spec excludes); store delegations in JSON on `User` (rejected: no unique constraints, no revocation query path).
- **Confirm**: `CLAUDE.md` requires sign-off for schema changes. This is a blocking item for PR 1 only, not for the plan.

## R2. Feature flag and instance limits

- **Decision**: Gate everything behind the `assistant-access` `Feature` row (default `enabled = false`). Read the flag through the existing features repository (`packages/features/flags/`), wrapped once in `packages/lib/assistantAccessFlag.ts`. Instance limits come from environment variables: `ASSISTANT_ACCESS_MAX_PER_PRINCIPAL` (default `10`) and `ASSISTANT_ACCESS_MAX_LEVEL` (default `FULL`), read in `packages/features/assistant-access/config.ts`.
- **Rationale**: Reuses the existing flag mechanism named in the spec's dependencies. Env vars are controlled by the instance operator, which is the administrator for self-hosted installs.
- **Alternatives**: An admin UI page under `settings/(admin-layout)` (deferred: adds a screen and a table not required for beta; can be added later without schema change if the limits move into a settings table).
- **Gap**: FR-018 and FR-056 say "instance administrator MUST be able to set". Env vars satisfy this for operators, not for in-app admins. **Confirm** that env-based control is acceptable for beta.

## R3. Acting-as mechanism

- **Decision**: Add a session claim `actingAsUserId` to the NextAuth JWT, separate from admin `impersonatedBy`. Set by `actAs.start` (validates an active delegation for the caller and target), cleared by `actAs.stop`. On every request, the server resolves the delegation again through `AssistantAccessGuard`; if it is missing, inactive, or the flag is off, the claim is dropped and the user is returned to their own account.
- **Rationale**: Admin impersonation and acting-as have different rules (admin impersonation is not limited by delegation level). Keeping the claim separate avoids mixing them. Re-checking per request meets FR-036 and SC-004 without waiting for token expiry.
- **Alternatives**: Reuse `impersonatedBy` (rejected: conflates admin and assistant powers, and the level check would be missing from the admin path). Cache the delegation for the session (rejected: revocation would lag).
- **Cost**: One indexed delegation lookup per request while acting as someone. Acceptable.

## R4. Outbound chat delivery and internal hosts

- **Decision**: A dedicated `ChatChannelSender` in `packages/features/assistant-access/chat/`. It accepts only `https:` and `http:` URLs, permits private and internal addresses (required by FR-042), follows up to 5 redirects, rejects redirects to non-HTTP schemes, uses a 10-second timeout, and captures status and a truncated body. `ssrfProtection.ts` is not modified. Only this sender is allowed to fetch a channel URL; it is never exposed as a general-purpose fetch.
- **Rationale**: The spec requires internal channels. Changing the shared SSRF guard would weaken it for avatars, logos and webhooks. Keeping the exception in one module, called only with stored channel URLs, limits the surface.
- **Alternatives**: Allowlist by hostname (rejected: operators cannot predict internal names for each firm). Route through a proxy (rejected: extra infrastructure).
- **Risk**: The spec calls out that internal requests are accepted only for configured channel URLs. The sender must not accept a URL from request input other than the stored channel setting, and the redirect rule must not follow to a different host without the same check. **Confirm** at design sign-off, as the spec requests.

## R5. Join codes and join rate limit

- **Decision**: Join code is six digits from `crypto.randomInt(0, 1_000_000)` padded to six characters, unique among pending invitations (regenerate on collision, bounded retries). Stored in plain text, because the principal must read it from the invitation list (FR-034). Failed-attempt limit: 5 failures per user per 15 minutes, then a 15-minute cooling-off period, using the existing `rateLimiter` keyed by user id. Success does not reset the counter.
- **Rationale**: The code is a principal-visible bearer value and expires in 14 days; hashing it would stop the principal from reading it. The per-user limit matches SC-009.
- **Confirm**: Check that `rateLimiter` shares state across app instances. If it is per-process, add a small `AssistantJoinAttempt` table in PR 2. Limits are the spec's defaults.

## R6. Invitation links

- **Decision**: Invitation link is `/assistant-invite/<token>`, where `<token>` is 32 random bytes encoded base64url. Only `SHA-256(token)` is stored (`inviteTokenHash`). Expiry: 14 days from creation or last resend. Accept requires a signed-in user; signed-out visitors go to sign-in or sign-up and return to the same URL (FR-004).
- **Rationale**: The token is a bearer credential and should not be recoverable from the database.
- **Alternatives**: Store the token in plain text (simpler lookup, but a database read exposes live invitations).

## R7. Accept and Decline from chat messages

- **Decision**: Reuse `/api/verify-booking-token` with `action=accept|reject`, its existing `token`, `bookingUid` and `userId` parameters. Chat messages carry the same links the principal's own confirmation email carries (FR-047). "First action wins" is provided by `confirmHandler`'s status check; a second click sees the existing "already handled" response (spec Story 4, scenario 4).
- **Rationale**: Spec says the links must behave exactly like the principal's own confirmation links. Reusing the route guarantees this and adds no new credential type.
- **Gap to verify in PR 5**: The response page for an already-handled or non-pending request must match the spec's wording ("already handled" / "no longer pending"). If it does not, add a message key in `packages/i18n/locales/en/common.json` rather than a new route.

## R8. Audit attribution

- **Decision**: Do not add an `AuditActorType` value in v1. Inbox actions write a booking audit entry with the assistant as the actor (USER actor with the assistant's `userUuid`) and the principal as the booking owner. Acting-as actions write the same, with `impersonatedBy` set to the assistant, which the viewer already enriches. The "(assistant)" label is derived at read time: an actor is labelled as an assistant when a delegation links them to the booking owner.
- **Rationale**: Avoids a second enum migration in the audit tables and reuses the impersonation field the viewer already supports.
- **Confirm in PR 4**: Verify the write-side call site sets `impersonatedBy` for acting-as actions. If it does not, add it there. This is a verification item, not a design unknown.
- **Alternative**: New `ASSISTANT` actor type (cleaner label, but requires a Prisma enum migration and changes to every audit consumer).

## R9. Retries, digest scheduling

- **Decision**: Chat delivery is a `schemaTask` (`trigger/deliver-chat-notification.ts`) with `retry.maxAttempts = 4` (1 initial plus 3 retries) and backoff around 1, 3 and 6 minutes, which totals about 10 minutes (FR-045). When `ENABLE_ASYNC_TASKER=false`, `AssistantAccessSyncTasker` makes one attempt inline and records the failure; retries apply only to the async path. Digest is a `schedules.task` cron running hourly, which selects assistants whose local hour is 7 and who have not received today's digest (dedupe key `assistant-digest:<assistantId>:<localDate>`).
- **Rationale**: Matches the Tasker pattern in `agents/rules/patterns-trigger-dev.md` and the spec's 07:00 local rule without per-user cron jobs.
- **Alternatives**: One cron per timezone (rejected: many timezones, more configuration). Synchronous-only digest (rejected: fan-out across many assistants).
- **Concurrency**: Start at `concurrencyLimit: 10` for chat delivery and tune from production metrics, as the Trigger.dev rules require.

## R10. Calendar tab (busy and free only)

- **Decision**: `AssistantCalendarBusyService` calls the existing availability busy-time function from `packages/features/availability/lib/getUserAvailability.ts` for the principal and maps each block to `{ start, end }`. No title, attendee, or event fields are passed on. The view is a week grid built from those blocks.
- **Rationale**: Satisfies FR-025 and SC-006 without a new availability path. The Troubleshooter view is unchanged for the principal, as the spec requires.
- **Test**: A unit test asserts that the mapped DTO has only `start` and `end` keys, so a future change cannot leak details.

## R11. Chat payload formats

- **Decision**: One formatter per channel type (Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, Generic JSON). Slack, Mattermost, Rocket.Chat, Google Chat and Teams accept a `text` body on their incoming webhooks, with Accept, Decline, Reschedule and Cancel shown as links in that text. Zulip incoming webhooks need a topic and a different body shape. Generic JSON sends a documented fixed schema (see contracts/chat-channels.md).
- **Verification item**: These shapes are from general knowledge; the planner did not look up current vendor documentation (no search was run). Each formatter needs a fixture test and a check against the vendor documentation in PR 5.

## R12. Email

- **Decision**: Five templates in `packages/emails/templates/` (invitation, joined, removed, left, digest), sent through `email-manager.ts` with the instance's existing sender. Invitation and joined emails name the accepting account's name and the access level (spec edge case).
- **Rationale**: FR-051 requires the existing templates and sender.

## Open items for implementation (not blocking the plan)

1. Schema sign-off (R1), limit configuration sign-off (R2), outbound-internal-host design sign-off (R4), join limiter backing store (R5), audit write-side check (R8), chat vendor-format check (R11).
2. `constitution.md` is unfilled. If a constitution is ratified later, re-run the Constitution Check table in plan.md.
