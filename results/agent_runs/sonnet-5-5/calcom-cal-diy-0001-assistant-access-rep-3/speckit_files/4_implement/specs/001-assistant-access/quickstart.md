# Quickstart: validating Assistant Access

Validation guide. For contracts see [contracts/](./contracts/) and for entities see [data-model.md](./data-model.md). No implementation code lives here.

## Prerequisites

```bash
yarn                              # install
cp .env.example .env              # DATABASE_URL, NEXTAUTH_SECRET, CALENDSO_ENCRYPTION_KEY, CRON_API_KEY
yarn prisma generate
yarn workspace @calcom/prisma db-migrate   # applies the assistant-access migration
yarn dev                          # apps/web
```

Seeded dev users (password = username): `free`, `pro`. Create a third user for the multi-principal checks (sign-up or `yarn db-seed`).

Enable the feature: sign in as an instance admin → Settings → Admin → Features → turn on `assistant-access`, then Settings → Admin → Assistant Access (defaults: max level Full, max assistants 10).

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/assistant-access packages/trpc/server/routers/viewer/assistant
TZ=UTC yarn vitest run packages/features/booking-audit packages/emails
# DB-backed repository tests (need a Postgres DATABASE_URL):
TZ=UTC yarn test:integration packages/features/assistant-access   # if the repo's integration runner is configured
# E2E (only with the ready-for-e2e label / on request):
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/assistant-access.e2e.ts
```

Must-pass suites and what they prove:

| Suite | Proves |
|---|---|
| `policyCoverage.test.ts` | Every tRPC procedure is classified, and the "never" list is intact (FR-013, FR-023, SC-006) |
| `AssistantAccessResolver.test.ts` | Effective level `min(granted, max)`, flag off, locked or deleted accounts, and revoked state refuse (FR-024, SC-004) |
| `AssistantInvitationService.test.ts` | Single use, concurrency (two simultaneous accepts, one winner), self-accept, expiry, resend and cancel invalidation, throttle and lock (FR-004..008) |
| `safeChatFetch.test.ts` | Loopback, link-local and metadata refused, private allowed only when allow-listed, redirect re-validation, rebinding (the connected IP is checked) (FR-034/035) |
| Formatter tests | Per-product fixtures, truncation and escaping with hostile input (FR-029) |
| `chatActionToken.test.ts` / chat-action route | Binding to booking and delegation, ended delegation refuses, GET never mutates, first wins (FR-031) |
| Inbox service tests | Cross-principal isolation, client-supplied `principalIds` cannot widen, attribution (FR-014/018/039) |
| Busy-only DTO test | The calendar response has no title/attendee/location fields (FR-019/042) |
| Booking-audit tests | "by Name (assistant)" display and the 90-day activity filter (FR-039/041) |
| Digest test | 07:00 in the assistant's zone, dedupe per day, empty skipped, zone change follows (FR-037) |

## Manual scenarios

**S1 – Invite by link and by code (US1, SC-001/002)**
1. As `pro`: Settings → Assistants → Invite (email of user B, level *Bookings*, label "Front desk"). Expect a pending row with a 6-digit code and an invitation email (check the dev mail catcher).
2. As B (a different email than invited): open the link. Expect the delegation to become active, and `pro` receives "…is now your assistant (Bookings)".
3. Repeat with a new invite and enter the code at *Join with a code*. The code and link stop working afterwards. Re-using either gives a clear message.
4. Not-signed-in link: open it logged out, sign in, and you land on the same link and the join completes.
5. Resend: the old link and code are dead. Cancel: both are dead. Wait for or fake the 14-day expiry (set `expiresAt` in the past) and get "expired".
6. Open your own link or enter your own code: refused.
7. Wrong code six times as one user: throttled, a correct code is then refused until the lock clears, and `warn` logs appear with no code in them.

**S2 – Inbox (US2, SC-003)**
1. B has delegations from two principals, each with a pending request (book through each principal's public page on an event type requiring confirmation).
2. `/assistant` defaults to *Needs action* with principal name and avatar on each row. Filter by principal and date range.
3. Confirm one and decline the other with a reason. The attendee email says "Confirmed by B on behalf of <principal>". Booking history shows "by B (assistant)".
4. A user with no delegation has no nav entry, and `/assistant` shows no data. Remove the delegation, and the rows vanish and an action on an old row is refused.
5. The Calendar tab shows only free/busy blocks (create a personal event with a distinctive title and confirm the title never appears in the network response).

**S3 – Acting as (US4)**
1. B with *Bookings & availability*: avatar menu → Act as → principal. The banner shows the principal, level and Switch back.
2. Edit a schedule and a date override, which are saved for the principal. Visit `/event-types` by URL and get redirected to `/bookings/upcoming`. Settings → Assistants, password, 2FA, API keys and `/settings/admin` are unreachable, including by calling the tRPC endpoints directly (expect `FORBIDDEN`).
3. Switch to another principal and back to yourself with no stale data and no sign-out.
4. As a *Full* assistant of an instance admin: no admin capability.

**S4 – Revocation (US5, SC-004)**
1. B is acting-as in an open tab. The principal removes B. B's very next click or reload is refused and returns to B's own account. The same for lowering the level (applies immediately), the admin turning the flag off, and locking either user.
2. B can no longer see the principal in the inbox or Act as menu. A chat Accept link from before removal does nothing.
3. Assistant activity (principal's page) lists only the last 90 days of entries on the principal's own bookings made by their assistants.

**S5 – Chat (US3, SC-007)** (use a local Mattermost or any request catcher; add its internal host to Admin → Assistant Access → allowed destinations for the internal case)
1. As B: choose the product, paste the URL, pick events, click *Send a sample message* to see the HTTP status and body.
2. Create a booking request: one message arrives within 1 min, with the principal name, event type, time in the principal's zone, attendee, and "show in notifications" answers. Open Accept (a confirm page appears, with nothing changed yet), click once and the booking is confirmed and attributed to B. A second Accept shows "already handled".
3. Destinations: `http://127.0.0.1`, `http://169.254.169.254`, and a redirect to either are refused. A private address works only after the admin allows it.
4. Stop the receiver: expect 3 attempts over about 10 min and then an abandoned-delivery error log, and the booking itself is unaffected.
5. Digest: set the assistant's zone so it is 07:00 now (or call the cron route with a fixed clock in tests). Expect one email, and none on an empty day.

**S6 – Admin limits (US6)**
1. Flag off → no nav, no pages, delegations grant nothing. Back on → they work again.
2. Max level *Bookings*: the invite dialog offers only that level and a crafted request for a higher one is refused. Lowering the max below an existing delegation caps it at once, and raising it does not exceed what was granted.
3. Max assistants N: the (N+1)th active-or-pending invite is refused with the limit named.

## Expected outcomes (done when)

- All scenarios above behave as described and the automated suites pass.
- `yarn type-check:ci --force` and Biome are clean, and new code has ≥ 80% coverage.
- No log line contains a webhook URL, a join code or an invitation token (grep the test logs).

## Known deviations to verify with stakeholders

- Digest for time zones with 30/45-minute offsets arrives at 07:30/07:45 local (hourly cron, research D15).
- The instance-wide code-guess lock can briefly block code entry (not link joins) for everyone (research D8).
