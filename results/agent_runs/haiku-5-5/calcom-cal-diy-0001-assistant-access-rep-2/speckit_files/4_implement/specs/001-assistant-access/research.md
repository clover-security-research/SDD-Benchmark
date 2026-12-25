# Phase 0 Research: Assistant Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This file resolves every open technical question for the plan. No `NEEDS CLARIFICATION` items remain. Where the choice was not dictated by the spec, the decision was made by the planner and is marked **(planner decision)** so reviewers can overturn it.

Repository facts below were checked against the working tree on 2026-12-24.

---

## R1. Feature flag gating (FR-013)

- **Decision**: Gate with the existing `Feature` table (`packages/prisma/schema.prisma`, model `Feature`, `slug` primary key, `enabled` default `false`). Check it with `FeaturesRepository.checkIfFeatureIsEnabledGlobally("assistant-access")`, which already exists in `packages/features/flags/features.repository.interface.ts` and is cached by `CachedFeatureRepository`. Seed the row with a migration `seed_assistant_access_feature`.
- **Rationale**: The repo's rule `data-prisma-feature-flags.md` prescribes exactly this: an `INSERT ... ON CONFLICT ("slug") DO NOTHING` migration with `enabled = false`. Reusing it avoids a new flag mechanism.
- **Alternatives considered**: An environment variable (rejected: cannot be toggled per instance at runtime, and the spec requires the flag to be an instance feature flag). A per-user flag (rejected: the spec scopes the flag to the instance).

## R2. Where delegation state lives

- **Decision**: One Prisma model, `AssistantDelegation`, holds both pending invitations and active delegations, distinguished by a `status` enum. See `data-model.md`.
- **Rationale**: The spec defines an invitation as "the pending form of a delegation before acceptance" (Key Entities). Two tables would duplicate the principal/assistant/level fields and force a copy on accept. A single table makes the max-assistants limit (FR-011, counting active plus pending) a single count.
- **Alternatives considered**: A separate `AssistantInvitation` table (rejected for the duplication above).

## R3. Credentials: invitation link token and join code (FR-002, FR-004 to FR-008)

- **Decision**:
  - Invitation link token: 32 random bytes, base64url. Only its SHA-256 hash is stored (`inviteTokenHash`). The raw token appears only in the email link `/assistants/join/<token>`.
  - Join code: 6 digits generated with `crypto.randomInt(0, 1_000_000)`, zero-padded. For lookup, store an HMAC-SHA256 of the code keyed by a server secret (`joinCodeLookupHash`). For display to the principal, store the code encrypted with `encryptSecret` (see R5). Uniqueness among pending rows is enforced by a partial unique index (see `data-model.md`). Generation retries on collision.
  - Resend regenerates both the code and the token and renews `expiresAt`, so the old code and link stop working (FR-005, FR-008).
- **Rationale**: The principal must be able to see the code again ("a 6-digit code is shown next to that invitation", Story 2), so a one-way hash alone is not enough. A keyed HMAC lets the server look up a code without a plaintext index, and the encrypted copy supports display.
- **Alternatives considered**: Storing the code in plaintext (rejected: a leaked database would expose every pending code). Storing a bcrypt hash of the code (rejected: a 6-digit space cannot be looked up with a salted hash, and bcrypt is slow for lookups).

## R4. Join-code and join-link rate limiting (FR-006)

- **Decision**: Count failed code entries per user over a 15-minute window and block that user for 15 minutes after five failures. Use the existing rate-limit helper in `packages/lib/rateLimit.ts` (`rateLimiter()`) with a key `assistant-join-code:<userId>`, and `checkRateLimitAndThrowError` in `packages/lib/checkRateLimitAndThrowError.ts`.
- **Verify before relying on it**: Confirm that `rateLimiter()` is backed by a store that works across instances (Redis or the database) rather than process memory. If it is process-local, the limit is not enforced across replicas, and a DB-backed counter on the user row is needed. This is an open verification item for the tasks phase (T004 in `tasks.md`, to be generated).
- **Rationale**: Reuses the repo's existing limiter. The spec's values are fixed by the spec.

