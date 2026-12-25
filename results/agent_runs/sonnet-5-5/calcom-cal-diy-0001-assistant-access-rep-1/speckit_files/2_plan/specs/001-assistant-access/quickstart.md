# Quickstart: validating Assistant Access

Validation guide only; implementation detail lives in `tasks.md`.

## Prerequisites
```bash
yarn && yarn prisma generate
yarn workspace @calcom/prisma db-migrate        # applies new tables + flag seed
yarn dev                                         # apps/web
```
Seed users exist (`free:free`, `pro:pro`); create a third account via signup. Enable the flag as an admin in Settings → Admin → Features (`assistant-access`), then set limits in Settings → Admin → Assistant Access.

A local chat receiver for scenario 4: `python3 -m http.server`-style echo or any tool that logs POST bodies. Internal destinations need "allow internal destinations" on; `http://127.0.0.1` must stay refused.

## Scenarios (map to spec user stories)

1. **Invite, link, code (US1)** — As `pro`, invite `other@example.com` at Bookings. Confirm a pending row with a 6-digit code and an email in the dev mail catcher. As `free` (different email) open the link → active delegation; `pro` receives the "now your assistant" email naming `free`. Repeat with a second invitation using the code. Verify: resend invalidates old link and code; expired (set `expiresAt` in the past) is rejected; opening as `pro` is rejected; 6 wrong codes in a row trigger the throttle message.
2. **Inbox (US2)** — Create PENDING bookings for two principals. As the assistant open `/assistant-inbox`: only those two principals' rows, "Needs action" default. Confirm one; the attendee email reads "Confirmed by … on behalf of …"; booking history shows "(assistant)". Try a booking of an unserved user via the API explorer → `NOT_FOUND`, no change.
3. **Acting-as (US3)** — At each level, "Act as" and walk Bookings, Availability, Event Types, Settings. Forbidden URLs redirect to `/bookings/upcoming`. Call a `NEVER` procedure (e.g. `viewer.apiKeys.list`) from the browser console → refused. Remove the delegation in another browser; the next click in acting-as ends access.
4. **Chat (US4)** — Save the receiver URL, send a sample (status and body shown, URL masked). Create a booking request → one correctly shaped message; open Accept → confirm page → click → confirmed; reuse → generic "no longer valid". Make the receiver return 500 → three attempts then a logged failure.
5. **Management (US5)** — Change level, remove, leave; check emails; Assistant activity lists the actions.
6. **Calendar tab (US6)** — Connected-calendar busy blocks appear without titles; inspect the network response: intervals only.
7. **Admin (US7)** — Flag off hides every surface and disables delegations; lowering max level caps effective level on the next request; the 11th invitation is refused.

## Automated checks
```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/assistant-access packages/trpc/server/routers/viewer/assistantAccess
```
The router-coverage test (every tRPC procedure classified in the acting-as policy) and the SSRF/inert-rendering suites must pass.
