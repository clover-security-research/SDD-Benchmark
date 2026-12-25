# Quickstart: validating Assistant Access

**Feature**: `001-assistant-access` | **Plan**: [plan.md](./plan.md)

A run guide for proving the feature works end to end once it is implemented. Interfaces are defined in
[contracts/](./contracts/); data in [data-model.md](./data-model.md). This document contains no implementation.

## Prerequisites

- Local development set up as in `agents/rules/reference-local-dev.md` (`yarn`, `.env`, PostgreSQL).
- `CALENDSO_ENCRYPTION_KEY` set (32 characters) — used for destination encryption, join-code HMACs and
  action-link signatures.
- `CRON_API_KEY` set, to call the cron routes by hand.
- An SMTP sink for local mail (for example MailHog on the port configured in `.env`).
- Three accounts. The seeded `pro` and `free` users plus one more are enough; one needs role `ADMIN`.
  Below: **Pat** = principal, **Ali** = assistant, **Bo** = unrelated user / second principal.
- A local HTTP listener to stand in for a chat server, e.g. `npx http-echo-server 9001`.

## Setup

```bash
yarn workspace @calcom/prisma db-migrate     # applies the new tables and seeds the feature row (off)
yarn prisma generate
yarn dev
```

1. Sign in as the administrator → Settings → Admin → Features → enable **assistant-access**.
2. Settings → Admin → Assistant Access: confirm defaults (Full, 10, no internal hosts).

Before step 1, confirm the feature is dark: no "Assistants" settings entry, `/assistant-inbox` and
`/assistants/join?token=x` return not found (User Story 8, scenario 1).

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/assistant-access
TZ=UTC yarn vitest run packages/lib/server/safeOutboundRequest.test.ts
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/assistantAccess
TZ=UTC yarn vitest run packages/trpc/server/middlewares
VITEST_MODE=integration yarn vitest run packages/features/assistant-access
PLAYWRIGHT_HEADLESS=1 yarn e2e assistant-access        # ask before running the full E2E suite
```

Expected: all pass. The middleware suite includes the allow-list snapshot and default-deny tests from
[contracts/authorization.md](./contracts/authorization.md) § 7.

## Scenario 1 — Invite and join by link (User Story 1)

1. As Pat: Settings → Assistants → Add assistant → Ali's address, level **Bookings**, label "Front desk".
   *Expect*: pending invitation listed; one e-mail in the sink with a link; the label is not in the e-mail.
2. Open the link in a private window (not signed in). *Expect*: sent to sign-in, then returned to the invitation.
3. As Ali on the invitation page. *Expect*: Pat's name and "Bookings" shown; nothing has changed yet (Pat's
   list still shows pending).
4. Accept. *Expect*: Pat's list shows Ali as active with Ali's account e-mail; Pat receives "now your
   assistant"; Ali sees "Assistant Inbox" in navigation.
5. Open the same link again as Bo. *Expect*: "no longer available"; Pat's list unchanged.
6. As Pat, try inviting Pat's own address, and Ali again. *Expect*: both refused with clear messages.

## Scenario 2 — Join by code and throttling (User Story 5)

1. As Pat: invite Bo's address, then "Show join code". *Expect*: six digits and a 30-minute countdown.
2. As Bo: Settings → Assistants → Join with a code → enter it. *Expect*: Pat's name and the level; confirm →
   active.
3. Enter the same code again as Ali. *Expect*: the generic "code not valid" message.
4. As Ali, enter five wrong codes. *Expect*: the same generic message five times, then "too many attempts"
   for 15 minutes even with a valid code. Server log shows `join_failed` entries without the codes.

## Scenario 3 — Inbox and attribution (User Story 2)

Precondition: Ali assists both Pat and Bo; each has an event type requiring confirmation; book one slot on
each from a private window.

1. As Ali open **Assistant Inbox**. *Expect*: both requests under "Needs action", each with the principal's
   name and avatar; loads within 2 s.
2. Confirm Pat's request from the row. *Expect*: booking accepted; the attendee e-mail contains "Confirmed by
   Ali on behalf of Pat"; Pat's booking history shows Ali, marked Assistant; Pat's Assistant activity shows the
   confirmation.
3. Filter by principal = Bo, status = Needs action. *Expect*: only Bo's request.
4. Open Pat's **Calendar** tab with a connected external calendar that has events this week. *Expect*: Cal.diy
   bookings with titles; external events as "Busy" only. Inspect the network response: no external titles or
   sources.
5. With a tool such as the browser console, call `inbox.confirm` with Bo's `delegationId` and one of Pat's
   booking ids. *Expect*: refused.

## Scenario 4 — Immediate revocation and level change (User Story 3)

Keep Ali's inbox open in one browser and Pat's settings in another.

1. As Pat remove Ali. As Ali, without reloading, click Confirm on one of Pat's rows. *Expect*: refused; after
   refresh Pat's rows are gone; Ali receives the "removed" e-mail.
2. Re-invite Ali at **Full** and accept. As Ali, Act as → Pat and open an event type. As Pat lower Ali to
   **Bookings**. As Ali press Save. *Expect*: save refused and Ali lands on Bookings → Upcoming; the banner
   shows "Bookings".
3. As the administrator lock Pat's account. *Expect*: Ali's next request for Pat is refused; unlocking Pat does
   not restore the delegation.

## Scenario 5 — Acting-as limits (User Story 4)

As Ali with **Bookings & availability** for Pat: avatar menu → Act as → Pat.

1. *Expect*: banner "Acting as Pat · Bookings & availability · Switch back" on every page; navigation shows
   Bookings and Availability only.
2. Edit a schedule and add a date override. *Expect*: saved; appears in Pat's Assistant activity.
3. Type `/event-types`, `/settings/security/password`, `/settings/developer/api-keys`,
   `/settings/my-account/assistants` into the address bar. *Expect*: each redirects to Bookings → Upcoming.
4. From the console call, with the acting-as cookie present: `viewer.auth.changePassword`,
   `viewer.apiKeys.list`, `viewer.webhook.list`, `viewer.me.updateProfile`, `viewer.eventTypes.list`,
   `viewer.availability.calendarOverlay`, `viewer.assistantAccess.delegations.list`. *Expect*: every one refused.
5. Open Availability → Troubleshoot. *Expect*: external events show as "Busy".
6. Make Pat an instance administrator and repeat step 4 with `viewer.admin.listPaginated`. *Expect*: refused.
7. Switch back. *Expect*: Ali's own account; Ali's own data was never changed by steps 2–4.

## Scenario 6 — Chat notifications and one-click links (User Story 6)

1. As Ali: People I assist → Pat → notification preferences → kind **Generic**, URL
   `http://localhost:9001/hook`. *Expect*: refused with the "can't be used" message.
