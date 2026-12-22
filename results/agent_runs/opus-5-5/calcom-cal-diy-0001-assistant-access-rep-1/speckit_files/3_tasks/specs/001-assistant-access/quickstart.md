# Quickstart: Validating Assistant Access

**Feature**: `001-assistant-access` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end once implemented. It references the contracts rather than repeating them: [acting-as-policy](./contracts/acting-as-policy.md), [tRPC](./contracts/trpc-assistant-access.md), [HTTP routes](./contracts/http-routes.md), [chat payloads](./contracts/chat-payloads.md), [emails](./contracts/emails.md), [data model](./data-model.md).

## Prerequisites

- Local setup per `agents/rules/reference-local-dev.md` (PostgreSQL, `.env` with `NEXTAUTH_SECRET`, `CALENDSO_ENCRYPTION_KEY`, `CRON_API_KEY`).
- Mail catcher for emails (`packages/emails/docker-compose.yml` starts MailHog).
- Three seeded users. Seed passwords equal usernames (for example `pro:pro`, `free:free`, plus one more such as `trial:trial`). Below: **P** = principal (`pro`), **A** = assistant (`free`), **C** = unrelated user (`trial`). One instance admin (the seeded `admin` user).

```bash
yarn
yarn workspace @calcom/prisma db-migrate     # applies add_assistant_access + seed_assistant_access_feature
yarn prisma generate
yarn dev
```

