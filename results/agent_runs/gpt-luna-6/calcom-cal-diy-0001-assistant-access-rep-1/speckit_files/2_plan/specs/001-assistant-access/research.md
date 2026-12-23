# Research: Assistant Access

**Date**: 2026-12-21

## Decisions

### Domain and authorization boundaries

- **Decision**: Add a dedicated `packages/features/assistant-access` domain module and resolve an active principal-assistant delegation for each server request and mutation. Treat the signed-in assistant as the actor and principal context as a narrowly scoped authorization input.
- **Rationale**: Existing admin impersonation extends the NextAuth session with `impersonatedBy` in `packages/features/auth/lib/next-auth-options.ts` and `packages/types/next-auth.d.ts`. It is designed for administrators, not a durable per-principal permission grant. Reusing it would blur audit and authorization semantics. Existing booking permission checks already live in service boundaries such as `packages/features/bookings/services/BookingDetailsService.ts`.
- **Alternatives considered**: Reuse admin impersonation; hide restricted navigation only; duplicate all booking handlers for assistants. The first conflates actors and permissions, the second is not an authorization boundary, and the third duplicates mature booking behavior.

### Data persistence and invitation safety

- **Decision**: Add a singleton assistant-access settings row, separate invitation records, delegation records, and per-delegation notification preferences. Store lookup hashes for link tokens and join codes plus encrypted copies so the pending invitation owner can retrieve the code/link from settings. Rotate both on resend, and check expiry/status at acceptance time. Perform capacity and duplicate checks in a transaction.
- **Rationale**: `packages/prisma/schema.prisma` has a `Deployment` singleton, user lock state, and PostgreSQL-backed application models, but no assistant-access data model. Separating invitation state from an accepted delegation keeps pending/expired invitations distinct from the active relationship. A six-digit code has limited entropy and needs rate limits plus hashed lookup storage; the UI requirement to show pending codes means the owner needs an encrypted recoverable copy. Pending invites must be included in the same transactional cap as active delegations.
- **Alternatives considered**: Reuse the global release feature flag for all settings; store all invitation and delegation states in one table; keep secrets only as hashes; store secrets in plaintext. A release flag does not represent numeric instance policy, combined lifecycle rows make acceptance and retry state harder to reason about, hashes alone cannot display a still-pending code/link, and plaintext is unnecessary when encrypted-at-rest copies can support retrieval.

### Instance feature settings

- **Decision**: Keep mutable enablement, maximum access level, and per-principal assistant cap in an assistant-access settings record. Default the feature to disabled until an instance admin enables it; default maximum access to `FULL` and cap to 10. Expose its edit surface only to administrators.
- **Rationale**: The spec gives defaults for maximum level and count but not for enablement. Disabled by default is the safer rollout choice for a new permission-bearing feature and ensures explicit instance opt-in. `packages/features/flags/` and `packages/trpc/server/routers/viewer/admin/` provide release-flag and admin patterns, while the product requirement also needs multiple related instance values. The dedicated settings record avoids encoding policy in a single boolean release flag.
- **Alternatives considered**: Add each value to the global `Feature` model or overload generic deployment theme/settings JSON. The former lacks typed multi-field policy; the latter weakens discoverability and validation.

### Booking actions, inbox, and calendar privacy

- **Decision**: Reuse existing booking service actions after checking delegation scope and access level. Query inbox rows with explicit `select` projections, paginate them, and expose only free/busy intervals to the assistant calendar view.
- **Rationale**: Booking data and behavior are centered in `packages/features/bookings/`; `BookingStatus` and `Booking` already carry request, cancellation, reschedule, location, and no-show state. `packages/features/busyTimes/services/getBusyTimes.ts` and availability services provide the right conceptual boundary for schedule-only output. The spec explicitly withholds private connected-calendar event details.
- **Alternatives considered**: Create parallel assistant booking actions; return full calendar event objects and filter in the browser; return every booking at once. These duplicate behavior, risk private-data exposure, or scale poorly.

### Attribution and activity history

- **Decision**: Extend the existing booking-audit context with assistant UUID, principal UUID, and delegation ID; keep the assistant as the `AuditActor`. Add a principal-scoped 90-day activity query and render the assistant attribution in booking history and relevant attendee communication.
- **Rationale**: `BookingAudit` is an immutable booking action log in `packages/prisma/schema.prisma`; `BookingAuditContextSchema` is in `packages/features/booking-audit/lib/dto/types.ts`; `BookingAuditViewerService` enriches actors; and `apps/web/modules/booking-audit/components/BookingHistory.tsx` renders existing actor context. This provides persistence and display patterns without a second audit system.
- **Alternatives considered**: Treat the principal as actor; use `impersonatedBy` alone; add a parallel assistant-only action table. Those options lose the actual actor or overload existing admin meaning, or split booking history across stores.