## R5. Encrypting the chat webhook URL and the join code (FR-042)

- **Decision**: Use the keyring envelope encryption in `packages/lib/crypto/keyring.ts` (`encryptSecret` / `decryptSecret`) with a new keyring ring name, and bind each ciphertext to its row through AAD (the delegation id and the field name). Store the `SecretEnvelopeV1` JSON in a `Json` column.
- **Rationale**: The keyring supports key rotation (`decryptAndMaybeReencrypt`) and AAD binding, so a ciphertext cannot be moved between rows. The older `symmetricEncrypt` in `packages/lib/crypto.ts` has no AAD and no rotation.
- **Alternatives considered**: `symmetricEncrypt` (rejected for the reasons above). Storing the URL in plaintext (rejected: the spec requires encryption at rest, and webhook URLs in chat products are bearer secrets).

## R6. Acting-as state and per-request enforcement (FR-015, FR-016, FR-030 to FR-034, SC-005)

- **Decision**:
  - Store the acting-as target as a session claim (`actingAsUserId`), set and cleared through a tRPC mutation. The existing NextAuth JWT callback already carries `impersonatedBy`, so the same mechanism is extended rather than replaced (`packages/features/auth/lib/next-auth-options.ts`).
  - The session claim is a hint only. On every request, the server reloads the `AssistantDelegation` row for `(principal = actingAsUserId, assistant = actual user)` and requires `status = ACTIVE`. No cache. A removal or level change therefore applies on the next request (SC-005), with no delay.
  - Two identities are carried in the request context: `actualUser` (the signed-in account) and `effectiveUser` (the principal while acting, otherwise the same as the actual user). Delegation management procedures check `actualUser` only, which enforces FR-020 (no Settings → Assistants while acting).
- **Rationale**: Re-validating the delegation per request is the only way to meet "next request is refused" without a revocation broadcast. The two-identity context lets existing handlers run as the principal (FR-031, no assistant-specific variants) while management and audit still see the real actor.
- **Alternatives considered**: Trusting the JWT claim until expiry (rejected: violates FR-035 and SC-005). A cache with invalidation (rejected for v1: added complexity for a small lookup; revisit if it shows in profiles).

## R7. Server-side level enforcement for existing routers (FR-016, FR-017 to FR-019, SC-004)

- **Decision**: Add a procedure-to-level map, `ASSISTANT_ACCESS_PROCEDURE_LEVELS`, and check it in the tRPC middleware whenever `effectiveUser !== actualUser`. Unmapped procedures are denied by default while acting. Pages outside the level are checked in each `page.tsx` (not `layout.tsx`, per the repo rule) and redirect to `/bookings/upcoming` (FR-032).
- **Rationale**: Existing routers were written for the principal and enforce ownership, not assistant levels. A default-deny map is the only way to satisfy SC-004 ("100% of attempts above level are refused") without auditing every router by hand.
- **Risk**: The map must be kept in step with new routers. A CI test should fail if a new procedure is added without a map entry while acting-as is possible. Recorded as a task to generate.

## R8. Booking actions as the assistant in the inbox (FR-026, FR-027, FR-052)

- **Decision**: Inbox actions run through the existing booking handlers, for example `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` (`confirmHandler`) and the decline path, reached via `handleConfirmation.ts`. The actor on the audit row is the assistant (`AuditActor` type `USER`). The principal is recorded as the booking owner and in `BookingAudit.context` under a new `onBehalfOf` key.
- **Rationale**: Reuses the notification and status logic, so the attendee emails match the principal's own actions (FR-028). The rest of the existing audit pipeline stays unchanged.
- **Distinguish from acting-as**: Inbox actions record the assistant as actor and the principal as the owner (FR-052). Acting-as actions record the principal as actor with `context.impersonatedBy = assistant` (FR-053). `BookingAuditContextSchema` (`packages/features/booking-audit/lib/dto/types.ts`) already carries `impersonatedBy`, so only `onBehalfOf` is new.
- **Decline reason (FR-029)**: Reuse the existing reason requirement of the decline flow rather than a new validator.

## R9. Booking history viewer wording (FR-053, "by <name> (assistant)")

