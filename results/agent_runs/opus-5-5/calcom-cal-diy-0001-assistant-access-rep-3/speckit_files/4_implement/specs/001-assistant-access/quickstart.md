# Quickstart: Validating Assistant Access

**Feature**: `001-assistant-access` | **Plan**: [plan.md](./plan.md)

This guide proves the feature end to end. It does not describe how to build it; see `tasks.md` for that. It refers to the contracts instead of repeating them.

## Prerequisites

```bash
yarn                                   # install
cp .env.example .env                   # set DATABASE_URL, NEXTAUTH_SECRET, CALENDSO_ENCRYPTION_KEY (32 chars), CRON_API_KEY, CRON_SECRET
yarn workspace @calcom/prisma db-migrate   # applies *_add_assistant_access and *_seed_assistant_access_feature
yarn prisma generate
yarn dev                               # http://localhost:3000
```

Test users come from the seed (`free:free`, `pro:pro`, plus an admin). Create a third user, `maria@example.com`, through signup and verify the email (or mark it verified in Prisma Studio). Mail is captured by the local mail catcher configured in `.env` (`EMAIL_SERVER_*`; MailHog on `:8025` with `docker-compose`).

To exercise chat delivery locally, run any HTTP sink on the host, for example `npx http-echo-server 4000`. Then, as admin, allow it under Settings → Admin → Assistant Access → Allowed chat hosts: `localhost` is **always** blocked, so add the host's LAN IP CIDR, e.g. `192.168.1.0/24`, and use `http://192.168.1.x:4000/hook`.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/assistant-access
TZ=UTC yarn vitest run packages/lib/net
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/assistantAccess
TZ=UTC yarn vitest run packages/trpc/server/middlewares       # acting-as policy + procedure-meta snapshot
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/assistant-access   # after asking: E2E suites need sign-off
```

Expected: everything is green. The procedure-meta snapshot test fails if any procedure gains or loses `meta.actingAs` without the snapshot being updated ([contracts/acting-as-policy.md](./contracts/acting-as-policy.md#acceptance-tests-bound-to-this-contract)).

## Scenario 1: Flag gating (US7-1)

1. As admin, open Settings → Admin → Features. `assistant-access` is **off**.
2. As `pro`: there is no "Assistants" settings group and no "Assistant Inbox" nav item. `/settings/assistants` and `/assistant-inbox` return 404.
3. Turn the flag on. Reload: both appear.

## Scenario 2: Invite and join by matching link (US1-1, US1-2)

1. As `pro` (the principal), go to Settings → Assistants → Invite: `maria@example.com`, level **Bookings**, label "Front desk".
   - **Expect**: a pending row with a 6-digit code and an expiry 14 days out; an invitation email in the mail catcher.
2. In a second browser, sign in as Maria and open the email link `/assistants/join/<token>`. Click **Join**.
   - **Expect**: "You are now an assistant of …"; `pro` receives an "is now your assistant (Bookings)" email; Maria is offered notification preferences.
3. Reopen the same link. **Expect**: "This invitation is no longer available".

## Scenario 3: Mismatched link, join code, confirmation, rate limit (US1-3, US1-4, edge cases)

1. `pro` invites `someone-else@example.com`. `free` opens the link and clicks Join.
   - **Expect**: "Waiting for confirmation". In `pro`'s list the row is under *Awaiting your confirmation*, showing `free`'s name and email, and `pro` gets an email. **Reject** → the row returns to pending with a **new** code; `free` is told.
2. `free` enters a wrong code 5 times at Settings → Assistants → Join with a code.
   - **Expect**: the 6th attempt is refused with "too many attempts, try again later", even when `UNKEY_ROOT_KEY` is unset.
3. Wait 15 minutes (or clear `AssistantJoinAttempt` rows), then enter the correct code. **Expect**: awaiting confirmation. `pro` confirms and `free` becomes active.
4. Edge cases:
   - `pro` invites their own email → refused.
   - `pro` tries to join their own code → refused.
5. Set an invitation's `expiresAt` in the past (DB) and open its link → "expired". `pro` sees **Resend**. Resend → the old link and code stop working, and the new ones work.

## Scenario 4: Assistant Inbox and owner scoping (US2)

1. Make Maria an active assistant of both `pro` and `free`.
2. Create a requires-confirmation event type for each and book one slot for each as an anonymous attendee.
3. As Maria, open the Assistant Inbox. **Expect**: two "Needs action" rows, each with the principal's name and avatar.
4. Confirm `pro`'s row. **Expect**:
   - the attendee email contains "Confirmed by Maria … on behalf of …";
   - `pro`'s booking → History shows Maria "(assistant)";
   - `pro`'s Settings → Assistants → Activity lists it.
5. Decline `free`'s row with a reason. **Expect**: the same attribution.
6. **Owner scoping**: create a third user `other` with a pending booking. Call `viewer.assistantAccess.inbox.confirm` directly with `other`'s booking uid, using Maria's session (devtools or the curl recipe below).
   - **Expect**: `FORBIDDEN not_an_assistant_of_owner` and no change.
   - Repeat with `viewer.bookings.confirm`. **Expect**: refused, because existing access rules are unchanged.
7. **Stale page**: keep the inbox open. In `pro`'s browser remove Maria. Click Confirm on a `pro` row. **Expect**: refused; after refresh the `pro` rows are gone.

```bash
# Direct tRPC call with Maria's session cookie (copy next-auth.session-token from devtools)
curl -s -X POST 'http://localhost:3000/api/trpc/assistantAccess/inbox.confirm?batch=1' \
  -H 'content-type: application/json' -b 'next-auth.session-token=<maria>' \
  --data '{"0":{"json":{"bookingUid":"<other-user-booking-uid>"}}}'
