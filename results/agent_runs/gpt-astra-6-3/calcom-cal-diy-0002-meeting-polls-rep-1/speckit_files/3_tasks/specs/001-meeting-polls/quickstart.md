# Validate Meeting Polls

Run after implementation from the repository root. Use the repository Node and Yarn environment, a configured local web environment with disposable PostgreSQL, test SMTP inboxes, a test calendar and conferencing account, webhook capture and CRON_API_KEY. Repeat migration on a populated pre-upgrade copy without reseeding it.

```sh
yarn install --immutable
yarn prisma migrate deploy
yarn prisma generate
yarn db-seed
TZ=UTC yarn test polls
yarn type-check:ci --force
yarn dev
```

Open the local web origin with an owner, instance admin, verified respondent and two clean guest profiles. Run the following against both plain and embedded views. Inspect network payloads, calendar, Bookings, mail, webhook capture and [database invariants](data-model.md) against the [contracts](contracts/polls.md).

1. **Panel interview** — Start from a paid approval-required event with questions. Choose Hidden and three times including a dashed exception. Print and scan QR. Invite three addresses plus a mixed-case duplicate. Submit Yes, If need be and No with private responses. Verify two preselected, adjust and confirm twice. Expect one accepted free meeting, correct destination, conference, selected receipts with ICS, linked result, audit and webhook poll ID. Check ordinary bookings still require payment and approval.
2. **Recovery** — Before closing a second invited poll, use the plain link on another device with changed email case. Verify no disclosure or change before confirmation, then one edited row and accurate totals. Try an outsider, wrong poll link and removed member. Compare raw responses across all visibility settings, including comments, export denial and session expiry.
3. **Conference** — Offer two blocked times at limits one. Race two families for one place and one family for both. Verify one winner each, retry, cancel twice and reclaim. Inject transaction failures on creation and cancellation and delivery timeouts after commit. Verify rollback or reconciliation without duplicates. Repeat with manager edits, attempted limit reductions and ordinary booking cancellation.
4. **Delegation** — Promote an invitee, open mailed link, enter phone answers and book an alternative for the owner. Verify empty initial selection, no conflict details or delete access. Demote and retry management from the same session. Verify dated activity, preview and escaped export.
5. **Comparison** — Check approved Graz and public provider fixtures with busy/free times, recurring exceptions and repeated DST hours. Switch zones and edit suggestions. Exercise connected calendar ownership, login HTML, disallowed redirect, oversized and slow feeds. Inspect logs for redaction and verify manual voting remains possible.
6. **Administration** — Publish two linked polls, close newest then unpublish older. Verify card fallback and disappearance. Exhaust both quotas including invitations and duplication. Disable comparison then polls globally. Verify defaults on fresh and upgraded instances, inaccessible routes and paused automation while existing bookings remain. Check source deletion, owner cascade and poll deletion separately.

For deadline tests set a short deadline, verify immediate single reminder and run overlapping sweeps at expiry while submitting a late vote and manual booking from stale pages.

```sh
curl --fail -X POST -H "Authorization: $CRON_API_KEY" http://localhost:3000/api/cron/polls
```

Verify earliest tied winner, one meeting maximum, closed manual recovery on empty attendance or failure, and continued cancellation on closed sign-ups. Compare weekly report with known fixture counts.

## Acceptance evidence

- SC-001/006 — Time ten organizers creating and sharing 3–10 options and observe ten guests revising across devices and explaining privacy. Require at least nine successes per group, organizers under one minute.
- SC-002/005 — Review sampled beta polls for fewer than 2% with duplicate people. Require zero duplicate same-address rows and zero unauthorized data or actions across the role matrix.
- SC-003/004 — Run the planned PostgreSQL integration load scenario with 400 distinct families over 120 seconds including simultaneous contention. Measure client submission through definitive response including Full, exclude no retries or failures. Require p95 under 300 ms, zero over-allocation and one matching accepted booking and receipt per success. Reconcile cancellations and provider delivery separately.
