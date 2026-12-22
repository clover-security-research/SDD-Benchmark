# Quickstart: Validating Assistant Access

**Feature**: `001-assistant-access` | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide proves the feature end to end. It is a run and validation guide, not an implementation guide.

## Prerequisites

- A local Cal.diy setup following `agents/rules/reference-local-dev.md`: PostgreSQL, a `.env` with `NEXTAUTH_SECRET` and `CALENDSO_ENCRYPTION_KEY`, and `CRON_API_KEY` set to any value.
- The schema is migrated and the types regenerated:
  ```bash
  yarn workspace @calcom/prisma db-migrate
  yarn prisma generate
  ```
- Seeded test users: `free` / `pro` (password = username), plus the admin user from the seed.
- Optionally, a local HTTP receiver for chat tests on a **non-loopback** LAN address, for example `python3 -m http.server`-style echo on `192.168.x.y:9000`, used for the allowlist tests.

## 1. Static checks and unit tests

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/assistant-access
TZ=UTC yarn vitest run packages/lib/safeOutboundHttp.test.ts packages/lib/ipClassification.test.ts
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/assistantAccess
TZ=UTC yarn vitest run packages/features/booking-audit
```

Expected results. All pass, and specifically:

- `actingAsPolicy.exhaustive.test.ts`: every tRPC procedure path is classified, and none of the always-refused paths is classified as `principal` (FR-024).
- `safeOutboundHttp.test.ts`:
  - private, loopback, link-local, metadata and IPv4-mapped addresses are refused;
  - an allowlisted host is allowed;
  - a redirect to a refused address is refused;
  - more than 3 redirects is refused;
  - the body snippet is at most 500 characters;
  - a 10-second timeout applies (SC-006).
- `DelegationService.test.ts`:
  - the state machine, the cap, self-invite and duplicate-invite cases;
  - link plus matching email → ACTIVE; code or other email → AWAITING_APPROVAL;
  - only one of two concurrent claims wins.
- `JoinCodeService.test.ts`: the 6th wrong code within 15 minutes is locked out; codes older than 24 hours are refused.
- `ActingAsResolver.test.ts`: a revoked, left, locked, flag-off or level-lowered delegation, or a forged cookie, is detected on the very next call (FR-017, SC-004).
- `DelegationAccessService.test.ts`: a booking whose organizer is not a principal of the assistant is refused, even if other attendees are (FR-020).

## 2. Enable the feature

1. Sign in as the admin and open `/settings/admin/flags`. Enable `assistant-access`.
2. Open `/settings/admin/assistant-access`. Keep the defaults (Full, 10) and add your LAN receiver host to the allowlist if you have one.

Expected: `/settings/my-account/assistants` is now available to every user (FR-001, FR-002).

## 3. Story 1: invite and join (P1)

1. As `pro`, invite `free@example.com` (use the seeded `free` user's real email) with level **Bookings** and label "Front desk". The pending row shows a 6-digit code and an expiry, and the email (check the local mail sink or the logs) contains a link and **no** code.
2. As `free` (verified email equal to the invited one), open the link. The result is **active**, and `pro` gets the "is now your assistant (Bookings)" email.
3. Create a third user `carol`. `pro` invites `someone@else.test` and reads out the code. As `carol`, open Settings → Assistants → **Join with a code**. The result is **awaiting approval**. As `pro`, the row shows Carol's name and email; click Approve, and Carol becomes active.
4. Negative checks:
   - Open an invitation link while signed out. You are redirected to login and then back to the invitation.
   - Enter a wrong code 6 times in 15 minutes. The 6th attempt is locked out.
   - Resend an invitation. The old link and code no longer work.
   - Cancel an invitation. Its link and code no longer work.
   - Invite yourself. Refused.
   - Set the cap to 1 in the admin settings and invite again. Refused with an explanation.
   - Set the max level to "Bookings & availability". "Full" can no longer be chosen.

## 4. Story 2: Assistant Inbox (P1)

1. Make two event types for `pro` and `carol-principal` that require confirmation, and create pending bookings for both, plus one for a third user who has **not** delegated to `free`.
2. As `free`, open `/assistant-inbox`. Only the delegated principals' requests are listed, and the default filter is "Needs action".
3. Confirm one request inline. Expected:
   - The attendee email reads "Confirmed by Free on behalf of Pro" (FR-022).
   - `/booking/<uid>/logs` as `pro` shows "by Free (assistant)".
   - `pro`'s Assistant activity lists the action (FR-027, FR-041).
4. Tamper: call `viewer.assistantAccess.inbox.confirm` from the browser devtools with the third user's booking id. The response is `NOT_FOUND` and nothing changes (FR-020, SC-005).

## 5. Story 3: revoke (P1)

1. As `free`, start **Act as → Pro**. In a second tab as `pro`, remove `free`.
2. In `free`'s tab, click anything. You are returned to your own account with an "access ended" notice, Pro disappears from the inbox and the Act as menu, and the removal email arrives (FR-017, SC-004).
3. Repeat with "Leave" from the assistant's side and with an admin lock of either account (`/settings/admin/users` → lock). The behaviour is the same.

## 6. Story 4: acting-as (P2)

1. Re-invite `free` at **Bookings**. Act as Pro. The banner reads "Acting as Pro · Bookings · Switch back", and the sidebar shows only Bookings.
2. Visit `/availability`, `/event-types` and `/settings/my-account/profile` by URL. Each one redirects to `/bookings/upcoming` (FR-025).
3. From devtools, call `viewer.availability.schedule.update` or `viewer.eventTypes.update`. The response is `FORBIDDEN` with `ASSISTANT_ACCESS_REFUSED` (FR-024).
4. Change the level to **Full** as `pro`. As `free`, edit an event type's duration and buffer. It saves, and the history or audit shows Free acting as Pro (FR-027).
5. At any level, call `viewer.apiKeys.list`, `viewer.webhook.list` or `viewer.assistantAccess.principal.list` while acting. All are refused.
6. Open `/availability/troubleshoot` while acting. Only "Busy" blocks are shown, with no titles (FR-028).

## 7. Story 5: chat (P2)

1. As `free`, set a Generic channel to `http://127.0.0.1:9000/hook` and save. The save is refused ("private address").
2. Try `http://169.254.169.254/` with that host allowlisted by the admin. It is still refused.
3. Use the allowlisted LAN receiver and click **Send a sample message**. The dialog shows the HTTP status and at most 500 characters of the body.
4. Configure the receiver to answer `307 Location: http://127.0.0.1:9000/`. The sample fails with a refused-address error (SC-006).
5. Create a new pending booking for Pro. Within a minute, the receiver gets a JSON payload with principal, event type, time in Pro's zone, attendee and the four links. The Accept link is `/assistant/decide/<uid>?action=accept` (FR-035, FR-037).
6. Open the Accept link signed out. Login is required, and after login it takes one click. Open it as `carol` (no delegation from Pro). Refused. Open it again after accepting. The current status is shown and no action is taken (FR-038).
7. Stop the receiver and create another booking. Tasks run at about +1, +3 and +6 minutes (run `curl -H "Authorization: Bearer $CRON_SECRET" localhost:3000/api/tasks/cron` to advance), and `lastDeliveryStatus` shows the failure. The booking itself was unaffected (FR-036).

## 8. Stories 6 and 7: Calendar tab and digest (P3)

1. Connect a calendar for Pro with an event titled "Doctor appointment". As `free`, open `/assistant-inbox/calendar/<proId>`. There is a busy block at that time with no title, and Pro's Cal.diy bookings appear with their titles (FR-029).
2. Set `free`'s time zone so that local time is 07:00–07:14 (or use a test clock in the unit test), then call `curl -H "Authorization: Bearer $CRON_SECRET" localhost:3000/api/cron/assistant-digest` followed by `/api/tasks/cron`. Exactly one digest email arrives, covering only principals with the digest on. Calling the cron again in the same window sends nothing more (FR-039).

## 9. Flag off

Disable `assistant-access`. Expected:

- The inbox, the Act as menu and the Assistants settings disappear.
- Invitation links show "not available".
- An open acting-as tab returns to the assistant's own account on its next request.
- Re-enabling the flag restores existing delegations.

## Self-hosting note

Digest delivery and invitation expiry depend on `/api/cron/assistant-digest` being called every 15 minutes. Chat retries depend on `/api/tasks/cron` being called every minute. Both use `Authorization: Bearer $CRON_SECRET`, like the existing cron routes.
