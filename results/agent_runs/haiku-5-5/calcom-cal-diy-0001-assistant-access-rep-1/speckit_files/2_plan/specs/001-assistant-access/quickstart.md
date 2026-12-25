# Quickstart: Assistant Access validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Model**: [data-model.md](./data-model.md)

Use this guide to prove the feature works end to end. It names what to run and what to expect; it does not repeat implementation code.

## Prerequisites

- Local checkout on the feature branch with the six PRs from plan.md merged (or the stack checked out).
- Node and Yarn per the repository (`yarn` installed at the root).
- A PostgreSQL database and `.env` per `agents/rules/reference-local-dev.md`.
- Two seeded local users, for example `pro` (principal) and `free` (assistant). The seed passwords match the usernames.
- Optional for chat checks: a local incoming-webhook receiver (any HTTP server that logs requests and returns 200), and a second receiver that returns 500 for the retry check.

## Setup

```bash
# Install and generate Prisma types after the schema change
yarn
yarn prisma generate

# Apply the migration (creates tables and seeds the flag, off by default)
yarn workspace @calcom/prisma db-migrate

# Type check and unit tests for the feature slice
yarn type-check:ci --force
TZ=UTC yarn vitest run packages/features/assistant-access
TZ=UTC yarn vitest run packages/trpc/server/routers/loggedInViewer
```

Enable the flag for local validation: in Settings → Admin → Flags (`/settings/admin/flags`), turn on `assistant-access`. With the flag off, none of the steps below should show assistant UI (FR-055).

Set instance limits in `.env` for the scenarios (defaults shown):

```bash
ASSISTANT_ACCESS_MAX_PER_PRINCIPAL=10
ASSISTANT_ACCESS_MAX_LEVEL=FULL
```

Start the app:

```bash
yarn dev
```

## Scenarios

Each scenario maps to a spec user story. Run them in order; later ones use the delegation created earlier.

### S1: Invite and accept by link (US1, FR-001 to FR-004, FR-009)

1. Sign in as `pro`. Open Settings → Assistants. Invite `free`'s email at "Bookings" with a label.
   - Expect: pending invitation listed with a 6-digit code; invitation email sent.
2. Sign in as `free` in a second browser profile. Open the invitation link.
   - Expect: accept prompt with principal name and level. Accept.
   - Expect: `pro` receives the "assistant joined" email naming `free` and the level.
3. As `free`, open the Assistant Inbox.
   - Expect: `pro`'s pending requests listed (none yet is acceptable).

### S2: Join with a code when email is not delivered (US2, FR-005, FR-006, SC-002, SC-009)

1. As `pro`, create a second invitation to a third address; note the code. Do not open the email.
2. As the third user (signed in), Settings → Assistants → Join with a code, enter the code.
   - Expect: active assistant at the invited level within 2 minutes (SC-002).
3. Create a fourth invitation; as a signed-in user enter a wrong code 5 times.
   - Expect: the 6th attempt is refused with a cooling-off message; no delegation created (SC-009).
4. Cancel an invitation as `pro`, then enter its code.
   - Expect: rejected with a clear message; nothing changes (US2 scenario 3).

### S3: Access levels and acting-as (US5, FR-026 to FR-033)

1. As `free` (who has a `BOOKINGS` delegation from `pro`), open the avatar menu → Act as → `pro`.
   - Expect: banner at top of every page with `pro`'s name, the level, and Switch back.
2. Visit `/event-types` in acting-as mode at `BOOKINGS`.
   - Expect: redirected to `pro`'s `/bookings/upcoming` (FR-028). Navigation does not show Event Types.
3. As `pro`, raise the delegation to `FULL`. As `free`, reload Event Types.
   - Expect: page loads and edits save to `pro`'s event types (US5 scenario 2).
4. Open Settings → Assistants while acting as `pro`.
   - Expect: not shown; direct URL refuses (FR-029).
5. Click Switch back.
   - Expect: back to own account without sign-out (FR-031).
6. Try to act as a user with no delegation (craft the request in devtools).
   - Expect: refused (FR-033).

