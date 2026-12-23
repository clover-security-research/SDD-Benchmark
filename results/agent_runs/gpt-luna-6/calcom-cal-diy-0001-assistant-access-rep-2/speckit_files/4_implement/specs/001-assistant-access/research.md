# Research: Assistant Access

## Decisions

### 1. Keep assistant identity separate from principal context

**Decision**: Add an Assistant Access policy/service that resolves an active delegation from the authenticated assistant and selected principal on every request. Store acting-as selection only as navigation context; never replace the session user with the principal. Add principal-on-behalf context to booking audit and attendee-facing messages.

**Rationale**: Existing staff impersonation uses `impersonatedBy` in NextAuth and the shell banner, and represents a different, more privileged operation. Booking audit already models a durable actor and JSON context, so it can retain both the assistant actor and principal context without conflating this feature with staff impersonation. Reading the active relationship at use time means tier changes, lock events, and revocation immediately affect requests even if the assistant has an old page or session.

**Alternatives considered**: Reuse `impersonatedBy` or sign in as the principal. Both lose the user/delegation distinction and risk misattributing actions. Trust a principal ID or tier cached in the session. That would delay revocation and access changes.

**Repository evidence**: `packages/features/auth/lib/next-auth-options.ts`, `packages/features/auth/lib/getServerSession.ts`, `packages/types/next-auth.d.ts`, `apps/web/modules/shell/banners/useBanners.ts`, `packages/prisma/schema.prisma` (`AuditActor`, `BookingAudit`), and `packages/features/booking-audit/lib/service/BookingAuditViewerService.ts`.

### 2. Use dedicated invitations, delegation periods, preferences, and instance settings

**Decision**: Persist invitations separately from active/ended delegation periods. Model per-principal preferences against a delegation period. Add one `AssistantAccessSettings` singleton for global enablement, maximum access level, and maximum assistants, with disabled/Full/10 defaults. Give each delegation period a nullable unique active-pair key so a new period can be created after a prior one ends while preserving the pair uniqueness rule for active delegations.

**Rationale**: Invitations can exist before the assistant has an account. Separate lifecycle records make cancellation/expiry and accepted relationship history explicit. The existing feature flag registry (`packages/features/flags/config.ts`) supports booleans and team-level feature assignment, not the required instance-wide settings plus numeric/tier limits, so a dedicated settings record and admin API fit the scope. A nullable unique active-pair key is representable in Prisma/PostgreSQL and lets old ended periods remain available for audit.

**Alternatives considered**: One row for both invitation and relationship makes account linking and repeated delegation lifecycles ambiguous. A team feature flag is not an instance-level rollout. Environment variables are not editable by an instance administrator at runtime.

**Repository evidence**: `packages/prisma/schema.prisma` (`User`, `Feature`, `UserFeatures`), `packages/features/flags/config.ts`, `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/flags/page.tsx`, and `packages/trpc/server/routers/viewer/admin/`.

### 3. Protect invitation and join-code credentials at rest

**Decision**: Generate invitation-link secrets with a cryptographically secure random generator and store only a keyed lookup digest. Generate numeric join codes with a secure random generator; because FR-027 requires principals to view pending codes after creation, store the code encrypted with `CALENDSO_ENCRYPTION_KEY` and a separate keyed digest for constant-time lookup. Clear the encrypted code and digest when the invitation is accepted, canceled, or expires. Apply per-principal, per-account, and per-invitation rate limits to code redemption and resend.

**Rationale**: A six-digit code has a small search space and must be protected from both database disclosure and online guessing. The existing deployment requires `CALENDSO_ENCRYPTION_KEY` and already uses it for encrypted credentials and two-factor secrets. A one-way-only code hash would not satisfy the requirement to display pending codes again in principal settings.

**Alternatives considered**: Store the code in plaintext, which makes a database read sufficient to redeem invitations. Store only a hash, which prevents the required pending-code display. Regenerate a code whenever the settings page opens, which invalidates a code the principal may already have shared.

