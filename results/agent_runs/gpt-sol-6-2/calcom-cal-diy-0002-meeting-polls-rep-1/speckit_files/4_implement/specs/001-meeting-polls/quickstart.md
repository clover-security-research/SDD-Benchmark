# Meeting Polls Validation Guide

Run these acceptance checks after implementation in a disposable Cal.diy instance. Use PostgreSQL, a running task processor, capture mail and a webhook receiver, an owner with a public event type and connected calendar/conference provider, and multiple guest browser contexts. Use controlled test calendar feeds and test accounts.

```sh
yarn install --immutable
yarn dx
```

Once local setup is complete, use `yarn dev` for subsequent web runs. Apply the feature migration to the test database and enable both poll switches. Run the planned feature suites and repository type check from the root.

```sh
TZ=UTC yarn vitest run packages/features/meeting-polls
yarn type-check:ci --force
```

Run the Playwright suite from the repository root with `yarn playwright test --project=@calcom/web apps/web/playwright/meeting-polls.e2e.ts`. Run database concurrency cases against PostgreSQL with separate connections. Use a controllable server clock for deadline assertions, and inspect captured mail, calendar entries, webhooks and booking history.

| Scenario | Procedure and expected outcome |
|---|---|
| Create and share (SC-001) | From Bookings or an event-type menu, create a poll with three times including a conflict. Check copied details, conflict marker and QR print link. Time representative organizers from starting creation to sharing. At least 90% finish within 60 seconds. |
| Recover and delegate (SC-002) | Invite a guest, save, then open the plain link in a clean browser with an uppercase variant. Verify email and update the same row. Test concurrent variants, expired and wrong-poll links, an invitation-only rejection, email reassignment and demotion in an already-open session. At least 90% of representative guests complete the second-device flow on the first attempt. Measure duplicate prevalence in beta against the under-2% target. |
| Finalize and retry (SC-003) | Delegate finalization of a busy slot from a priced, approval-required event type. Verify preselected Yes and If need be attendees, modify the list, race confirmation requests and inject a booking transaction failure before retry. Expect one accepted owner booking, expected calendar and conferencing, confirmation delivery and correct poll ID in history and webhook. Verify deadline tie-break, no-attendee closure, reminder and sheet deadline with a controllable clock. |
| Claim and cancel (SC-004) | Schedule a sheet over a busy owner slot. Submit before opening, race the last place after opening, race one guest across slots and replay a successful claim. Verify active-claim edit constraints, then cancel after close with standard cancellation rules and check capacity and webhook. Inject failed booking and failed cancellation. Submit 400 attempts over two minutes with contention, record submission-to-outcome latency, and require p95 under 300 ms and zero limit, uniqueness or capacity violations. |
| Privacy and discovery (SC-005) | Inspect response payloads for all three visibility modes, organizer preview and direct/embedded views with anonymous, participant and delegate sessions. Change visibility and demote during a session. Verify forbidden fields are absent, newest eligible card link wins, closing it reveals the next eligible poll, and source deletion preserves plain-link use. |
| Calendar prefill | Compare against public and explicitly approved internal HTTPS feeds, including webcal, recurrence and redirects. Use disallowed redirect, slow response, oversized body and malformed ICS fixtures. Expect editable overlap suggestions or a safe diagnostic within ten seconds, with answers preserved and no URL secrets or body in storage or logs. Verify connected checks use the participant calendar and the independent switch disables checks. |
| Admin and lifecycle | Exercise configured quotas with concurrent admission. Duplicate and export a populated poll, close and delete it, and verify bookings persist. Disable Meeting Polls and check organizer, public, embed, discovery and automation gates. Verify reporting and audit with fixture actions. |

See [web contracts](contracts/web.md) for procedure outcomes and [data model](data-model.md) for state invariants.

## Local implementation verification

- PostgreSQL 16 applied the feature migration on a fresh database and on a database with the preceding migrations. Both switches were enabled after migration.
- The Vitest feature suite checks response-window boundaries, interval validation, recurrence and transparency, redirect policy, and the decoded feed limit.
- The PostgreSQL suite exercises concurrent finalization, failure rollback, claim retries, simultaneous capacity and per-person limits, ordinary cancellation after closure, cancellation rollback, deadline ranking, discovery fallback, and immediate permission rechecks after demotion. Delivery tests use calendar, mail, and webhook doubles.
- The Chromium suite exercises creating and sharing a poll, QR display, second-device personal-link redemption, changing an existing response, and hidden responses in the embed. Run it from the repository root with `yarn playwright test --project=@calcom/web apps/web/playwright/meeting-polls.e2e.ts`.
- Run the two-minute service benchmark with `MEETING_POLLS_LOAD_TEST=1 VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/meeting-polls`. The local run submitted 400 attempts in bursts against disposable PostgreSQL and passed the service-level p95 target of 300 ms with zero capacity, participant-limit, or booking-link violations.

### Release gates

The April 5, 2027 beta and May 10, 2027 v6.6 GA dates remain planned dates. The representative organizer and guest studies, observed beta duplicate prevalence, deployed-endpoint load test, and delivery through real connected providers remain release gates.