### S4: Assistant Inbox across principals (US3, FR-019 to FR-025, SC-003, SC-005, SC-006)

1. Give `free` delegations from two or three principals. Create one pending booking request for each (use the public booking page with an event type that requires confirmation).
   - Expect: inbox lists requests from all principals, default filter "Needs action", each row shows principal name and avatar (FR-020, FR-021).
2. Filter by one principal; then clear.
   - Expect: filter applies; default restored on reload.
3. On a `BOOKINGS` row, open actions.
   - Expect: Confirm, Decline, Reschedule, Cancel, Mark no-show only; no availability or event-type actions (FR-022).
4. Confirm a request.
   - Expect: row updates; attendee receives a confirmation naming both `free` and `pro` (FR-023, SC-005).
   - Expect: `pro`'s booking history shows "by free (assistant)" (FR-052).
5. Open the Calendar tab for a principal.
   - Expect: week view of busy/free only; no titles or attendee names (FR-025, SC-006). Check the network response: only `start`, `end`, `timezone` fields.
6. Open a request that was already confirmed in another tab and click Confirm.
   - Expect: "already handled", no change (US4 scenario 4).

### S5: Chat notifications (US4, FR-039 to FR-049, SC-007)

1. As `free`, Settings → Assistants → People I assist → `pro` → channel. Choose type, paste the receiver URL. Save.
   - Expect: the field shows a masked URL only; reopening the dialog does not reveal the full URL (FR-041).
2. Click Send a sample message.
   - Expect: the receiver logs one request; the dialog shows HTTP status and the response body (FR-044).
3. Point the channel at the failing receiver (500). Send a sample.
   - Expect: a 500 status and body shown. Create a booking request for `pro`; expect up to 3 retries over about 10 minutes (async tasker), then the last status is shown in channel settings (FR-045).
4. Point the channel at a URL that answers with a 301 to a 200 endpoint.
   - Expect: redirect followed; message delivered (FR-043).
5. Point the channel at an internal hostname (for example `http://receiver.internal:8080`) on the office network.
   - Expect: delivered (FR-042). Also confirm a URL with a non-HTTP scheme is refused at save time.
6. Accept from the chat message link while signed out.
   - Expect: request confirmed as if `pro` clicked Accept in their email (US4 scenario 3).
7. Click Accept again on the same message.
   - Expect: "already handled" response (US4 scenario 4).
8. Two assistants share one URL with notifications on: both receive a message; first action wins (FR-049).

### S6: Revocation (US7, FR-036, FR-038, SC-004)

1. Have `free` in acting-as mode for `pro` and viewing the inbox.
2. As `pro`, Settings → Assistants → Remove `free`, confirm.
   - Expect: `free` is emailed; `pro` disappears from the inbox and Act as menu on next load.
3. In the stale acting-as tab, submit any change.
   - Expect: refused, and the session is returned to `free`'s own account (SC-004, US7 scenario 2).
4. Send a new booking request to `pro` with the removed channel configured.
   - Expect: no chat message (US7 scenario 3).
5. Delete `free`'s account (test account only).
   - Expect: delegation ends; `pro`'s activity keeps historical entries (data-model.md).

### S7: Principal activity and digest (US6, FR-050, FR-053)

1. After S4 step 4, as `pro`, open Assistant activity.
   - Expect: the confirmation listed with `free`'s name and time (US6 scenario 1).
2. Set `free`'s digest on; set the local clock or the cron's dry-run to 07:00 in `free`'s time zone.
   - Expect: one digest email covering all principals `free` serves, once per local day (FR-050).

## Done checks

- [ ] Every scenario above passes with the flag on.
- [ ] With the flag off, no assistant UI or route responds with data (FR-055).
- [ ] `yarn type-check:ci --force` passes on the stack.
- [ ] `TZ=UTC yarn vitest run packages/features/assistant-access` passes.
- [ ] `yarn biome check --write .` reports no errors on changed files.
- [ ] No response in the network log contains a full chat webhook URL or `credential.key`.
- [ ] Each PR in the stack is under 500 changed lines and 10 code files (plan.md, Phasing).