**Repository evidence**: `packages/types/environment.d.ts`, `apps/web/next.config.ts`, `packages/app-store/*/api/add.ts`, and `packages/features/auth/lib/next-auth-options.ts` use the existing encryption key and `symmetricEncrypt`/`symmetricDecrypt` conventions.

### 4. Route booking and availability work through existing domain capabilities

**Decision**: Build the inbox as a multi-principal read model filtered to active delegations and explicit booking projections. Invoke the current booking handlers for allowed actions and annotate their audit/email context with assistant identity. Reuse the availability troubleshooter's week view through a busy-interval projection that cannot carry personal event titles or descriptions.

**Rationale**: Existing booking operations handle payment, attendee messages, notifications, and booking state transitions. Reimplementing those transitions risks inconsistent state. The troubleshooter is already the requested availability experience, but its assistant-facing data must be projected to busy intervals only.

**Alternatives considered**: Duplicate booking mutations in an Assistant Access router, which would bypass existing side effects. Return existing organizer calendar-event details and hide them only in the UI, which exposes personal details through the API.

**Repository evidence**: `packages/trpc/server/routers/viewer/bookings/_router.tsx`, `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, `packages/trpc/server/routers/viewer/availability/`, `apps/web/app/(use-page-wrapper)/availability/troubleshoot/page.tsx`, and `apps/web/modules/troubleshooter/`.

### 5. Extend booking audit rather than create duplicate activity storage

**Decision**: Keep booking actions in `BookingAudit`, with the assistant as actor and a typed context extension containing the principal/delegation identifiers and on-behalf-of marker. Add a principal-facing query over those records limited to the last 90 days.

**Rationale**: `BookingAudit` is already designed to preserve actor identity and action context independently of a booking's lifecycle. A second assistant activity table would duplicate immutable action history and could drift from booking events.

**Alternatives considered**: Store action rows only on the delegation, which duplicates booking audit history and omits actions from other existing history consumers. Record the principal as actor and assistant in an untyped note, which weakens attribution.

**Repository evidence**: `packages/prisma/schema.prisma` (`AuditActor`, `BookingAudit`), `packages/features/booking-audit/lib/dto/types.ts`, and `packages/features/booking-audit/lib/service/BookingAuditViewerService.ts`.

### 6. Deliver notifications asynchronously and recheck preferences and delegation at send time

**Decision**: Publish assistant notification work from existing booking event flows into the established tasker/Trigger.dev path. Build explicit notification payload projections containing only FR-024 fields and booking-question answers marked for notification display. At delivery and digest execution, re-read active delegation state and current preferences. Schedule local 07:00 digests using the assistant account's current time zone and make task delivery idempotent.

**Rationale**: Booking state changes must succeed even if a chat endpoint is down. The current booking email/SMS pipeline and webhook tasker already separate booking work from delivery. Rechecking at execution prevents queued work from leaking details after revocation or preference changes.

**Alternatives considered**: Synchronous delivery in booking mutations, which couples booking availability to external service response times. Snapshot preferences only when enqueueing, which could send after access is revoked. A fixed UTC digest schedule, which does not meet the assistant-local-time requirement.

**Repository evidence**: `packages/features/bookings/lib/BookingEmailSmsHandler.ts`, `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts`, `packages/features/webhooks/lib/service/WebhookTaskerProducerService.ts`, `packages/features/webhooks/lib/tasker/WebhookTaskConsumer.ts`, and `packages/features/tasker/`.

### 7. Launch with the repository's existing Discord formatter and generic JSON webhook

**Decision**: The v1 native chat format is Discord webhook JSON, plus a generic JSON option. Keep provider formatting behind an adapter so additional channels can be added without changing preferences or booking events.

**Rationale**: The spec does not name providers. Existing webhook integration templates include a Discord-specific payload and generic webhook delivery, but no current Slack or Microsoft Teams webhook adapters were found. This is the narrowest supported v1 choice grounded in existing code; the exact channel set is recorded here as a planning assumption.

**Alternatives considered**: Add Slack and Teams without an existing adapter or an explicit product requirement, increasing provider-specific payload and testing scope. Use generic JSON only, which would not provide a native supported-chat format.

**Repository evidence**: `packages/features/webhooks/lib/integrationTemplate.tsx`, `packages/features/webhooks/lib/sendPayload.ts`, and `packages/lib/ssrfProtection.ts`.

### 8. Permit internal webhooks with validation on save and on every redirect hop

**Decision**: Support HTTP/HTTPS URLs for webhook integrations, including internal destinations required by the feature, while blocking cloud metadata endpoints. Validate the URL on save and immediately before each delivery. Resolve DNS and reject disallowed resolved addresses for hosted deployments; on self-hosted instances allow explicitly supported private destinations. Follow redirects as required, but validate each redirect target and resolved address, cap redirect hops, timeout, and response-body size, and return only a bounded status/body excerpt from sample sends.

**Rationale**: Existing SSRF protection distinguishes self-hosted and hosted deployments and blocks metadata endpoints. Existing generic webhook sends use manual redirect handling, so blindly switching to automatic redirects would bypass validation of each destination. Requirement FR-022 explicitly permits internal self-hosted destinations; the existing hosting distinction provides a safe implementation boundary without silently removing protection.

**Alternatives considered**: Reject all internal addresses, which contradicts FR-022. Follow redirects without revalidation, which lets an allowed public URL redirect to a disallowed target. Reuse only synchronous DNS validation, which does not address hostname resolution/rebinding at send time.

**Repository evidence**: `packages/lib/ssrfProtection.ts`, `packages/trpc/server/routers/viewer/webhook/testTrigger.handler.ts`, and `packages/features/webhooks/lib/sendPayload.ts`.

### 9. Use a token-scoped, unauthenticated action endpoint for chat actions

**Decision**: Mint high-entropy, single-use action capabilities bound to one booking, one delegation, one action, and a short expiry; store only a keyed token digest. The unauthenticated route must recheck that the delegation is active, the booking is still eligible, and the capability has not been consumed before invoking the existing confirm/decline handler. Use a POST mutation endpoint; chat links first open a minimal page that posts the selected action, avoiding state changes from link-preview GET requests.

**Rationale**: FR-025 requires no-login actions, while FR-029 and the spec's revocation assumption require a stale action link to stop working after delegation end. Opaque single-use capabilities avoid exposing booking IDs or accepting arbitrary booking action inputs. A side-effect-free GET is necessary because chat clients commonly preview links.

**Alternatives considered**: Require Cal.diy sign-in, which violates FR-025. Put booking and delegation IDs directly in the URL, which makes identifiers and action scope easy to manipulate. Mutate booking state on GET, which lets link scanners trigger actions before a person opens the message.

**Repository evidence**: Existing authenticated action handlers in `packages/trpc/server/routers/viewer/bookings/` provide the domain behavior; no current anonymous assistant booking-action route was found.

## Resolved Planning Assumptions

- The feature is disabled until an instance administrator enables it; settings default to maximum level Full calendar management and 10 assistants.
- Native v1 chat formatting means Discord plus generic JSON, as decided above.
- Digest timezone follows the assistant's current `User.timeZone`; changing that account value affects the next scheduled delivery.
- Join codes remain readable only to the principal while pending and are erased from the invitation record after terminal state. The code is still accepted by a signed-in user whose email differs from the invitation address.
- Account lock is checked by authorization immediately; lifecycle handling also ends related delegations when lock/delete flows run.
- Booking management is restricted to the principal's existing booking set and uses existing booking action behavior. Organization/team management, shared event types, round-robin, and public booking-page creation remain out of scope.