```

## Scenario 5: Acting-as and server-side level enforcement (US3, SC-005)

1. Give Maria **Bookings & availability** from `pro`. As Maria: avatar menu → Act as → `pro`.
   - **Expect**: the banner "Acting as … · Bookings & availability · Switch back" on every page.
2. Edit a schedule. **Expect**: it saves; `pro`'s Activity shows `SCHEDULE_UPDATED` by Maria (assistant).
3. Open `/event-types` by URL. **Expect**: a redirect to `/bookings/upcoming`.
4. With the acting-as cookie present, call these directly:
   - `eventTypesHeavy/update`
   - `me/updateProfile`
   - `apiKeys/create`
   - `auth/changePassword`
   - `admin/toggleFeatureFlag` (make `pro` an admin first)

   **Expect**: every call returns `FORBIDDEN`, and a `assistant-access.acting-as.refused` log line appears for each.
5. Open `/settings/security/password`, `/settings/developer/api-keys` and `/apps/installed`. **Expect**: redirected.
6. Open the troubleshooter with a connected Google calendar that has a titled event. **Expect**: busy blocks without titles (FR-040).
7. Revocation while acting: in `pro`'s browser, remove Maria (or lock Maria's account as admin, or turn the flag off). In Maria's tab, click anything. **Expect**: the next request is served as Maria (or she is signed out when locked), and no `pro` data is shown.
8. Avatar menu while acting as `pro` lists only principals who delegated **to Maria**, never `pro`'s assistants.
9. API v2 with Maria's NextAuth cookie while acting-as (`GET /v2/me`). **Expect**: Maria's identity, not `pro`'s.

## Scenario 6: Chat notifications and action links (US4)

1. As Maria → People I assist → `pro` → Channel **Mattermost** → URL `http://192.168.1.x:4000/hook` → **Send a sample message**.
   - **Expect**: the dialog shows the HTTP status and ≤ 2 KB of the response body as plain text.
2. Destination policy: try each of these. **Expect**: each is refused with a clear reason, at save, at sample and when reached via redirect.
   - `http://127.0.0.1/`
   - `http://169.254.169.254/latest/meta-data/`
   - `http://[::1]/`
   - a hostname resolving to `10.x` that is not allowlisted
   - a sink returning `302 Location: http://169.254.169.254/`
3. Create a pending booking for `pro`.
   - **Expect**: exactly **one** message at the sink, with principal, event, time in `pro`'s time zone, attendee, only the answers marked "show in notifications", and Accept/Decline/Reschedule/Cancel links.
4. Fetch the Accept URL with `curl` (simulating a link preview). **Expect**: the booking is still pending. Open it in a browser and click **Accept**. **Expect**: confirmed, attributed to Maria (chat link).
5. Re-open the same link. **Expect**: "already handled". Remove Maria, then open another request's link. **Expect**: "no longer an assistant". Further bookings produce no messages.
6. Stop the sink and create a request. **Expect**: 3 attempts at about t0, +2 min and +10 min (watch the `Task` rows and `/api/tasks/cron` output), then one `chat.delivery-failed` log line and nothing more.

## Scenario 7: Digest (US4-8)

1. Enable the digest for Maria and `pro`. Set Maria's time zone so that local time is currently 07:xx.
2. Call:

   ```bash
   curl -H "authorization: $CRON_API_KEY" http://localhost:3000/api/cron/assistantDigest
   ```

   **Expect**: one digest email covering all principals with digest on. Running it again in the same hour sends nothing. With no items for any principal, no email is sent.

