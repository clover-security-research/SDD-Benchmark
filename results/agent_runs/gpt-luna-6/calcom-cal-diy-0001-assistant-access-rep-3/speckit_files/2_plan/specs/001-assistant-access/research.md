# Research: Assistant Access

## Decisions

### Instance enablement and limits

- **Decision**: Store `enabled`, `maxAccessLevel`, and `maxAssistantsPerPrincipal` in one singleton `AssistantAccessSettings` record. Initialize it disabled, with `FULL_CALENDAR_MANAGEMENT` and 10 as the limits. Expose updates only to instance administrators. Treat absent settings as disabled and use the documented defaults only when initializing the record.
- **Rationale**: Existing `Feature` flags in `packages/prisma/schema.prisma` and `packages/features/flags/` represent boolean release flags, not numeric access limits. A single persisted configuration avoids a split state between a feature flag and a second settings store and directly represents the FR-001/002 controls.
- **Alternatives considered**: Reuse `Feature.enabled` plus environment variables for limits; rejected because runtime administration cannot set both limits and enabling state coherently. Per-user or team flags; rejected because the requirement is instance-wide.

### Delegated identity and authorization

- **Decision**: Add an explicit delegated acting-as context that retains the authenticated assistant as the actor and resolves the principal as the effective calendar owner. Keep this distinct from the support/admin `impersonatedBy` session flow in `packages/features/auth/lib/` and `packages/types/next-auth.d.ts`. Check the active grant, feature enablement, current grant level, and requested resource on every protected request. Clear acting-as context when the assistant switches back or the grant is revoked.
- **Rationale**: Existing impersonation is designed for support/admin use and has different security and audit semantics. A client-held principal ID or stale session claim cannot serve as authorization after revocation or a level change.
- **Alternatives considered**: Reuse `impersonatedBy`; rejected because it conflates the human actor and represented user and does not encode scoped delegated permissions. Trust the acting-as state without a fresh grant lookup; rejected because revocation must apply immediately.

### Booking access, actions, and audit

- **Decision**: Query the inbox through a principal-scoped service that uses active delegations and existing booking filters/pagination. Route permitted mutations through existing booking services/handlers after a fresh permission check, rather than duplicating status transitions. Extend the booking-audit event context to identify both assistant actor and principal represented; use it in booking history and attendee-facing communication.
- **Rationale**: Booking listing and mutation patterns already live in `packages/trpc/server/routers/viewer/bookings/`; booking history and structured audit behavior live under `packages/features/booking-audit/`. Reuse preserves current booking invariants and recording behavior.
- **Alternatives considered**: Implement a second booking mutation stack in the new feature package; rejected because state rules and side effects would drift. Record the principal as the only actor; rejected because it hides who took the action.

### Access-level mapping

- **Decision**: Define a central server-side policy map for `BOOKINGS`, `BOOKINGS_AND_AVAILABILITY`, and `FULL_CALENDAR_MANAGEMENT`. Apply it to inbox actions, acting-as navigation, direct page loads, and tRPC handlers. Put page permission checks in `page.tsx` and redirect restricted acting-as routes to the principal's Upcoming Bookings page.
- **Rationale**: This maps FR-013/016/017 directly and avoids relying on hidden UI controls as security. Existing application guidance requires page checks in `page.tsx`, not `layout.tsx`.
- **Alternatives considered**: Scattered role/level comparisons in components; rejected because the authorization surface spans both UI and backend and could become inconsistent.

### Availability privacy

- **Decision**: Reuse the existing busy/free response behavior in `packages/trpc/server/routers/viewer/availability/user.handler.ts` for assistant calendar weeks. Do not add calendar-event title or description fields to the delegated availability result.
- **Rationale**: The existing handler intentionally returns busy-time data to other users and has tests covering title privacy. That aligns with FR-018/019.
- **Alternatives considered**: Build an assistant-specific event query; rejected because it increases the chance of returning private calendar details and duplicates existing availability behavior.

### Invitations and one-click decisions

