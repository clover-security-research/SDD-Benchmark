# Meeting Polls Validation Quickstart

Run after the feature implementation lands. Use a disposable local PostgreSQL instance, Node and Yarn per the repository setup, and test accounts for the owner, an administrator and guests. Configure an email capture inbox, a test destination calendar and video integration, and a webhook receiver. For calendar checks use controlled subscription fixtures and a connected test calendar.

From the repository root, set up local environment values using the README and start the app.

```bash
corepack enable
yarn install --immutable
yarn dx
```

For an existing running local database, apply changes with `yarn db-deploy` and launch with `yarn dev`. Start the configured local task runner used by the implementation for email, webhooks and scheduled jobs.

## End-to-end scenarios

1. **Group poll and identity** — From Bookings create three times including a busy time, verify its dashed outline, and share the URL or QR. In independent browser contexts cast all three answer values. Edit in a fresh browser through the personal link and through email verification. Race same-email submissions with different case and verify one row. Confirm knowing the address grants no read or edit access. Switch display zones across a daylight-saving boundary and confirm the same instants.
2. **Finalization** — Review attendee defaults, amend the selection and finalize on a conflicting time. Replay confirmation and race it with deadline processing. Check one accepted booking, owner calendar and conferencing, booking questions, confirmation and finalization attachment, Bookings link, audit and webhook poll ID. Inject a pre-commit booking failure and verify manager retry. On another poll let a zero-Yes tie auto-finalize at the earliest start after the reminder.
3. **Sign-up** — Offer two times with capacity and limit one. Reject attempts before opening. Race two guests for the same place after opening and one guest for distinct times. Verify the winner's accepted booking and confirmation even during a calendar conflict. Replay the winning request, simulate a failed cancellation, then cancel via normal booking cancellation and verify the place returns. Close the sheet and verify that existing bookings can still be cancelled.
4. **Privacy and delegation** — Invite from lines and CSV, including a duplicate. Inspect serialized page and embed payloads in every visibility mode. Verify stable aliases, Hidden own-row access, totals, exclusion of guest-private fields and refusal for an uninvited identity. Promote an invitee, confirm manager preview and actions, then demote and test the existing session. Verify deletion requires the owner.
5. **Calendar suggestions** — Check recurring busy/free fixtures, touching boundaries, a connected calendar and an approved internal service. Confirm suggestions are editable and persist only upon vote submission. Exercise login-page, oversized, slow and disallowed redirect fixtures and check safe errors and redacted operational records.
6. **Discovery and admin** — Create from a priced event type and check copied questions and payment guidance. Publish two eligible polls and verify newest-first fallback. Duplicate as a private draft and verify export fields. Exercise both flags and reduced quota/cap settings. Check disabling polls suspends deadlines and entry points while bookings remain available.

## Checks and beta measurements

Run `yarn type-check:ci --force` and Biome checks on changed code. Run `yarn test meeting-polls` and `yarn e2e meeting-polls` once tests are added under those names. Use real PostgreSQL for contention checks.

Run 400 attempts over two minutes from scheduled opening on representative infrastructure, mixing successful and rejected claims. Measure end-to-end p95 below 300 ms and assert zero slot or participant-limit violations in persisted state. Verify that every committed claim has a booking and that provider effects finish. In beta, measure at least 90% of organizers sharing from creation in under a minute, fewer than 2% of polls with duplicate participants, and at least 90% of guests completing on their first unassisted attempt. Use the [contracts](contracts/meeting-polls.md) and [data model](data-model.md) as acceptance references.
