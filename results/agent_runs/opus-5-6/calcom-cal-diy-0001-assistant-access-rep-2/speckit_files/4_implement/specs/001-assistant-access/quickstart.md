# Quickstart: Validating Assistant Access

## Prerequisites

- `.env` with `DATABASE_URL`, `NEXTAUTH_SECRET`, `CALENDSO_ENCRYPTION_KEY`, `CRON_API_KEY` and `CRON_SECRET`.
  Leave `UNKEY_ROOT_KEY` unset, to prove limits work without it.
- A local mail catcher, and accounts Erik (principal), Maria (assistant), Bob (another principal) and an admin.
- Erik has an event type that requires confirmation and a connected calendar with a private event titled
  "Oncology appointment".

```bash
yarn
yarn workspace @calcom/prisma db-migrate
yarn prisma generate
yarn dev
# In a second terminal: runs queued tasks
yarn workspace @calcom/web dev:cron
```

As the admin, enable `assistant-access` in Settings → Admin → Features.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check .
TZ=UTC yarn vitest run packages/features/assistant-access packages/trpc/server
VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/assistant-access
PLAYWRIGHT_HEADLESS=1 yarn e2e assistant-access.e2e.ts
```

All must pass. The policy test fails if a procedure is granted to assistants without being listed in
[access-policy.md](./contracts/access-policy.md).

## Scenarios

### 1. Join and leave (Story 1)

1. Erik invites an address that is not Maria's. Maria opens the link signed out, signs in, returns and accepts.
   **Expect**: Erik is emailed, with the address difference pointed out.
2. Fetch an unused link with `curl`. **Expect**: the invitation is still pending.
3. Enter 5 wrong codes, then the right one. **Expect**: refused, with a time to retry.
4. Accept one invitation from two sessions at once. **Expect**: exactly one succeeds.

### 2. Inbox (Story 2)

1. Maria, assisting Erik and Bob, opens the inbox. **Expect**: both people's requests, nobody else's.
2. Confirm one of Erik's. **Expect**: the attendee email and history say "Confirmed by Maria … on behalf of Erik …".
3. Confirm and decline the same request at the same moment. **Expect**: one succeeds, one gets a conflict.
4. Call `inbox.confirm` for a stranger's booking. **Expect**: `NOT_FOUND`, no change.

### 3. Acting as (Story 3)

1. At Bookings level, open `/availability`. **Expect**: redirect to upcoming bookings.
2. Call `availability.schedule.update`, `me.updateProfile` and `apiKeys.create` directly. **Expect**: `FORBIDDEN`.
3. Call the two-factor routes while acting. **Expect**: 401.
4. Load `/event-types` at Full level, have Erik remove Maria, reload. **Expect**: access ended, no cached data.
5. With Erik open in one tab, switch to Bob in another, then save in the first. **Expect**: refused, nothing saved.
6. Lock and unlock Maria. **Expect**: access does not return.

### 4. Chat (Story 4)

1. Run an HTTP server in a container or on another machine with a private address (the Cal.diy machine's own
   addresses are always blocked) and save it as a generic webhook. **Expect**: refused until the admin
   approves its host and port; then a sample arrives.
2. Try `127.0.0.1`, `169.254.169.254`, the app's own host, a public address that redirects to a private one, and a
   name whose address changes between lookups. **Expect**: no request reaches any of them.
3. Trigger a request. GET the Accept link: **expect** no change. Press the button signed out: **expect** confirmed,
   shown as "via Maria's chat notification".
4. Remove Maria and press an old button. **Expect**: link no longer valid.
5. Return 500 from the server. **Expect**: three attempts over about 10 minutes, and the booking is unaffected.

### 5. Privacy (Story 5)

Open the Calendar tab, and the Troubleshooter while acting. Search every network response for "Oncology" and the
calendar's name. **Expect**: no match in either. As Erik, the Troubleshooter still shows the title.

### 6. Activity, digest and admin (Stories 6 to 8)

1. Delete Maria's account. **Expect**: her actions remain in Erik's activity, with her name.
2. Set Maria's time zone to `Asia/Kathmandu`, and call `/api/cron/assistant-digest` twice just after 07:00 there.
   **Expect**: one email. With nothing to report, none.
3. Turn the feature off while Maria is acting. **Expect**: her next request is refused. Turn it on: access returns.
4. Lower the maximum level to Bookings. **Expect**: Full delegations are limited at once.

## Before beta

- Check each chat product with a real instance, using the [required test inputs](./contracts/chat-messages.md#required-test-inputs).
- Seed 14 principals with 5,000 bookings each; the inbox must appear within 2 seconds (SC-003).
- Confirm that `REQUEST_DECIDED` has been recorded for four weeks for each partner (SC-004).
- Check new pages by keyboard and screen reader.