- **Decision**: Treat invitation URL and six-digit code as bearer secrets. Store verification hashes for both and encrypt the currently displayable join code for the principal settings screen. Resending rotates both secrets and invalidates the previous values. Require an authenticated session for invite acceptance, independent of account email. For chat Accept/Decline, use an expiring, purpose-scoped, single-use action token and recheck that the booking remains actionable and the delegation remains active when used.
- **Rationale**: The spec explicitly allows any signed-in user with the bearer invitation to join and requires the principal to view the current code. Hashes support verification without retaining usable link secrets; encryption enables the settings UI to show the current six digits. Single-use action tokens prevent a chat link from becoming a reusable general-purpose account credential.
- **Alternatives considered**: Bind acceptance to the invite email; rejected by FR-005. Store raw URL/code; rejected because a database read would disclose reusable bearer secrets. Let one-click links carry normal session credentials; rejected because the action should be narrow and expire.

### Notification scheduling and delivery

- **Decision**: Implement a dedicated assistant-notification adapter service for supported chat formats and generic JSON endpoints. Reuse the existing email manager for invitation and revocation mail. Dispatch daily digests from a cron/tasker entry point using the assistant time zone, persisted idempotency/delivery markers, and a fresh delegation/preference check immediately before send. Treat delivery failures as best-effort and never block inbox or calendar workflows.
- **Rationale**: Existing email and scheduled task patterns are available, while `packages/features/webhooks/` targets Cal.diy's outbound app webhooks and is not a direct adapter for multiple inbound chat formats. A separate adapter preserves provider-specific payload formatting and digest behavior.
- **Alternatives considered**: Send chat notifications inline during booking mutations; rejected because remote failures would affect booking latency/reliability. Reuse the existing webhook subscriber model; rejected because its event contracts and configuration are different from assistant notification preferences.

### Private webhook destinations

- **Decision**: Keep delivery server-side and pass destinations through a centralized outbound-request policy. Support private/self-hosted destinations only where the instance's deployment egress policy permits them; return bounded delivery status without secrets or sensitive response bodies. Do not follow redirects to a new destination. Apply bounded timeouts and payload sizes.
- **Rationale**: FR-021 requires internally reachable destinations, while arbitrary server-side URL delivery crosses a sensitive network boundary. A deployment-controlled egress policy preserves the self-hosted use case without making application code's URL field an unrestricted network proxy.
- **Alternatives considered**: Reject all private destinations; rejected because it contradicts FR-021. Allow unrestricted destinations and redirects; rejected because it expands the request target beyond the configured destination and makes the service unsafe to operate.

### Persistence and lifecycle

- **Decision**: Use dedicated Prisma records for instance settings, delegations/invitations, and per-delegation notification settings/delivery markers. Enforce one active principal-assistant pair and indexed lookups for both user directions, invitation expiry, and due digest work. Revoke grants in application lifecycle handlers before a user is locked/deleted; retain relevant booking audit attribution according to existing audit retention behavior.
- **Rationale**: Feature state has distinct lifecycles, query paths, and security boundaries that do not fit existing `User` or `Booking` fields. Explicit indexes serve inbox and scheduled-job access paths.
- **Alternatives considered**: Store all state in user metadata; rejected because relations, uniqueness, expiration, authorization joins, and delivery idempotency require queryable constraints.

## Resolved planning unknowns

- **Admin settings representation**: Resolved as one singleton database record because current global feature flags are boolean only.
- **Act-as session representation**: Resolved as a dedicated delegated context, separate from support/admin impersonation, with fresh grant authorization on requests.
- **Booking attribution mechanism**: Resolved by extending existing booking-audit context rather than changing the assistant's actor identity.
- **Inbox aggregation**: Resolved as a paginated principal-scoped query over active delegations and existing booking data.
- **Notification delivery**: Resolved as an adapter service plus scheduled digest dispatch, following current email/task patterns.
- **Private destinations**: Resolved as deployment-policy-controlled server-side delivery, honoring the spec's support requirement.

## Repository patterns consulted

- Prisma models and feature flags: `packages/prisma/schema.prisma`, `packages/features/flags/`
- Auth and current admin impersonation: `packages/features/auth/lib/next-auth-options.ts`, `packages/features/auth/lib/getServerSession.ts`
- Booking routers and actions: `packages/trpc/server/routers/viewer/bookings/`
- Availability privacy: `packages/trpc/server/routers/viewer/availability/user.handler.ts`
- Booking audit: `packages/features/booking-audit/lib/`
- Email and scheduled delivery: `packages/emails/`, `apps/web/app/api/cron/bookingReminder/route.ts`, `packages/features/webhooks/lib/tasker/`