## Scenario 8: Admin limits (US7-2, US7-3)

1. Admin sets the maximum assistants per principal to 1. `pro` already has 1 → inviting another is refused with an explanation.
2. Admin sets the maximum level to **Bookings**. Maria's Full delegation now shows "Bookings (capped by your administrator)". While Maria is acting as `pro`, `/availability` redirects and schedule mutations return `FORBIDDEN`.

## Scenario 9: Logging hygiene (FR-042)

Grep the server logs from scenarios 2–7 for the webhook host path, any invitation token, any action-link token, and the 6-digit codes used. **Expect**: no matches.

## Notes

### Implementation run (2026-12-12)

The manual walkthrough of Scenarios 1–9 has **not** been run against a live instance yet: the implementation environment had no PostgreSQL, mail catcher or chat sink, and full builds/E2E runs need sign-off. Run it before turning the flag on for beta. What was verified instead:

| Scenario | Automated coverage |
|----------|--------------------|
| 1 Flag gating | `packages/trpc/server/routers/viewer/assistantAccess/flagGating.test.ts` (every procedure → `NOT_FOUND`; producer, delivery, digest, action links, acting-as resolver all inert); `playwright/assistant-access/admin.e2e.ts` |
| 2–3 Invite / join | `AssistantInvitationService.test.ts`, `join.router.test.ts`, `principal.router.test.ts`; `invite-join.e2e.ts` |
| 4 Inbox | `AssistantInboxService*.test.ts`, `AssistantBookingActionService.test.ts`, `inbox.router.test.ts`; `inbox.e2e.ts` |
| 5 Acting-as | `packages/trpc/server/middlewares/actingAsPolicy.test.ts` (procedure-meta snapshot), `ActingAsResolver.test.ts`, `apps/web/proxy.test.ts`; `acting-as.e2e.ts` |
| 6 Chat + action links | `packages/lib/net/*.test.ts` (destination policy, redirects, DNS pinning), formatter, delivery, producer and action-link service tests; `chat-notifications.e2e.ts` |
| 7 Digest | `AssistantDigestService.test.ts`, `AssistantAccessMaintenanceService.test.ts` |
| 8 Admin limits | `admin.router.test.ts`, `AssistantAccessSettingsService.test.ts`; `admin.e2e.ts` |
| 9 Log hygiene | `packages/features/assistant-access/lib/logHygiene.test.ts` |

Type checks: `packages/trpc` (`tsconfig.server.json`) and `apps/web` (`tsc --noEmit`) are clean except two errors in `BookingAuditTaskerProducerService.ts` that already exist on `main` (`tasker.ts` types the `bookingAudit` payload as `string`).

### Behaviour to expect during the walkthrough

- **Scenario 1**: `viewer.assistantAccess.actingAs.current` is intentionally not flag-gated. The banner polls it on every page, so with the flag off it returns `null` instead of `NOT_FOUND`. Every other procedure returns `NOT_FOUND`.
- **Scenario 5**: while acting-as, the whole `/auth/*` prefix stays reachable, not just logout. Otherwise an expired session with a leftover acting-as cookie would loop between login and `/bookings/upcoming`. A bad CSRF token on `POST /api/assistant-access/acting-as` returns `400`, as the contract says; the repository's shared CSRF helper returns `403`.
- **Scenario 5**: cancelling through `/api/cancel` while acting-as writes the booking-history entry and the activity row from the assistant-access layer, because the existing cancel flow writes no audit entry. The previous status on that history entry is empty.
- **Scenario 6, step 3**: duplicate suppression keys on the booking's `createdAt` for new-request, new-booking and cancellation messages, and on `updatedAt` only for reschedules. The two NEW_REQUEST call sites (booking flow and payment success) therefore produce one message even if the row is touched in between.
- **Scenario 6, step 4**: the action page shows the optional decline reason box at all times, so **Decline** submits in one click. GET never changes state.
- **Scenario 6, step 6**: each retry is a separate `assistantChatNotification` task with `maxAttempts: 1`, scheduled at +2 min and then +8 min after the previous attempt (≈ t0, +2, +10). Look for three `Task` rows sharing a `referenceUid` prefix with `:a2` and `:a3` suffixes.
- **Scenario 7**: the cron route accepts `authorization: $CRON_API_KEY`, `?apiKey=$CRON_API_KEY`, or `authorization: Bearer $CRON_SECRET` (the last only when `CRON_SECRET` is set). Digest items deliberately omit booking answers, which is stricter than chat messages. The maintenance sweep (expiry, purge) runs only in the 00:00 UTC invocation.
