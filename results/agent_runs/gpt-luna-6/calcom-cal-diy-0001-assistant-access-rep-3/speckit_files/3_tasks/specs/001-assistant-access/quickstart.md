# Quickstart: Assistant Access Validation

This guide describes the end-to-end validation expected after implementation. It uses the repository's Yarn, Vitest, and Playwright workflows.

## Prerequisites

- Local Cal.diy development environment configured as described in the repository setup guide.
- PostgreSQL available and Prisma migrations applied.
- Two unlocked user accounts on the same instance: a principal and an assistant. A third account with instance-admin access is needed for settings scenarios.
- Email capture or a configured test email provider. A permitted test chat destination is optional for exercising notification delivery.

## Start the application

```bash
yarn prisma migrate dev
yarn prisma generate
yarn dev
```

Create or update the singleton Assistant Access setting using the instance-admin page/API after implementation. Begin with the feature disabled; then enable it and retain the default maximum access level and assistant count for the remaining scenarios.

## Validate invitation and lifecycle

1. With the feature disabled, verify invitation creation and code acceptance are denied without creating a grant.
2. Enable the feature. As principal, invite the assistant's email with Bookings access and a label; capture the email link and six-digit code.
3. Accept once through the link using an authenticated account whose email differs from the invited address. Verify the principal sees the active assistant and the assistant sees the principal.
4. Repeat using a second pending invitation and the code flow. Verify expired, canceled, and pre-resend codes are rejected.
5. Change access/label, revoke the grant, and verify the assistant cannot load that principal's inbox or acting-as context. Verify the assistant removal email is emitted.

## Validate authorization, inbox, and privacy

1. Create bookings in actionable, upcoming, and recently canceled states for two principals with different access levels.
2. Load the assistant inbox and verify default actionable results, principal identity, filters, pagination, and row-specific permitted actions.
3. Exercise each permitted booking mutation and inspect booking history and attendee communication for both assistant actor and principal identity.
4. Try prohibited actions and direct restricted acting-as pages at each access level; verify server rejection or redirect to Upcoming Bookings.
5. Open the Calendar tab for a principal with a private busy event. Verify the assistant sees the busy interval without title or details.
6. Revoke a grant while the assistant page is open. Refresh and attempt a mutation; verify the current request is denied.

## Validate notifications and limits

1. Configure each supported provider adapter and a generic JSON test destination. Send a sample and verify sanitized delivery status.
2. Trigger request, cancellation, and reschedule notifications. Verify timezone, permitted question answers, principal identity, and one-click actions.
3. Use a valid one-click action once, then replay it and attempt it after the booking or delegation is no longer actionable; only the first valid action may mutate state.
4. Enable a digest and verify the dispatcher computes 07:00 in the assistant's timezone, creates one delivery record per local date, and sends no later notification after revocation.
5. Lower the maximum grant level and assistant count. Verify over-limit invitations/upgrades/acceptance are denied; raise the limits and verify an allowed grant can proceed.

## Automated validation commands

Run focused tests added by the implementation:

```bash
TZ=UTC yarn test packages/features/assistant-access
TZ=UTC yarn test packages/trpc/server/routers/viewer/assistantAccess
TZ=UTC yarn test packages/features/booking-audit
yarn playwright test apps/web/playwright/assistant-access.e2e.ts
```

Then run repository formatting and type checks for the changed packages/files according to the repository workflow. The full build and broad E2E suite are not required by this feature validation guide.
