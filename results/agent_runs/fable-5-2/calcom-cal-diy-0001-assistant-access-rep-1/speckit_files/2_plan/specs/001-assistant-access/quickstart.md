# Quickstart: Validating Assistant Access

**Feature**: `001-assistant-access` | **Plan**: [plan.md](./plan.md)

How to run the feature locally and prove each user story works. Interfaces are described in
[contracts/](./contracts/) and data in [data-model.md](./data-model.md); they are not repeated here.

## Prerequisites

- Local setup as in `agents/rules/reference-local-dev.md` (`yarn`, `.env`, PostgreSQL).
- `CALENDSO_ENCRYPTION_KEY` and `CRON_API_KEY` set in `.env`.
- An email catcher for local mail (the repository's usual local mail setup).
- For User Story 4: any HTTP endpoint you control on the public internet that records requests (a request bin), and one on your private network for the internal-host scenarios.

## Setup

```bash
yarn workspace @calcom/prisma db-migrate   # applies the new tables and seeds the flag (off)
yarn prisma generate
yarn dev
```

Accounts used below (create them, or use seeded users where they exist):

| Account | Role in the scenarios |
|---------|-----------------------|
| `admin` | Instance admin |
| `erik` | Principal with an event type that requires confirmation |
| `anna` | Second principal |
| `maria` | Assistant |
| `olav` | Unrelated user, used for negative checks |

Turn the feature on: sign in as `admin`, Settings → Admin → Flags, enable `assistant-access`. Enable
`booking-audit` as well to see history in the bookings screen.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/assistant-access
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/assistantAccess
TZ=UTC yarn vitest run packages/trpc/server/middlewares
```

Expected: all pass. The suites that matter most:

| Suite | Proves |
|-------|--------|
| Acting-as policy contract test | Every procedure of the app router is refused in acting-as mode unless the registry allows it at that level (SC-006). |
| Acting context resolver tests | Removal, level change, instance maximum, flag off and account lock apply on the next request (SC-005). |
| Booking access tests | A booking outside the assistant's current principals is indistinguishable from a missing one (FR-032). |
| Destination guard and outbound client tests | The table in [contracts/chat-delivery.md](./contracts/chat-delivery.md) §7 (SC-009). |
| Join service tests | Code limits, uniform failures, single use, expiry, self-invite and duplicate refusal. |
| Action link tests | GET never mutates; POST works once; links die with the delegation. |

End-to-end (Playwright, run on request): `PLAYWRIGHT_HEADLESS=1 yarn e2e --grep assistant-access`.

## Scenario 1: Grant, join, revoke (User Story 1)

1. As `erik`, open Settings → Assistants, invite `maria@…` at "Bookings".
   **Expect**: a pending row with a 6-digit code and an expiry 14 days ahead; one invitation email.
2. Open the emailed link in a signed-out browser.
   **Expect**: sign-in page, then back on the invitation showing Erik's name, the level and "signed in as Maria". Erik's list still shows pending.
3. Accept.
   **Expect**: Erik's list shows Maria as active with her account email; Erik receives "Maria … is now your assistant (Bookings)". Reopening the link shows the neutral "no longer valid" page.
4. As `erik`, invite a second address. As `olav`, use Join with a code with Erik's email and a wrong code five times.
   **Expect**: the same generic failure each time; after the fifth, Erik is emailed and the correct code no longer works until Erik resends.
5. As `erik`, resend. **Expect**: new code and link, the old link shows "no longer valid".
6. As `erik`, try to accept your own invitation by link and by code. **Expect**: refused.
7. As `erik`, remove Maria. **Expect**: Maria is emailed; Maria's Assistant Inbox entry disappears on her next page load.

## Scenario 2: Inbox (User Story 2)

1. Give `maria` active delegations from `erik` and `anna`. Create a pending request for each from a signed-out browser.
2. As `maria`, open Assistant Inbox.
   **Expect**: both requests, each showing its principal; default filter "Needs action".
3. Confirm Erik's request.
   **Expect**: the attendee email says "Confirmed by Maria … on behalf of Erik …"; the booking history says "by Maria … (assistant)".
4. Decline Anna's request with a reason. **Expect**: the reason is in the attendee email, same attribution.
5. Negative: as `maria`, call the inbox detail procedure with the uid of one of `olav`'s bookings.
   **Expect**: the same not-found as for a random uid.
6. Open the Calendar tab for Erik, who has a connected external calendar with a titled event.
   **Expect**: that time shows "Busy" with no title; Cal.diy bookings show their titles.

## Scenario 3: Acting as (User Story 3)

1. As `maria` (Bookings level for Erik), avatar menu → Act as → Erik.
   **Expect**: banner with Erik's name, level and Switch back on every page; only Bookings in the navigation; Maria is still signed in.
2. Open `/event-types`, `/settings/security/password`, `/settings/developer/api-keys`.
   **Expect**: each redirects to `/bookings/upcoming`.
3. From the browser console, call a denied procedure directly, for example change the profile or create an API key.
   **Expect**: `FORBIDDEN`; Erik's account and Maria's account are both unchanged.
4. As `erik` in another browser, raise Maria to Full. As `maria`, reload.
   **Expect**: Availability, Event Types and Settings → Calendars appear. Edit an event type's duration; it changes on Erik's account. The calendars page has no connect or remove controls.
5. As `erik`, remove Maria while she has a booking page open. As `maria`, click Confirm.
   **Expect**: refused, acting-as mode ends, nothing changed.
6. Open a second tab before step 1, switch in the first tab, then act in the second.
   **Expect**: the call is refused with a prompt to reload.

## Scenario 4: Chat (User Story 4)

1. As `maria`, set a public request-bin address as the chat destination for Erik (product: generic) and Send a sample message.
   **Expect**: delivered, with the status and response text shown as plain text.
2. Try to save `http://localhost:3000/…`, `http://169.254.169.254/…`, an address on your private network, and a public address that redirects to a private one.
   **Expect**: the first three are refused on save with a reason; the fourth is refused when sending.
3. As `admin`, approve the private host in Settings → Admin → Assistant Access. Save it again as `maria`.
   **Expect**: accepted and delivered.
4. Create a pending request for Erik.
   **Expect**: within a minute the bin receives a message with Erik's name, event, time in Erik's zone, attendee name and email, and Accept, Decline, Reschedule and Cancel links.
5. Fetch the Accept link with `curl` (a GET). **Expect**: the booking is still pending.
6. Open the Accept link in a signed-out browser and press the button.
   **Expect**: confirmed; history shows Maria, route "chat link". Pressing Decline from the same message now explains it was already confirmed and by whom.
7. Create another request, then remove Maria as `erik`, then open that message's Accept link.
   **Expect**: "This link is no longer valid"; the booking is still pending.
8. Trigger the digest: `curl -X POST "http://localhost:3000/api/cron/assistant-digest?apiKey=$CRON_API_KEY"` with Maria's time zone set so that it is after 07:00 for her.
   **Expect**: one email covering all her principals; a second call the same day sends nothing.

## Scenario 5: Activity (User Story 5)

After scenarios 2 to 4, as `erik` open Settings → Assistants → Assistant activity.
**Expect**: Maria's confirmations with booking, time and route (inbox, acting as, chat link), and the times she switched into Erik's account.

## Scenario 6: Admin limits (User Story 6)

1. As `admin`, set the maximum level to "Bookings & availability".
   **Expect**: Erik cannot choose Full; Maria's existing Full delegation behaves as Bookings & availability on her next action.
2. Set the maximum assistants to 1. **Expect**: Erik, who has one, cannot invite another and is told why.
3. Turn `assistant-access` off.
   **Expect**: immediately, for every user, the inbox, Act as, Settings → Assistants and action links are unavailable, and no chat message is sent for a new request.
4. Turn it on again. **Expect**: delegations are back as they were.

## Done when

- All automated checks pass.
- Scenarios 1 to 6 give the expected results.
- A search of the application logs from the run finds no invitation token, join code or chat destination address.
