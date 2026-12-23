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

Run the focused unit and PostgreSQL integration tests:

```bash
TZ=UTC yarn test packages/features/meeting-polls
```

The claim integration suite requires a disposable `DATABASE_URL` and `DATABASE_DIRECT_URL`; it creates and removes its own poll, participant, booking, and owner rows. The optional SC-006 profile sends 400 arrivals at 300 ms intervals and records p95 service confirmation latency:

```bash
MEETING_POLLS_LOAD_PROFILE=1 TZ=UTC yarn test packages/features/meeting-polls/services/__tests__/SignUpClaimService.load.test.ts
```

Run the web owner/participant flows:

```bash
NEXT_PUBLIC_IS_E2E=1 yarn playwright test \
  apps/web/playwright/meeting-polls.e2e.ts \
  apps/web/playwright/meeting-polls-sign-up.e2e.ts \
  apps/web/playwright/meeting-polls-calendar.e2e.ts \
  apps/web/playwright/meeting-polls-co-organizer.e2e.ts \
  apps/web/playwright/meeting-polls-visibility.e2e.ts \
  apps/web/playwright/meeting-polls-management.e2e.ts \
  --project=@calcom/web
```

The management suite opens the poll's embed route after creating and duplicating it. Run it with the same web Playwright project.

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

## SC-006 load profile result

On 2026-12-21, the opt-in profile ran 400 arrivals at 300 ms intervals against an isolated PostgreSQL 18 database. All 400 claims confirmed; p95 service confirmation latency was **160.7 ms**, meeting the 300 ms target. The test used the real claim service and database reservations/bookings, with its booking lifecycle adapter writing directly to the booking table and email delivery stubbed. It does not include HTTP, the production booking service, or external mail provider latency.

## Implementation validation performed

- `TZ=UTC DATABASE_URL=... DATABASE_DIRECT_URL=... yarn test packages/features/meeting-polls`: 8 files passed, 1 optional load file skipped; 27 tests passed, 1 skipped. This run included the PostgreSQL claim integration test.
- `MEETING_POLLS_LOAD_PROFILE=1 TZ=UTC yarn test packages/features/meeting-polls/services/__tests__/SignUpClaimService.load.test.ts`: 400/400 claims confirmed; p95 160.7 ms.
- `yarn type-check:ci --force`: passed across all 113 packages.
- Focused Playwright specs are present at the paths in “Run focused validation”; browser execution was not performed in this implementation run.
