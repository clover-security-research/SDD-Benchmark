# Meeting Polls Quickstart Validation

This guide describes local, end-to-end validation after the implementation tasks are complete. It validates the primary user-visible flows; [contracts](contracts/meeting-polls.md) and the [data model](data-model.md) define the detailed behavior.

## Prerequisites

- A local Cal.diy environment and PostgreSQL database configured using the repository setup instructions.
- At least one signed-in organizer account and access to two separate browser profiles for anonymous participants.
- For calendar-check scenarios, an HTTPS or `webcal` iCalendar subscription reachable from the local Cal.diy server.
- The implementation migration and generated Prisma client applied.

## Start the application

From the repository root:

```bash
yarn prisma migrate dev
yarn prisma generate
yarn dev
```

Open the local application URL printed by the development server and sign in as the organizer.

## Validate a group poll

1. Open **Bookings → Meeting Polls** and create a group poll with a title, duration, and at least three proposed times. Add an invitee and leave access open-link.
2. Copy the poll link and open it in a private browser window. Submit Yes, If need be, and No answers for different times without signing in.
3. Return using the participant's personal link, change one answer, and verify the same participant row is updated.
4. Open a second browser profile and answer with the same email in different casing. Confirm that the existing row is updated rather than duplicated.
5. In the organizer view, select a proposed time, adjust the attendee list, and finalize. Confirm one accepted booking is visible in the owner's bookings, contains the poll details and selected attendees, and poll answer writes are closed.

Expected: the public view follows the selected visibility policy; participants see no email addresses or unrelated owner calendar details; booking confirmation and webhook paths identify poll origin.

## Validate visibility, invitations, and delegated management

1. Repeat the public response check with `HIDDEN` visibility. Confirm the participant sees only their answers and per-time totals.
2. Use `ANONYMOUS` visibility and confirm names are replaced with anonymous labels.
3. Set invite-only access and submit using an email not on the invite list. Confirm the answer is rejected with an invitation-related explanation.
4. Promote a participant to co-organizer, open their personal link in another browser, and verify full management access. Attempt deletion as co-organizer and confirm it is refused. Revoke the role and confirm the link no longer grants management access.

Expected: owner/co-organizer management views retain full results while public projections enforce the privacy rules.

## Validate sign-up capacity and cancellation

1. Create a sign-up sheet with at least three times, capacity 1 for one time, and a per-participant maximum of 1.
2. Submit claims from separate participant browser profiles. Confirm the resulting bookings belong to the organizer and participant, and the first claim consumes the only place.
3. Attempt to claim the full time and a second time as a participant already at their limit. Confirm each is refused without creating a booking.
4. Unclaim the first booking through the normal cancellation experience, then claim the released place from another participant.
5. Submit concurrent claims for the remaining place using the relevant integration scenario or concurrent request harness added with implementation. Confirm exactly one active claim and booking.

Expected: no time exceeds capacity, no participant exceeds the configured limit, and successful cancellation releases capacity.

## Validate calendar checking and time zones

1. Open a poll with proposed times that include one overlap with the test subscription. Check the calendar using its HTTPS or `webcal` URL.
2. Review the prefilled answers, change one suggestion, and save. Confirm the supplied answers match the participant's reviewed values.
3. Change the displayed time zone and verify each proposed instant remains the same while its local display changes.
4. Try an unreadable or malformed calendar response. Confirm the error is actionable and its preview is at most 300 characters.
5. Verify the URL is not present in poll records, activity records, logs intended for user display, or later response state. Check that disabled calendar settings refuse new checks.

Expected: only busy/free overlap data is returned; the URL is used for the one request and discarded; size and deadline limits are enforced.

## Useful repository checks

After implementation, run the focused Vitest files for the poll services and tRPC handlers, then the relevant public/booking Playwright flows. Repository-wide checks are:

```bash
yarn type-check:ci --force
yarn biome check --write <changed-files>
```

Add focused automated tests for transactional claim races, finalization idempotency, visibility projections, access revocation, invite email normalization, and calendar-fetch limits alongside their implementation. Do not use this guide as a substitute for those checks.
