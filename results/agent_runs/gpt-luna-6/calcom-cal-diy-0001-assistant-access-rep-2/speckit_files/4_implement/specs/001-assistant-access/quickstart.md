# Quickstart: Assistant Access Validation

This guide is for validating the implementation after the separate tasks/implementation steps have added the feature. It does not create or run tests as part of this planning step.

## Prerequisites

- Cal.diy development dependencies installed, a working local PostgreSQL database, and the environment configured according to the repository development guide.
- `CALENDSO_ENCRYPTION_KEY` configured, because invitations and webhook URLs use existing encryption utilities.
- One instance administrator account, one principal account, two assistant accounts, and a test attendee account.
- A test Discord webhook or generic JSON receiver reachable from the app. For a self-hosted internal service scenario, use a controlled local/test network endpoint rather than a production service.

## Start the application

After the implementation's Prisma migration is present, apply it and regenerate Prisma types using the repository's established Prisma workflow:

```bash
yarn prisma migrate dev
yarn prisma generate
yarn dev
```

The test instance should initially have Assistant Access disabled. Use an isolated development database and webhook endpoint.

## End-to-end scenarios

### 1. Instance enablement and limits

1. Sign in as the instance administrator and open **Settings → Admin → Assistant Access**.
2. Confirm Assistant Access is disabled by default and new invitation/join controls are unavailable to users.
3. Enable Assistant Access, keep the default maximum Full calendar management and 10 assistants, then lower the maximum level to Bookings for a limit check.
4. Sign in as a principal and create an invitation above the configured maximum. Expect a clear validation error and no partial invitation. Select Bookings and expect a pending invitation with a six-digit code.

### 2. Invitation acceptance and lifecycle

1. Open the invitation link while signed out; sign in or register as Assistant A.
2. If Assistant A's sign-in email differs from the invite address, accept and confirm the assistant's account becomes the active delegate.
3. Confirm the principal receives an email naming the assistant and granted level.
4. Invite Assistant B, accept with the six-digit code, and confirm the principal's invitation changes to active.
5. For a separate pending invitation, resend and verify the previous link/code is rejected while expiry remains 14 days after original creation. Cancel another invite and verify neither token can be redeemed.

### 3. Multi-principal inbox and booking actions

1. Give Assistant A active delegations to two principals with different booking states and access levels.
2. Open **Assistant Inbox**. Verify principal labels, pending requests, today's/upcoming bookings, and recent cancellations are visible only for served principals.
3. Filter by principal, status, and date range. Verify the default shows all principals and requests needing action.
4. Perform a permitted confirmation or decline with reason and inspect booking history plus attendee-facing notification. Both must identify Assistant A acting on behalf of the selected principal.
5. Attempt an action or booking belonging to an unserved principal. Expect access denied with no record details.

### 4. Acting-as tier enforcement and immediate revocation

1. Switch into a principal and verify the banner identifies the principal and access level and offers a return/switch option.
2. For Bookings access, open a restricted availability or event-type route directly. Expect redirect to that principal's upcoming bookings.
3. Update the level to Bookings & availability and verify schedule pages become available while event types and connected-calendar conflict settings remain restricted. Grant Full calendar management and verify those pages are available.
4. Remove the assistant while their acting-as context remains open. Refresh a principal booking/API request and verify it is immediately denied and the principal disappears from inbox and account switching.
5. Lock a user account and verify its delegations no longer authorize reads/actions; delete a test user and verify related access is removed.

### 5. Calendar privacy

1. Give a principal a busy interval from a personal calendar event with a recognizable private title and description.
2. Open that principal's Inbox Calendar tab as an authorized assistant.
3. Verify the week view aligns with the availability troubleshooter and shows the busy interval only. Inspect the API response and confirm it contains no private title, description, event metadata, or attendee details.

### 6. Chat notification and digest

1. Configure a Discord webhook or generic JSON webhook for one active delegation. Enable request, cancellation, and reschedule notifications; keep an unmarked booking-question answer and a marked answer on the test booking.
2. Send a sample notification and verify status and bounded response details are shown without exposing the webhook URL.
3. Create a booking request and verify the outgoing message contains the principal, event type, principal-local time, attendee name/email, and only the marked answer. Verify actions are present only when the request needs confirmation.
4. Exercise Accept and Decline with fresh tokens. Verify each succeeds once, the token cannot be replayed, and a token from a removed delegation fails.
5. Enable the daily digest and run the scheduler/task at a controlled 07:00 assistant-local time. Verify only that assistant's active principal events are included. Revoke a delegation before a queued delivery and verify it is omitted.
6. Exercise a redirect to a permitted target and to a disallowed metadata target. Verify each redirect hop is validated and failed delivery does not modify booking state.

## Automated validation commands

After implementation adds the planned suites, run the focused Vitest coverage and Assistant Access Playwright flow:

```bash
yarn test packages/features/assistant-access
yarn test packages/trpc/server/routers/viewer/assistantAccess
yarn playwright test apps/web/playwright/assistant-access.e2e.ts
```

The suites should cover policy tiers, invite expiry/replay/rate limits, transaction constraints, locked/revoked accounts, explicit booking response projections, webhook URL and redirect validation, notification idempotency, digest timezone boundaries, and the end-to-end scenarios above.
