# Assistant Access Validation Guide

This guide validates the planned feature after implementation. See [the data model](data-model.md) for lifecycle rules and [the interface contract](contracts/assistant-access.md) for procedure and notification behavior.

## Prerequisites

- A configured local Cal.diy environment and PostgreSQL database (`.env` populated from the repository's environment template).
- Two signed-in test users to act as principal and assistant. A third user is useful for invite-code and capacity edge cases.
- The Assistant Access migration and generated Prisma client from the implementation branch.
- For chat scenarios, a test receiver or supported chat destination reachable from the local instance.

## Start the app

From the repository root:

```bash
yarn install
yarn prisma generate
yarn dev
```

Apply the feature migration to the configured database using the repository's normal migration workflow before running scenarios.

## Focused automated validation

Run the feature service/router tests and the web end-to-end scenario added during implementation:

```bash
yarn test packages/features/assistant-access
NEXT_PUBLIC_IS_E2E=1 yarn playwright test --project=@calcom/web apps/web/playwright/assistant-access.e2e.ts
```

Expected result: invitation lifecycle, authorization, booking-action attribution, privacy filtering, notification preferences, and revocation scenarios pass. The inbox and assistant activity queries return only rows allowed by the active delegation and selected filters.

## Manual acceptance scenarios

1. **Invite by link and code**: Enable Assistant Access as an instance admin. As the principal, invite an email at a selected level. Confirm the pending row shows its six-digit code and link. Resend and verify the previous code/link no longer works and the expiry restarts. Accept once by link and once by code using different assistant accounts; the principal receives an email notice.
2. **Identity and separate accounts**: Accept an invitation while signed in to an account whose email differs from the invited email. Verify the assistant remains in their own account and can see all their active principals without merging calendars or profile data.
3. **Inbox permissions**: Give an assistant two principals with bookings in requested, upcoming, and cancelled states. Verify principal labels, default action-needed view, filters, pagination, and allowed individual actions. Confirm booking history and attendee messages identify the assistant and principal.
4. **Act-as access levels**: Switch to each principal and back without signing out. Verify the banner shows the principal and level. Try allowed and disallowed pages through navigation and direct URLs, including Settings → Assistants. Confirm restricted routes return to the principal's Bookings → Upcoming page and restricted tRPC actions fail server-side.
5. **Calendar privacy**: Open a principal's week schedule with a busy interval sourced from a private connected calendar. Verify only free/busy is shown; no event title, description, or attendees appear in page data or network responses.
6. **Revocation and lockout**: Remove a delegation while the assistant has the inbox or principal workspace open. Verify the next request is denied, the principal disappears from Act as choices, and later notifications/digests are suppressed. Repeat with an account lock and account deletion.
7. **Chat messages and actions**: Configure each adapter and a generic destination; send a sample and inspect bounded status/body output. Trigger request, cancellation, and reschedule events, verifying only subscribed notifications send and only notification-approved answers are included. Use Accept/Decline links without signing in; verify replay, expiry, stale booking, and revoked delegation do not mutate state.
8. **Self-hosted destination behavior**: On a self-hosted test instance, send to a reachable internal destination that redirects to another permitted internal endpoint. Verify redirect handling, timeout, body limit, and cloud-metadata blocking.
9. **Digest timing**: Set the assistant time zone and enable the digest. Trigger or advance the scheduled task around 07:00 local time; verify one digest per assistant/local date, correct time-zone formatting, and no duplicate or post-revocation delivery.
10. **Instance policy**: Disable the feature and verify invite, acceptance, inbox, and act-as operations are denied. Re-enable with a lower maximum access and cap; verify a principal cannot exceed either limit, including with concurrent pending invites.

## Expected outcomes

- Every account-based request rechecks current feature state, delegation state, and access level.
- No action or notification exposes private connected-calendar event details or notification-disallowed answers.
- Invitation, chat action, and booking links are rejected when expired, cancelled, consumed, or no longer valid for the current booking/delegation.
- Booking actions remain available when a chat destination fails, and failed chat delivery is visible through its returned sample result or task delivery status.