2. Use a host name that resolves to a private address (e.g. an `/etc/hosts` entry `chat.internal`). *Expect*:
   refused. As the administrator add `chat.internal` to permitted internal hosts; save again. *Expect*: accepted;
   only a masked address is displayed afterwards; Pat cannot see it anywhere.
3. Send a sample message. *Expect*: the listener receives a payload with `"sample": true`; the UI shows the
   status and a short excerpt of the reply.
4. Book a slot needing confirmation on Pat's event type, then run the task processor:
   `curl -H "Authorization: Bearer $CRON_SECRET" localhost:3000/api/tasks/cron`. *Expect*: one payload matching
   [contracts/chat-messages.md](./contracts/chat-messages.md), with answers only for questions Pat marked.
5. `curl` the Accept link (GET). *Expect*: a page; the booking is still pending.
6. Open the Accept link in a browser with no session and confirm. *Expect*: booking accepted; history and
   attendee e-mail say it was confirmed via Ali's chat channel on behalf of Pat.
7. Use the Decline link of the same message. *Expect*: "already handled".
8. Create another request, then as Pat remove Ali, then use that message's Accept link. *Expect*: refused with
   "access ended"; booking still pending.
9. Stop the listener and create another request; run the task processor over the next ten minutes. *Expect*:
   up to four attempts in total, then the preferences screen shows the destination as failing.

## Scenario 7 — Digest (User Story 7)

1. Set Ali's time zone so that local time is just before 07:00, leave one request pending for Pat, and call
   `curl "localhost:3000/api/cron/assistant-access?apiKey=$CRON_API_KEY"` once local time is within
   07:00–07:15. *Expect*: one digest e-mail listing the request with Accept / Decline links.
2. Call it again. *Expect*: no second digest.
3. Remove the delegation and repeat on the next local day. *Expect*: Pat does not appear; with nothing else to
   report no e-mail is sent.

## Scenario 8 — Administration (User Story 8)

1. Set maximum level to **Bookings**. *Expect*: Pat cannot grant more; an existing Full assistant is treated
   as Bookings on the next request (repeat Scenario 5 step 2 → refused).
2. Set maximum assistants to 1. *Expect*: Pat's second invitation is refused naming the limit.
3. Turn the feature flag off. *Expect*: inbox, acting-as, invitation and action links, chat delivery and digest
   all stop; turning it on again restores existing delegations.

## Done when

- All automated checks pass.
- Scenarios 1–8 behave as described.
- Server logs for the session contain no invitation link, join code, action token or chat destination address.