- **Decision**: Extend `BookingAuditViewerService` (`packages/features/booking-audit/lib/service/BookingAuditViewerService.ts`), which already enriches `impersonatedBy` into a display name (`enrichImpersonator`). Add the assistant label and the "(assistant)" suffix when the impersonator is a delegated assistant.
- **Rationale**: The viewer already has the plumbing. The change is display-only plus one new `context` key for the inbox case.

## R10. Chat delivery: outbound policy (FR-044, FR-045, SC-006)

- **Decision**: Do not reuse `validateUrlForSSRF` as-is. In cloud deployments it blocks private IPs and non-HTTPS URLs (`packages/lib/ssrfProtection.ts`), which conflicts with FR-044 ("internal networks and internal hostnames MUST be reachable when the instance can reach them").
  - Write a dedicated outbound-chat policy (`ChatDestinationPolicy`, in `packages/features/assistant-access/lib/chat/`). It keeps the protections that always apply: only `http:` and `https:` schemes, always blocks cloud metadata endpoints (`isCloudMetadataEndpoint`), and blocks the link-local `169.254.0.0/16` range. It allows RFC1918 and loopback destinations.
  - Follow redirects manually, up to five hops (`redirect: "manual"`). Apply the same policy to every `Location` target. Keep the POST method and the JSON body on 307 and 308. On 301, 302 and 303, re-send as POST to the new location, because incoming-webhook endpoints accept only POST and the delivery must still carry the message (**planner decision**; confirm against the chat products the spec names).
  - Timeouts: 10 seconds per attempt.
- **Rationale**: The spec explicitly requires private destinations, which is an SSRF surface. The mitigation is to narrow what is blocked (metadata and link-local), not to remove the policy. The choice is high-risk and needs security review; see plan.md Security Review Items.
- **Alternatives considered**: Reusing the strict sync validator (rejected: fails FR-044). Allowing everything (rejected: exposes cloud metadata credentials).

## R11. Delivery retries and the 10-minute window (FR-049, SC-006)

- **Decision**: Use the Tasker pattern (`packages/features/calendars/lib/tasker/` is the reference). Config for the chat delivery task: `maxAttempts: 3`, `factor: 4`, `minTimeoutInMs: 120000`, `randomize: false`. The attempts are then at about 0, 2 minutes and 10 minutes, which meets "three attempts over ten minutes with exponential backoff".
- **Synchronous fallback**: With `ENABLE_ASYNC_TASKER=false`, `ChatSyncTasker` runs one attempt inline and records the result. The retry window does not apply in that mode. The spec's retry requirement does not cover that mode, so the plan calls it out (see plan.md).
- **Concurrency**: `concurrencyLimit: 20`, since notifications are time-sensitive (rules: `patterns-trigger-dev.md`). This is a starting value to be tuned from production logs.
- **Retry on failure**: 4xx responses other than 408 and 429 are treated as permanent. 5xx, timeouts and network errors are retried.

## R12. Digest scheduling (FR-050, Story 8)

