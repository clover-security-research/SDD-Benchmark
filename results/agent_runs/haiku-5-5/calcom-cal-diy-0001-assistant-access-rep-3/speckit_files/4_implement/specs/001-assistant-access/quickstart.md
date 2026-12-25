# Quickstart: Validate Assistant Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data**: [data-model.md](./data-model.md)

This guide proves the feature works end to end on a local instance. It does not repeat implementation detail; see the contracts for shapes and tasks.md (created later by `/speckit-tasks`) for the build order.

## Prerequisites

- Node and Yarn as in the repo's `package.json` (`yarn@4.12.0`).
- PostgreSQL reachable through `DATABASE_URL` and `DATABASE_DIRECT_URL` (see `agents/rules/reference-local-dev.md`).
- `NEXTAUTH_SECRET` and `CALENDSO_ENCRYPTION_KEY` set in `.env`.
- Redis reachable if you want the join-attempt limiter to behave as in production. Without it, the in-memory fallback in `packages/lib/rateLimit.ts` applies.
- Seeded test users `free:free` and `pro:pro` (from the local dev seed). Create a third user `assistant:assistant` for the assistant role, or use the seed's second free user.

## 1. Install, generate and migrate

```bash
yarn
yarn prisma generate
yarn workspace @calcom/prisma db-migrate
```

Expect the migrations `*_assistant_access_schema` and `*_seed_assistant_access_feature` to apply cleanly.

## 2. Turn the feature on

1. Sign in as an admin.
2. Open Settings → Admin → Flags and enable `assistant-access`.
3. Open Settings → Admin → Assistant access and check the defaults: max assistants per principal `10`, max level `Full calendar management`.

Expected: the feature is invisible to every other user until enabled.

## 3. Invite and join by email (US1, US2)

1. Sign in as `pro`. Open Settings → Assistants. Enter the assistant's email, choose "Bookings", submit.
2. Expected: a pending row shows a 6-digit code. An invitation email is sent (check the dev mail output).
3. Open the invitation link in a browser signed in as `free`. Expected: the delegation becomes active. `pro` receives the "now your assistant" email.
4. Negative check: open the same link while signed out. Expected: sign-in, then return to the link.
5. Join by code instead: invite a second assistant, sign in as that user, open Settings → Assistants → Join with a code, enter the code. Expected: joined.
6. Lockout: enter five wrong codes. Expected: the sixth attempt is blocked for 15 minutes with a generic message that does not say whether a code exists.
7. Expired or old code: resend an invitation, then try the old code. Expected: rejected.

## 4. Combined inbox (US3)

1. Make `free` an assistant for two principals (`pro` and a second principal), each with one pending request.
2. Sign in as `free`. Open the Assistant Inbox.
3. Expected: both requests appear under "Needs action", each labelled with its principal's name and avatar.
4. Confirm one request inline. Expected: booking confirmed, the row updates, no account switch.
5. Open the attendee's confirmation email. Expected: "Confirmed by {free} on behalf of {pro}".

## 5. Chat notifications (US4)

1. As `pro`'s assistant, open the Chat section of that delegation. Choose a kind and enter a webhook URL.
2. Use "Send sample". Expected: the HTTP status and the response body from the chat server appear.
3. Point the channel at a local webhook receiver on an internal address (self-hosted only). Expected: delivered. On SaaS, expected: a clear refusal.
4. Create a request for `pro`. Expected: a message with the details and Accept and Decline links.
5. Open the Accept link while signed out. Expected: a page with one button; the booking is confirmed only after the button is pressed.
6. Press Accept again. Expected: the current state is shown, and nothing changes.

## 6. Acting as (US5)

1. As `free` at Full level, open the avatar menu → Act as → `pro`. Expected: the banner "Acting as {pro} · Switch back" appears on every page.
2. Edit an event type's duration. Expected: saved. Switch back.
3. Set the same delegation to Bookings level, act as `pro`, open an Event Types URL. Expected: redirected to Bookings → Upcoming.
4. Open Settings → Assistants while acting as. Expected: unavailable.

## 7. Revocation takes effect immediately (US6, SC-003)

1. Keep `free` acting as `pro` in one browser tab.
2. In another browser as `pro`, remove `free`.
3. In the first tab, attempt any action. Expected: refused, and the tab is returned to `free`'s own account. No sign-out needed.

## 8. Calendar privacy (US8, FR-035, SC-007)

1. As `pro`, connect a calendar with an event titled "Divorce consultation" (a test calendar).
2. As `free` at each of the three levels, open the inbox Calendar tab for `pro`.
3. Expected: busy blocks only. The title, attendees, location and description never appear, and no network response contains them.

## 9. Activity and audit (US7, FR-052)

1. Perform one inbox confirmation and one acting-as edit.
2. As `pro`, open Assistant activity. Expected: both entries, with the assistant's name, the booking and the time.

## 10. Automated checks

```bash
TZ=UTC yarn vitest run packages/features/assistant-access
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/assistant
yarn type-check:ci --force
yarn biome check --write .
```

Expected: all pass. Coverage on new code at or above 80% (`testing-coverage-requirements.md`).

## Troubleshooting

- A page shows the feature as missing: confirm the `assistant-access` flag in Settings → Admin → Flags.
- Types missing after a schema change: `yarn prisma generate`, then `cd packages/trpc && yarn build` (`ci-git-workflow.md`).
- A chat delivery fails with a blocked address on a self-hosted instance: confirm `IS_SELF_HOSTED` is true and that the host is not a cloud metadata address.
