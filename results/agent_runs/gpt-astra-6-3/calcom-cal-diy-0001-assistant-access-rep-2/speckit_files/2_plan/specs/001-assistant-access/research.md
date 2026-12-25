# Phase 0 — Assistant Access decisions

## Authority and identity

**Decision** — Seed an operational assistant-access Feature disabled via packages/prisma/migrations following agents/rules/data-prisma-feature-flags.md. Register in packages/features/flags/config.ts. Use the existing admin/flags screen and admin/toggleFeatureFlag.procedure.ts. Read the global database value directly alongside policy for authorization.

**Rationale** — Feature supports user and team assignments. Suppress these for this slug in UI and server. Cached rollout checks cannot enforce immediate suspension.

**Alternatives considered** — Team roles exclude individual accounts. Replacing the NextAuth user would expose unrelated routes. Carry explicit grant and mode in tab-local navigation and typed calls, preserving the authenticated actor.

## Invitations and scope

**Decision** — Exchange a random fragment secret for a short-lived opaque HttpOnly continuation before authentication. Use a fixed same-origin return path through signup and login. Require explicit authenticated acceptance. Reserve one slot per live invitation.

**Rationale** — An alias is a delivery address. Only redemption establishes identity. Replacing the reservation with a grant keeps occupancy constant. After a cap reduction permit redemption only if resulting occupancy fits.

**Alternatives considered** — Email equality breaks aliases. Query-string secrets leak into logs. A plain code hash is enumerable, so use keyed lookup and separately encrypted display.

## Booking consistency

**Decision** — Extract the decision boundary from packages/trpc/server/routers/viewer/bookings/confirm.handler.ts for organizer, API, existing links and delegated callers. Commit a conditional transition and durable effects before dispatch. Merge delegated records in packages/features/booking-audit/lib/service/BookingHistoryViewerService.ts.

**Rationale** — Independent handlers could both send effects. Optional audit processing cannot guarantee the principal's activity view.

**Alternatives considered** — A client lock cannot coordinate chat and organizer decisions. Existing organizer links cannot express grant revocation. Use opaque grant-bound links including wrappers for management actions.

## Notifications

**Decision** — Follow packages/features/tasker/tasks/webhookDelivery.ts for dispatch and apps/web/app/api/cron/bookingReminder/route.ts for authenticated minute ticks. Use PostgreSQL for deduplication and due times. Resolve local dates with existing timezone-aware utilities.

**Rationale** — Durable records survive restarts and allow live preference checks. Global UTC schedules drift across daylight changes.

**Alternatives considered** — Inline sends couple booking success to chat uptime. Keep packages/lib/ssrfProtection.ts strict for ordinary webhooks. A dedicated transport can handle explicit internal approvals and manual redirects like packages/features/webhooks/lib/sendPayload.ts without broadening global access.

## Resolved conventions

**Decision** — Use principal-local booking start dates for filters, cancellation occurrence for recency, UTC reporting periods and an assistant-local digest date. Shared decisions use a fragment landing page with automatic POST on human navigation, suppressing previews and prerendering.

**Rationale** — GET must be inert. One-click bearer access cannot prove the clicker's identity or eliminate risk from script-running scanners. Disclose this when configuring chat.

**Alternatives considered** — An extra confirmation would break one-click decisions. A single assistant timezone for display would obscure the represented calendar.