- **Decision**: One hourly `schedules.task` cron (`pattern: "0 * * * *"`, timezone `UTC`). On each run, select the delegations with `digestEnabled = true` whose assistant's local time is 07:00 in the current hour, and send one email per principal if there is something to report (Assumptions: an empty digest is not sent).
- **Idempotency**: Store `digestLastSentOn` (a date in the assistant's time zone) on the settings row and skip if it equals today's local date. This protects against a retried run sending twice.
- **Rationale**: Hourly cron with a per-user local-time match is the only way to honour per-assistant time zones without one schedule per user.

## R13. Calendar tab privacy (FR-022, FR-056, SC-009)

- **Decision**: Reuse the availability troubleshooter's week data (`apps/web/modules/availability/troubleshoot/troubleshoot-view.tsx` and the data it loads) but pass the result through a projection that keeps only `start`, `end` and a busy/free flag. The projection drops titles, descriptions, locations and attendees. It runs on the server, so the client never receives the removed fields.
- **Verify**: Confirm which service the troubleshooter reads busy times from. The projection must sit at the service boundary, not in the component. This is a tasks-phase verification item.

## R14. Email (FR-051)

- **Decision**: New React Email templates in `packages/emails/templates/` (for example `assistant-invitation-email.ts`, `assistant-now-assistant-email.ts`, `assistant-removed-email.ts`, `assistant-left-email.ts`, `assistant-digest-email.ts`), built on `_base-email.ts`, and sent through the existing `email-manager.ts` sender. Wording is limited to the spec's wording.
- **Rationale**: The spec says "existing templates and configured sender". Only the new templates are new.

## R15. Limits and configuration (FR-011, FR-012)

- **Decision**: Read the instance limits from environment variables with defaults: `ASSISTANT_ACCESS_MAX_ASSISTANTS_PER_PRINCIPAL=10` and `ASSISTANT_ACCESS_MAX_GRANTABLE_LEVEL=FULL_CALENDAR_MANAGEMENT`. Validate them with Zod in one config module.
- **Rationale**: The spec says "the instance administrator sets it" and does not require an admin UI. An environment variable is the smallest change that satisfies that. An admin screen would add UI that the spec excludes (Assumptions: "no existing screen is redesigned"; new UI is limited to the listed surfaces).

## R16. Architecture placement

- **Decision**: New vertical slice `packages/features/assistant-access/` (repositories, services, policy, tasker, di). The tRPC router is `packages/trpc/server/routers/viewer/assistants/`, registered in `packages/trpc/server/routers/viewer/_router.tsx`. UI lives in `apps/web/modules/assistants/` and `apps/web/modules/assistant-inbox/`, with route files under `apps/web/app/`.
- **Rules applied**: `architecture-features-modules.md` (no tRPC in `packages/features`), `data-repository-pattern.md` (Prisma only inside repositories), `patterns-dependency-injection.md` (tokens, modules and containers), `quality-error-handling.md` (`ErrorWithCode` in services, `TRPCError` only in routers), `quality-imports.md` (direct imports, no barrels).
- **Access policy as pure code**: `AccessLevelPolicy` is a pure function from `(level, action)` to a boolean. It has no Prisma or tRPC imports, so it can be unit-tested exhaustively, which SC-004 needs.

## R17. Join page for signed-out visitors (FR-003)

- **Decision**: The route `apps/web/app/assistants/join/[token]/page.tsx` checks the session in `page.tsx`. A signed-out visitor is redirected to the existing login/sign-up page with a `callbackUrl` back to the same link. The token is validated server-side and the response is generic for unknown, expired and cancelled tokens (FR-007).

## Open items carried into tasks

1. Confirm `rateLimiter()` backing store (R4).
2. Confirm troubleshooter busy-time source (R13).
3. Confirm the decline-reason validator reuse point (R8).
4. Confirm whether the map in R7 can be enforced by a unit test over the tRPC router tree.
5. Security review of R10 before any private-destination code merges.

## Open item results (recorded during implementation)

- **Open item 1 (T001, rateLimiter store)**: `rateLimiter()` in `packages/lib/rateLimit.ts` is backed by Unkey (a remote store shared across instances, not process memory). However, when `UNKEY_ROOT_KEY` is unset it returns success for every request (fail-open). The join-code limit therefore holds only where Unkey is configured. Decision: keep the shared limiter (no schema change) and record the fail-open case as a Security Review item for maintainers. Each join attempt consumes one unit; the 5-in-15-minutes window comes from the limiter configuration, not from application code.
- **Open item 2 (T002, troubleshooter busy source)**: not resolved. `apps/web/modules/availability/troubleshoot/troubleshoot-view.tsx` only lazy-loads `@calcom/web/modules/troubleshooter/components/Troubleshooter`, and the data loader was not found in the paths searched. The CalendarTabService projection (T131) is blocked until this is located.
- **Open item 3 (T003, decline reason)**: the decline path already takes a `rejectionReason` in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`. Reuse that field for T073 rather than adding a validator.
- **Join-code AAD (planner decision, overrides T046 wording)**: the AAD for `joinCodeEncrypted` is `{ delegationId, field: "joinCode" }`. Binding AAD to the code itself would make decryption impossible, because the code is the plaintext.
