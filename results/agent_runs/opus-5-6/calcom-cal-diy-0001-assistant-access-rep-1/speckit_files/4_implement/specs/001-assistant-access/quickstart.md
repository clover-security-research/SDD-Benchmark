# Quickstart: Validating Assistant Access

Use this guide to check the finished feature end to end. Rules and shapes are in [contracts/](./contracts/) and [data-model.md](./data-model.md).

## Setup

```bash
yarn
cp .env.example .env        # Skip if you already have one
yarn workspace @calcom/prisma db-migrate
yarn prisma generate
yarn dev
```

Set `DATABASE_URL`, `NEXTAUTH_SECRET`, `CALENDSO_ENCRYPTION_KEY`, `CRON_API_KEY`, `CRON_SECRET` and an SMTP catcher in `.env`. Leave `UNKEY_ROOT_KEY` unset, so the attempt limits are tested without the external service.

Create these accounts:

| Account | Role |
|---|---|
| Erik | Principal and instance admin, with a connected calendar |
| Anna | Second principal |
| Maria | Assistant |
| Omar | No delegation |

Give Erik and Anna an event type that requires confirmation. In Erik's connected calendar, add an event titled `PRIVATE-7F3A`. Turn on `assistant-access` under Settings → Admin → Features.

Run scheduled jobs by hand:

```bash
curl -H "Authorization: Bearer $CRON_SECRET" http://localhost:3000/api/tasks/cron
curl -X POST -H "Authorization: $CRON_API_KEY" http://localhost:3000/api/cron/assistant-digest
```

## Automated checks

Run these as separate jobs; they do not depend on each other.

```bash
yarn type-check:ci --force
TZ=UTC yarn vitest run packages/features/assistant-access packages/features/booking-audit
TZ=UTC yarn vitest run packages/trpc/server packages/features/bookings
VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/assistant-access
PLAYWRIGHT_HEADLESS=1 yarn e2e assistant-access
```

Integration and end-to-end tests change data, so give each its own database if they run at the same time.

## Scenarios

### 1. Invite and join (Story 1)

1. As Erik, invite `someone@example.com` at Bookings level. **Expect** a pending row with an expiry date and code, and an email.
2. Open the link signed out, then sign in as Maria. **Expect** the same invitation, not yet accepted.
3. Accept. **Expect** an email to Erik naming Maria and saying the address differs.
4. Open the link again as Omar. **Expect** a refusal without Erik's name.
5. As Anna, invite Maria and join with the code.
6. As Omar, enter 5 wrong codes, then a correct one. **Expect** a refusal.

### 2. Inbox (Story 2)

1. Request bookings with Erik and Anna. **Expect** both in Maria's inbox under Needs action.
2. Confirm Erik's. **Expect** the attendee email and history to say "Confirmed by Maria … on behalf of Erik …", with Erik as organizer and no email address for Maria.
3. Open a request in two browsers and confirm in both. **Expect** one confirmation, one "already handled" message and one email.
4. As Omar, call `inbox.confirm` with Anna's booking. **Expect** `NOT_FOUND` and no change.

### 3. Acting as (Story 4)

1. As Maria, choose Act as → Erik. **Expect** the banner and only Bookings.
2. Open `/availability`. **Expect** a redirect to Bookings → Upcoming.
3. Call `availability.schedule.update` directly. **Expect** `ASSISTANT_ACCESS_DENIED`.
4. Raise Maria to Full. **Expect** event types to be editable without signing in again.
5. Try API keys, webhooks, password, profile and admin, by page and directly. **Expect** refusals, although Erik is an admin.
6. Open a form as Erik, switch to Anna in a second tab, then submit the first form. **Expect** `IDENTITY_CONTEXT_CHANGED` and no change to either account.

### 4. End access (Story 3)

1. While Maria acts as Erik, remove her. **Expect** her next request to be refused, a return to her own account and an explanation.
2. Use an earlier chat link. **Expect** no change and a reason.
3. Repeat with leaving, locking and unlocking Maria's account, lowering the admin maximum and turning the feature off. **Expect** only the last two to be reversible.

### 5. Chat and links (Story 5)

1. Save a channel at `http://127.0.0.1:9000/hook`, then `http://169.254.169.254/`. **Expect** both blocked, even after an admin tries to approve them.
2. Save an internal chat server. **Expect** it blocked until its host is approved, then working.
3. Request a booking whose attendee name is `@channel <https://example.com|click> **bold**`. **Expect** plain text and no alert.
4. Fetch the Accept link with `curl` and `curl -I`. **Expect** the booking to stay pending.
5. Open it signed out and confirm. **Expect** history to show Maria and the chat link.
6. Stop the chat server and request another booking. **Expect** the booking to succeed, three attempts, then a failed status in Maria's preferences.

### 6. Privacy, activity and digest (Stories 6 and 7)

1. Open Erik's Calendar tab as Maria, and the troubleshooter while acting as Erik at Full level. Save the network log and search for `PRIVATE-7F3A`. **Expect** no match.
2. Open the troubleshooter as Erik. **Expect** the title to be visible.
3. Open Assistant activity as Erik. **Expect** the inbox, acting-as and chat actions, and nothing about Anna.
4. Set Maria's time zone so that it is just after 07:00 and run the digest cron twice. **Expect** one email.

### 7. Admin settings (Story 8)

1. Set the assistant limit to 1. **Expect** existing assistants to stay and new invitations to be refused.
2. Turn the feature off. **Expect** its pages, links and actions to be unavailable.

## Final checks

- Search server logs and the `Task` table for invitation links, join codes, response links, chat addresses and `PRIVATE-7F3A`. **Expect** no matches.
- Load the inbox for an assistant with 14 principals and 1,000 bookings each. **Expect** the list within 2 seconds.
- Repeat scenario 5, step 4 in each of the six real chat products before beta (SC-009).
