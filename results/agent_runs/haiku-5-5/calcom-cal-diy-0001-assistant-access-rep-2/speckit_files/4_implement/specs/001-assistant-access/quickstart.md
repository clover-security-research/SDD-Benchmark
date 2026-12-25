# Quickstart: Validate Assistant Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide shows how to run the feature locally and check that each priority story works. It does not repeat the design. Procedure names, route paths and field definitions are in the contracts and the data model.

## 1. Prerequisites

- Repository set up as in `agents/rules/reference-local-dev.md` (`yarn`, `.env` created, database migrated).
- Two test accounts on the same instance: a principal (for example `pro`) and an assistant (for example `free`). These are the seeded local users from `reference-local-dev.md`.
- A third account for the "signed-in stranger" check (Story 2, scenario 2). Any additional seeded user works.
- A mailbox viewer for the local sender. The repo's local email capture is the usual option.
- Trigger.dev is optional. Without it, set `ENABLE_ASYNC_TASKER=false` so delivery runs inline.

## 2. Setup

```bash
# Dependencies and database
yarn
yarn workspace @calcom/prisma db-migrate
yarn prisma generate

# Enable the instance flag (seeded disabled by the migration)
# Set it in the database feature table or in the admin feature screen:
#   Feature.slug = 'assistant-access', enabled = true

# Run the web app
yarn dev
```

**Expected**: The Settings sidebar shows an "Assistants" entry for the principal. For a user with no delegation, the Assistant Inbox entry is absent.

**Flag-off check**: Set `enabled = false`. The Settings entry and the Assistant Inbox entry disappear, and acting-as requests are refused (FR-013, Edge Cases). Existing rows remain in the database.

## 3. Story 1: Invite by email (P1)

1. Sign in as the principal. Open Settings → Assistants.
2. Enter the assistant's email, choose "Bookings", label "Front desk", and submit.
3. **Expected**: A pending row appears with a 6-digit code. The assistant's mailbox receives an invitation with a `/assistants/join/<token>` link.
4. Sign in as the assistant and open the link.
5. **Expected**: The Accept page shows the principal's name and "Bookings". After Accept, the principal's mailbox receives "now your assistant" with the level.

**Negative checks**

- Invite the principal's own address. **Expected**: refused with an explanation (FR-009).
- Invite an address that already has an active delegation. **Expected**: refused (FR-009).
- Open the link while signed out. **Expected**: sent to sign-in, then returned to the same link (FR-003).

## 4. Story 2: Join by code (P1)

1. As the principal, read the 6-digit code for a pending invitation.
2. As a different signed-in user, open Settings → Assistants → Join with a code. Enter the code.
3. **Expected**: Joined to that invitation, regardless of the invited email (Story 2, scenario 2).

**Negative checks**

- Enter a wrong code five times within fifteen minutes. **Expected**: the sixth attempt is blocked for fifteen minutes (FR-006).
- Enter a code for a cancelled or expired invitation. **Expected**: the same generic "Code not valid" message as an unknown code (FR-007).
- Resend an invitation, then enter the old code. **Expected**: refused. The new code works (FR-005).

## 5. Story 3: Assistant Inbox (P1)

1. Give one assistant active delegations from two principals (repeat Story 1 or create rows through the test seed).
2. Create a pending booking request for each principal.
3. As the assistant, open the Assistant Inbox.
4. **Expected**: Rows from both principals, each with name and avatar. Filters default to all principals and "Needs action".
5. Confirm one request and decline the other, giving a reason.
6. **Expected**: Both changes complete without switching accounts. The attendee email reads "Confirmed by <assistant> on behalf of <principal>" (FR-027).
7. Open the booking's history as the principal.
8. **Expected**: The entry names the assistant as actor (FR-052).

**Level check**

- Use a delegation at "Bookings". Open a row's actions. **Expected**: only the Bookings actions appear (FR-026).

## 6. Story 4: Act as (P2)

1. Delegate at "Bookings & availability". As the assistant, choose Act as → principal.
2. **Expected**: A banner shows the principal's name, the level and Switch back on every page.
3. Open `/availability` directly. **Expected**: works.
4. Open `/event-types` directly. **Expected**: redirected to `/bookings/upcoming` (FR-032).
5. Open `/settings/assistants`. **Expected**: not reachable (FR-020).
6. Use the API from the browser console to call an event-type mutation. **Expected**: refused by the level map (FR-016, SC-004).

## 7. Story 5: Chat notifications (P2)

1. As the assistant, open Settings → Assistants → Notifications for the principal.
2. Paste a webhook URL. Choose the channel kind. Select "Send a sample message".
3. **Expected**: The dialog shows the HTTP status and the response body from the chat server (FR-043).
4. Trigger a new booking request for the principal.
5. **Expected**: The message contains the principal's name, the event type, the time in the principal's time zone, the attendee, and Accept, Decline, Reschedule and Cancel links (FR-047, FR-048).
6. Click Accept while signed out.
7. **Expected**: The booking is accepted, the same as the principal's own "New booking request" link (Story 5, scenario 5).

**Private destination check**

- Point the channel at a host on a private network reachable from the instance, for example a local Mattermost. **Expected**: delivery succeeds (FR-044). Cloud metadata addresses are refused.

**Redirect check**

- Point the channel at a URL that returns 307. **Expected**: followed and delivered (FR-045).

**Failure check**

- Point the channel at a URL that returns 500. **Expected**: three attempts recorded in the delivery status, the last marked final, and the booking still in the inbox (FR-049).

## 8. Story 6: Removal and leaving (P2)

1. As the principal, remove the assistant while the assistant has an open acting-as session.
2. As the assistant, make the next request for that principal (for example, open the inbox).
3. **Expected**: refused. The principal disappears from the inbox and the Act as menu. Both parties receive emails (FR-035, FR-037).
4. Repeat with "Leave" from "People I assist". **Expected**: the delegation ends and the principal is emailed (FR-036).

## 9. Story 7: Activity (P3)

1. As the assistant, confirm a booking from the inbox. Then act as the principal and change a booking's location.
2. As the principal, open assistant activity.
3. **Expected**: Both entries are listed with the assistant named. The inbox entry shows the assistant as actor. The acting-as entry shows "by <assistant> (assistant)" (FR-053, FR-054).

## 10. Story 8: Digest (P3)

1. Enable the digest for a principal as the assistant, with the assistant's time zone set.
2. Advance the clock to 07:00 in that time zone (use the test clock utility or run the digest task with a fixed `now`).
3. **Expected**: One digest email per principal with upcoming bookings or open requests. No email if there is nothing to report (Assumptions).
4. Run the task again the same day. **Expected**: no second email (R12, idempotency).

## 11. Story 9: Calendar tab (P3)

1. As the assistant, open the principal's Calendar tab in the inbox.
2. Compare the week view with the principal's Availability → Troubleshooter for the same week.
3. **Expected**: Matching busy and free blocks. Busy blocks show no titles, descriptions, locations or attendees (FR-022, SC-009).

## 12. Automated checks

Run these before opening a PR (CLAUDE.md, "Commands"):

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/assistant-access
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/assistants
```

The access-level policy and the procedure level map have exhaustive unit tests. Those tests are the primary evidence for SC-004.

## 13. Done when

- Every scenario in sections 3 to 11 passes, including the negative checks.
- The automated checks pass.
- The security review items in plan.md are closed or explicitly accepted.