Turn the flag on at **Settings → Admin → Features → `assistant-access`**. Optionally visit **Settings → Admin → Assistant Access** and confirm the defaults (Full calendar management, 10 assistants, empty allow-lists).

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/assistant-access
TZ=UTC yarn vitest run packages/trpc/server/middlewares/actingAs      # includes the "every procedure classified" test
VITEST_MODE=integration yarn test packages/features/assistant-access   # repository / transaction tests (real DB)
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/assistant-access     # E2E suites are "Ask first" in CLAUDE.md; in CI they need the ready-for-e2e label
```

Expected: all green. In particular `procedurePolicy.test.ts` fails if any authenticated tRPC procedure is unclassified, and `ChatDestinationPolicy.test.ts` covers every row of the policy table.

## Manual scenarios

Each scenario lists the spec story it proves and the expected outcome.

### S1. Invite by link, same address (US1, SC-001)

1. As **P**: Settings → Assistants → **Invite**, A's email, level *Bookings*, label "Front desk".
   → A pending row shows a 6-digit code and an expiry 14 days out. MailHog has the invitation for A.
2. As **A** (signed out): open the email link → login → back on the invite page → **Accept**.
   → Redirected to preferences. P's list shows A *active*. MailHog has "… is now your assistant (Bookings)" for P.
3. Try inviting P's own email, and A again. → Both refused with the messages in the tRPC contract.

### S2. Code / different address needs approval (US2, D1, SC-010)

1. As **P**: invite `someone@example.com`. Note the code.
2. As **C**: Settings → Assistants → People I assist → **Join with a code** → enter it.
   → "Waiting for P to approve". C has no inbox and cannot switch into P (`POST /api/assistant-access/acting-as` → 404).
3. As **P**: the pending row shows C's name and account email → **Approve**. → C is active.
4. Lockout: as **C**, submit 5 wrong codes. → The 6th attempt (even a correct code) returns `TOO_MANY_REQUESTS` for 15 min.
5. Resend: P resends an invitation. → The old link and old code both show the generic "no longer valid" message.

### S3. Inbox across principals (US3, SC-003, SC-006)

1. Make a second principal (**P2** = C) invite A, and accept. Create an event type requiring confirmation for each of P and P2. Book one slot on each as a guest.
2. As **A**: open **Assistant Inbox**. → Both requests appear, each with its principal's name and avatar, under "Needs action".
3. **Confirm** P's request (≤ 3 clicks). → Booking accepted. The attendee email (MailHog) contains "Confirmed by {A} on behalf of {P}". P's booking → History shows "by {A} (assistant)".
4. Tamper: call `viewer.assistantAccess.inbox.confirm` with a booking id owned by a user who has not delegated to A. → `FORBIDDEN`, nothing changes.

### S4. Revocation is immediate (US4, SC-007)

1. As **A**: switch into P (avatar menu → Act as → P). Keep the tab open.
2. As **P** (other browser): remove A.
3. As **A**: click anything. → Back on own account with the "removed" message. P is gone from the inbox and the Act-as menu. MailHog has the "removed" email.
4. Repeat with *Leave* from A's side, with an admin lock of P, and with the flag turned off. → Same effect on the next request. When the flag is turned back on, delegations are restored (except the locked and removed ones).

### S5. Level enforcement on the server (US5, SC-008)

For each level (B, BA, F), switch A into P and, using the browser devtools or `curl` with A's cookies **including `calcom-acting-as`**:

| Call | B | BA | F |
|------|---|----|---|
| `viewer.bookings.confirm` (P's pending booking) | ✓ | ✓ | ✓ |
| `viewer.availability.schedule.update` | ✗ | ✓ | ✓ |
| `viewer.eventTypesHeavy.update` | ✗ | ✗ | ✓ |
| `viewer.me.updateProfile`, `viewer.apiKeys.create`, `viewer.webhook.create`, `viewer.auth.changePassword`, `viewer.assistantAccess.principal.invite`, any `viewer.admin.*` (with P as admin) | ✗ | ✗ | ✗ |
| `GET /settings/my-account/profile` | redirect | redirect | redirect |
| `GET /event-types` | redirect | redirect | ✓ |
| `POST /api/integrations/*`, `/api/user/*` | 403 | 403 | 403 |

✗ = `FORBIDDEN` / `403`, and nothing changes in the DB. Then downgrade A from F to B while A is on `/event-types` → the next request redirects to Bookings. Audit check: a booking change made while acting as shows actor = P, impersonator = A ("by A (assistant)").

### S6. Chat delivery and destination policy (US6, SC-009)

1. Run a local receiver on a **public-looking test address** (or use a request-bin service), and as **A** set Slack kind + its URL → **Send a sample message**. → The dialog shows the status and ≤ 2 KB of body as plain text.
2. Try URLs `http://127.0.0.1:8080`, `http://169.254.169.254/latest/meta-data`, `http://[::ffff:127.0.0.1]/`, `http://10.0.0.5/`, and a public host that redirects to `http://127.0.0.1/`. → All refused with "This destination is not allowed on this instance — ask your administrator". The local receiver logs **no** request. Delivery log rows have `outcome = REFUSED`.
3. As admin: add `10.0.0.0/8` to the allow-list. → `http://10.0.0.5/` is accepted. `127.0.0.1` is still refused, and adding `127.0.0.0/8` is rejected at save.
4. Create a booking request for P. → One message in the receiver, in the Slack shape from the chat-payloads contract.
5. Open the **Accept** link in a private window (signed out). → Login page, booking unchanged. `curl` the link (link-preview simulation) → no change. As A (signed in) → confirmation page → **Confirm** → booking accepted, history shows A, attendee email says "on behalf of".
6. Open the same link again → "Already confirmed by A …".
7. Turn off attendee details as P → the next message omits name, email and answers.
8. Make the receiver return 500 → three attempts at roughly 0, 2 and 6 minutes in the delivery log. Remove A while a retry is pending → no further attempt is sent (`SKIPPED`).

### S7. Activity and digest (US7, US8, SC-011)

1. As **P**: Settings → Assistants → **Assistant activity** → S3 and S5 actions appear, newest first, attributed to A with mode (inbox / chat / acting as).
2. Give P an external calendar event titled "Doctor appointment" (or simulate busy times in a test). As **A**: inbox → P → **Calendar** tab → a "Busy" block with no title. Inspect the network response for `calendar.week` → no `title` in `busy[]`. Switch into P at BA → Troubleshooter → also "Busy" only.
3. Digest: set A's time zone so local time is 07:05, then call `curl -H "Authorization: $CRON_API_KEY" localhost:3000/api/cron/assistant-digest`. → One email listing P's pending requests. A second call the same day → no new email. With nothing pending → no email.

### S8. Performance (SC-004)

Seed 14 principals × 50 upcoming bookings delegated to A (a script in `apps/web/playwright/assistant-access/fixtures`). Measure `viewer.assistantAccess.inbox.list` for the first page → p95 < 2 s locally (expected tens of milliseconds).
