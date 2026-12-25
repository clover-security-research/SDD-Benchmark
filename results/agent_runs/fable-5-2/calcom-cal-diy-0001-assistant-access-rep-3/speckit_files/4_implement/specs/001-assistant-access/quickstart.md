# Quickstart: validating Assistant Access

A run guide for checking the feature end to end once it is built. Contracts: [contracts/](./contracts/). Data: [data-model.md](./data-model.md).

## Prerequisites

- Local setup as in `agents/rules/reference-local-dev.md` (`yarn`, `.env` with `DATABASE_URL`, `NEXTAUTH_SECRET`, `CALENDSO_ENCRYPTION_KEY`).
- Seeded users. The seed creates `free` and `pro` (password = username) and an admin. Add two more ordinary users for the cross-principal checks, called here `p2` (second principal) and `stranger`.
- A way to read outgoing email locally (the repository's mail catcher, or `E2E_TEST_MAILHOG_ENABLED`).
- For chat checks: a public HTTPS request-capture endpoint you control, and optionally a Mattermost or similar server on a private address.

## Setup

```bash
yarn workspace @calcom/prisma db-migrate      # applies the new tables and seeds the switch (off)
yarn prisma generate
yarn dev
```

In this guide `pro` is the principal and `free` the assistant.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/assistant-access
TZ=UTC yarn vitest run packages/trpc/server/assistantAccess
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/assistantAccess
```

Expected: all pass. The policy tests in `packages/trpc/server/assistantAccess` are the ones that prove invariants 1–9 of the [delegation policy](./contracts/delegation-policy.md); a red result there blocks everything else.

End-to-end (ask before running the full suite, per repository rules):

```bash
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/assistant-access
```

## Manual scenarios

Each scenario lists the story it proves and what must be observed.

### 1. Off by default (Story 7)

1. As `pro`, open `/settings/my-account/assistants` and `/assistant-inbox`.
2. Expected: not found / redirected; no "Assistants" item in settings, no Inbox item, no "Act as" in the avatar menu.
3. As admin, enable `assistant-access` at `/settings/admin/flags`. Reload as `pro`.
4. Expected: Settings → Assistants is available with no further setup.

### 2. Invite by link, matching address (Story 1)

1. As `pro`, invite `free`'s email at level Bookings with a label.
2. Expected: pending row with a 6-digit code and an expiry 14 days out; one invitation email; the email does not contain the code.
3. Open the link in a private window (signed out). Expected: sent to sign-in and returned to the same page afterwards. Nothing is accepted yet.
4. Fetch the link with `curl`. Expected: the invitation is still pending.
5. As `free`, press Confirm. Expected: active at once; `pro` receives "{free} is now your assistant (Bookings)".
6. Open the link again. Expected: "no longer valid".

### 3. Link opened by a different account (Story 1, scenario 3)

1. As `pro`, invite an address that is not `stranger`'s. As `stranger`, open that link and confirm.
2. Expected: `stranger` sees "waiting for approval"; `pro` sees a request naming `stranger` and their account email; no access yet.
3. `pro` declines. Expected: invitation back to pending with a new code; the old link shows "no longer valid".

### 4. Join with a code (Story 4)

1. As `pro`, create an invitation and read the code. As `free`, enter it under Join with a code.
2. Expected: `free` is told a request was sent, with no principal named; `pro` sees the request and approves; delegation is active.
3. As `stranger`, enter six wrong codes. Expected: the same generic failure each time, then a temporary refusal, also for a correct code.

### 5. Inbox across principals (Story 2)

1. Make `free` an assistant of `pro` and `p2`. Create one pending booking request for each (event types that require confirmation).
2. As `free`, open `/assistant-inbox`. Expected: both requests in one list under "Needs action", each showing its principal.
3. Confirm both. Expected: both bookings accepted; attendee emails read "Confirmed by {free} on behalf of {principal}"; booking history shows "by {free} (assistant)".
4. Decline another with a reason. Expected: attendee email carries the reason.

### 6. Access is limited to own principals and own level (Stories 2 and 5; SC-007)

With `free` at level Bookings for `pro`, and no delegation from `stranger`:

1. As `free`, call a booking mutation for a booking owned by `stranger` with `x-cal-on-behalf-of: <pro id>`. Expected: `FORBIDDEN`, booking unchanged.
2. Same call with `x-cal-on-behalf-of: <stranger id>`. Expected: `FORBIDDEN`.
3. With `x-cal-on-behalf-of: <pro id>`, call `viewer.availability.schedule.update`, `viewer.eventTypesHeavy.update`, `viewer.me.updateProfile`, `viewer.auth.changePassword`, `viewer.apiKeys.create`, `viewer.webhook.create`. Expected: `FORBIDDEN` for each; nothing changes on `pro`'s account or on `free`'s.
4. Raise `free` to Full. Expected: the schedule and event-type calls now succeed; the profile, password, API key and webhook calls are still refused.

### 7. Acting-as (Story 5)

1. As `free` (Bookings), choose Act as → `pro`. Expected: banner with `pro`'s name and "Bookings" on every page; `pro`'s bookings listed.
2. Open `/availability`, `/event-types`, `/settings/my-account/profile`, `/settings/my-account/assistants` by URL. Expected: each redirects to `/bookings/upcoming`.
3. With Full level, edit an event type's duration. Expected: saved on `pro`'s event type; Assistant activity shows the edit by `free` via acting-as.
4. Switch to `p2`, then Switch back. Expected: no sign-out; `free`'s own data is unchanged throughout.
5. Make `pro` an instance admin and act as them. Expected: no admin pages or admin calls work.

### 8. Removal is immediate (Story 3; SC-006)

1. `free` is acting as `pro` in one window and holds an unused chat Accept link for one of `pro`'s requests.
2. As `pro`, remove `free`.
3. In `free`'s window, without reloading, confirm a visible request. Expected: refused; the window returns to `free`'s own account; `pro` is gone from the inbox and Act as menu.
4. Open the chat Accept link and press Confirm. Expected: "no longer valid"; booking still pending.
5. Expected: `free` receives the "removed" email. Repeat with Leave from `free`'s side; `pro` is informed.
6. Lower the level while `free` has an Availability page open; the next save is refused and the page redirects.
7. Switch the feature off while a delegation is active: every route above stops; switch it on again: the delegation works again.

### 9. Chat channel (Story 8)

1. As `free`, set a Slack-type channel for `pro` to your HTTPS capture endpoint and press Send a sample message.
2. Expected: the capture endpoint receives a sample; the dialog shows the status and a short text excerpt. After saving, the address is shown only masked; `pro` sees the product and host, not the address.
3. Create a pending request for `pro`. Expected: one message with principal, event type, time in `pro`'s time zone, attendee name and email, and Accept, Decline, Reschedule, Cancel.
4. Fetch the Accept link with `curl` (as a link preview would). Expected: booking still pending.
5. Open it in a browser and confirm. Expected: booking confirmed without sign-in; history says it was confirmed through the chat link issued to `free`. Opening Accept or Decline again shows "no longer valid".
6. Destination checks, each via Save and via Send a sample message:

   | Address | Expected |
   |---------|----------|
   | `http://127.0.0.1:8065/hooks/x`, `http://localhost/…`, `http://169.254.169.254/…` | Refused |
   | `http://10.0.0.5:8065/hooks/x` with an empty allowed list | Refused, "internal host not allowed" |
   | Same, after the admin adds `10.0.0.5:8065` | Delivered |
   | A public HTTPS URL that redirects to `http://169.254.169.254/` | Delivery fails; nothing from the target is shown |
   | A public host name that resolves to a private address | Refused |

7. Point the channel at an endpoint that returns 500. Expected: three attempts over about ten minutes, then recorded as dropped; the booking request itself was created without delay.

### 10. Digest (Story 8, scenario 8)

1. Turn digest on for `pro`. Set `free`'s time zone so that local time is just before 07:00, or call the cron route with a test clock.
2. `curl -H "Authorization: $CRON_API_KEY" "http://localhost:3000/api/cron/assistant-digest"` (same key handling as the other cron routes).
3. Expected: one email covering pending requests and today's bookings for principals with digest on; a second call the same day sends nothing; with nothing to report, no email.

### 11. Calendar privacy (Story 9; SC-008)

1. Give `pro` a connected calendar with a personal event titled "Dentist".
2. As `free`, open `pro`'s Calendar tab in the inbox, and (at Availability level) the troubleshooter in acting-as mode.
3. Expected: the slot is "Busy". In the browser's network panel, no response contains "Dentist", the event's location, its participants or the calendar's name. Cal.diy bookings show their normal details.

### 12. Activity and history (Story 6; SC-005)

1. Perform one inbox action, one acting-as action and one chat-link action for `pro`.
2. As `pro`, open Assistant activity. Expected: three entries with assistant, booking, time and route.
3. Remove `free`. Expected: the entries are still listed.
4. Check that no log line, activity row or error report produced in scenarios 2–10 contains an invitation link, a join code, an action link or a chat address.

## Done means

- Automated checks green.
- Scenarios 1–12 behave as written.
- The registry in `contracts/delegation-policy.md` has been reviewed by a human and matches `policy.ts`.

### Result (2026-12-24)

- Automated checks: type-check green; unit tests (1260) and integration tests (53) for the feature green; the Playwright specs were written but not run.
- Scenarios: walked through the HTTP API of a local instance only (invite, join by code, approval, inbox, confirm and cancel on behalf, refusals, acting-as redirects, activity, week view, chat destination refusals, removal). Scenario 12 step 4 was checked for the join code in the server log; nothing was found. Browser-only steps, real chat delivery, the digest and the action-link pages were not walked.
- Registry: compared with `policy.ts` and updated by the implementing agent. The human review is still owed.

