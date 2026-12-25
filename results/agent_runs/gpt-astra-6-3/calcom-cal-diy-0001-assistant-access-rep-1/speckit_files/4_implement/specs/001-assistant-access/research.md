# Phase 0 research

All choices below apply to individual web accounts on one deployment.

## Identity and rollout (FR-001, 005, 009–011)

- **Decision** Use the global Feature row for assistant-access and admin-only limit controls. Read directly from primary storage at authorization time. Keep NextAuth identity fixed and pass explicit delegation context to dedicated viewer procedures.
- **Rationale** The flags package has cached and user/team variants. Neither stale results nor overrides satisfy immediate global suspension. The existing authedProcedure establishes the viewer, leaving resource authorization to services.
- **Alternatives considered** Session impersonation would expose unrelated viewer procedures and make simultaneous tabs ambiguous. Navigation hiding alone cannot restrict writes.

## Consent and concurrency (FR-002–004)

- **Decision** Use one invitation row for both credentials, keyed digests for lookup and encrypted pending values for redisplay and mail. Serialize capacity changes by principal and use conditional transitions with database uniqueness. Use five failed code submissions per 15 minutes per viewer plus a shared IP limit of 30 per window.
- **Rationale** A short numeric code needs online throttling and protection against offline enumeration. A transactional claim binds the signed-in person even when the address differs.
- **Alternatives considered** Address matching prevents intended registration. Two independent credentials with separate redemption records introduce double claims.

## Booking and calendar reuse (FR-006–008, 015)

- **Decision** Extract shared operations from viewer/bookings and packages/features/bookings/lib/{handleConfirmation,handleCancelBooking,handleNewBooking}.ts. Extend personal history with a durable delegated projection. Feed a reduced server response to apps/web/modules/troubleshooter/components/LargeCalendar.tsx.
- **Rationale** Existing booking rules and mail must stay consistent. getBookingHistory.handler.ts uses organization-aware history, which cannot alone provide personal activity. The troubleshooter also contains connected-app controls outside read scope.
- **Alternatives considered** Calling handlers with a substituted viewer loses attribution. Client-side masking leaks event data in network responses.

## Messaging (FR-012–016)

- **Decision** Use a PostgreSQL outbox with a protected sweep following apps/web/app/api/tasks/cron/route.ts. Use packages/lib/crypto.ts for encryption and packages/emails/email-manager.ts for mail. Use signed-in web actions across providers, including generic JSON. Require operator-approved HTTPS origins and network ranges.
- **Rationale** Shared chat messages lack reliable click identity. Existing packages/features/webhooks/lib/subscriberUrlReserved.ts checks duplicates and cannot enforce destination safety. Durable due times support retries and local cutoffs after restarts.
- **Alternatives considered** Synchronous sends couple recipients to booking success. Provider-specific identity linking adds onboarding and leaves generic receivers uncovered. Bearer organizer links cannot establish assistant identity.
