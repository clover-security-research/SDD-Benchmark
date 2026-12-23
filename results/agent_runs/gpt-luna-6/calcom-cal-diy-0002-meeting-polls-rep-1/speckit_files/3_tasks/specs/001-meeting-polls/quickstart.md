# Meeting Polls Validation Quickstart

This guide defines the end-to-end checks for the implementation. Use a local Cal.diy development environment, a disposable PostgreSQL database, test mail capture, and seeded owner/participant accounts. Keep these tests in the relevant Vitest and Playwright suites as implementation lands. See [data-model.md](data-model.md) and [contracts/app-contract.md](contracts/app-contract.md) for persistence and access rules.

## Prerequisites

- Node.js version supported by the checked-out Cal.diy workspace, Yarn, Docker, and configured local environment files.
- Local PostgreSQL available through the repository's development setup; test mail capture configured as for existing web tests.
- Administrator, organizer, and participant test identities. Participant tests must include unauthenticated browser contexts.
- Meeting Polls enabled and test limits configured. For calendar checks, use a controlled local test calendar fixture and an administrator-authorized destination; never test with a real participant calendar URL.

## Prepare the application

```bash
yarn install
yarn dx
yarn prisma generate
yarn dev
```

`yarn dx` initializes the repository's local database and seed data. Use only a disposable development database.

## Run focused validation

After implementation adds these suites, run the focused unit/integration tests:

```bash
TZ=UTC yarn test packages/features/meeting-polls
```

Run the web owner/participant flows:

```bash
NEXT_PUBLIC_IS_E2E=1 yarn playwright test apps/web/playwright/meeting-polls.e2e.ts --project=@calcom/web
```

Run the embed flow using the repository's established embed test setup and its Meeting Polls embed scenario. If the scenario is kept in a separate file, invoke that focused file with the embed project's configured command.

## Validation scenarios and expected outcomes

### Group poll and participant privacy

1. Create a group poll with 3–10 proposed times, an open link, and `EVERYONE` visibility. Confirm it is reachable by its unlisted URL and absent from public directories/search.
2. Submit answers from two unauthenticated participants. Return from a second browser using a participant's personal link and submit again with email casing/whitespace changes. Confirm one normalized-email row is updated and answers are upserted.
3. Repeat with `HIDDEN` and `ANONYMOUS` visibility. Confirm hidden mode returns only the caller row plus totals, anonymous labels remain stable, and no participant response contains another participant's email.
4. Enable invited-only access. Confirm an invitee can answer through either the personal or plain poll link and an uninvited email is rejected without disclosing participant existence.
5. Finalize manually with a proposed and a manually entered time in separate runs. Confirm exactly one standard booking, correct owner/attendee details, booking history/notifications, and refusal of later answers.

### Sign-up capacity and cancellation

1. Create a sign-up sheet with a known capacity and per-participant limit. Claim slots below the limits and confirm each success has one standard booking receipt.
2. Race more requests than the final available place using independent clients. Confirm confirmed claims never exceed capacity, the participant limit never races past its cap, and retrying the same idempotency key does not create another booking.
3. Simulate booking creation failure. Confirm the claim is not reported as confirmed and reserved counters are recovered.
4. Cancel a claim through the normal cancellation route. Confirm the booking cancellation is visible in history/notifications and capacity is reusable only while the sheet remains open and before its deadline.
5. Run the race under the SC-006 profile (400 arrivals over two minutes) and record successful-claim p95 end-to-end latency; target is at most 300 ms.

### Calendar checks and deadline behavior

1. Check a valid controlled iCalendar fixture with busy periods overlapping selected times. Confirm only overlap-derived Yes/No suggestions are returned and remain editable before save.
2. Check malformed/non-calendar content. Confirm a useful error with a sanitized preview no longer than 300 characters. Verify URL/body do not appear in database records, application logs, or activity history.
3. Exercise timeout, oversized response, redirect to a disallowed address, DNS failure, and denied self-hosted network cases. Confirm safe rejection; separately verify an administrator-authorized self-hosted fixture can be read.
4. Let a poll deadline pass while a response/claim is pending. Confirm the late write is rejected. Confirm auto-finalization uses the greatest Yes count, earliest-time tie break, Yes/If-need-be attendee selection, and the no-Yes close-and-notify path. Confirm sign-up deadline only closes the sheet.

### Organizer, embed, administration, and lifecycle

1. Promote a participant to co-organizer and open their personal management link. Confirm allowed management/finalization operations work, deletion is denied, and revocation removes management rights on the next request.
2. Create from an event type and duplicate a poll. Confirm copied event details/questions and invitee list, but fresh slug/tokens and no copied answers, claims, or bookings. Confirm a deleted source event type does not break the snapshot.
3. Test owner list/create, CSV export fields, QR/link sharing, event-type latest-open-poll link, and finalized-booking navigation.
4. Set/disable administrator limits. Confirm new/upgrade default enablement and that disabled or over-limit operations are refused server-side.
5. Open the public poll through both its normal page and existing embed experience. Confirm time-zone switching changes presentation only and does not alter stored instants.

## Expected completion evidence

- Focused service tests cover normalization, visibility, access control, deadline state, automatic tie/no-Yes rules, and idempotency.
- PostgreSQL integration tests demonstrate no capacity or participant-limit overrun under concurrency.
- Playwright demonstrates primary owner, unauthenticated participant, co-organizer, and embed flows.
- Calendar service tests cover destination policy, redirect/DNS controls, timeouts, response-size limits, no URL retention, and the 300-character preview bound.
- Load validation records p95 sign-up confirmation latency against the 300 ms target.