### Chat delivery and SSRF handling

- **Decision**: Add a provider adapter layer and generic chat destination, deliver through booking tasker jobs, and retain existing email facilities. Support self-hosted internal destinations with bounded requests and validation on each redirect, while always blocking cloud metadata destinations. Sample sends return bounded status/body data.
- **Rationale**: Existing email fan-out sits around `packages/features/bookings/lib/BookingEmailSmsHandler.ts`; tasker/Trigger.dev jobs live under `packages/features/bookings/lib/tasker/` and `packages/features/trigger.config.ts`. Generic webhook delivery exists under `packages/features/webhooks/lib/`. `packages/lib/ssrfProtection.ts` has a self-hosted mode for private URLs; `packages/features/webhooks/lib/handleWebhookScheduledTriggers.ts` avoids following redirects. The Assistant Access requirement explicitly permits reachable private/self-hosted hosts and redirects, so delivery must reconcile those requirements with safe outbound request handling rather than inheriting a redirect policy blindly.
- **Alternatives considered**: Send synchronously from booking UI handlers; use only a generic unauthenticated webhook payload; blanket-block all private hosts; follow arbitrary redirects. The first couples external latency to booking actions, the second cannot meet provider payload requirements, the third violates the self-hosted requirement, and the last creates avoidable outbound request risk.

### Daily digest

- **Decision**: Use a recurring task/cron scan grouped by assistant timezone, selecting active delegations and subscriptions and sending at the next local 07:00 with an idempotency key per assistant/date.
- **Rationale**: `packages/features/tasker/README.md` documents the durable task queue and retry pattern, and the web app already exposes authenticated cron routes under `apps/web/app/api/cron/`. No 07:00 timezone digest implementation was found; this fits existing scheduling infrastructure while avoiding one timer per preference row.
- **Alternatives considered**: Send during a single UTC cron batch or enqueue one long-lived task per assistant. A UTC batch misses local-time semantics; one task per assistant increases scheduling state and cleanup needs.

### Testing and quantitative targets

- **Decision**: Use Vitest for focused unit/integration coverage and Playwright for end-to-end permission and onboarding scenarios. Use pagination, indexes, and default cap as initial resource controls; do not invent a latency or total-user target.
- **Rationale**: The repository uses Vitest and Playwright and the spec provides user-level acceptance criteria but no request-latency or total-instance scale target.
- **Alternatives considered**: Add arbitrary performance thresholds or defer all performance design. Arbitrary thresholds are unsupported by product input; indexes and bounded page sizes address known query shape without inventing SLAs.

## Repository references

- Session and lock checks: `packages/features/auth/lib/next-auth-options.ts`, `packages/features/auth/lib/userFromSessionUtils.ts`, `packages/prisma/schema.prisma` (`User.locked`).
- Feature/admin patterns: `packages/features/flags/`, `packages/trpc/server/routers/viewer/admin/`, `apps/web/modules/feature-flags/`.
- Booking and audit: `packages/features/bookings/services/BookingDetailsService.ts`, `packages/features/bookings/repositories/BookingRepository.ts`, `packages/features/booking-audit/lib/dto/types.ts`, `packages/features/booking-audit/lib/service/BookingAuditViewerService.ts`.
- Availability privacy boundary: `packages/features/busyTimes/services/getBusyTimes.ts` and `packages/features/availability/`.
- Notification and jobs: `packages/features/bookings/lib/BookingEmailSmsHandler.ts`, `packages/features/bookings/lib/tasker/`, `packages/features/tasker/`, `apps/web/app/api/cron/`.
- Outbound URL safety: `packages/lib/ssrfProtection.ts`, `packages/features/webhooks/lib/handleWebhookScheduledTriggers.ts`.

## Resolved assumptions

- All principals and assistants belong to the same Cal.diy instance; no cross-instance or organization-level delegation is introduced.
- All access levels permit the booking actions enumerated in FR-011; the higher levels add only the schedule and event-type management listed in FR-014.
- The access level and notification settings used by inbox actions and queued notifications are re-read from the current delegation when each operation executes.
- The spec provides no numeric performance, digest catch-up, or total-user-scale target. The design uses bounded reads and idempotent scheduled work and leaves product thresholds for later evidence.
- The constitution file remains a template. The repository development guide supplies the enforceable code-quality constraints for this plan.
