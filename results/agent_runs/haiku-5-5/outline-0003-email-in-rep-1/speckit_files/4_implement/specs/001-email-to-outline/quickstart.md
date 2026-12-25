# Quickstart: Email to Outline

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

A validation guide for proving the feature works end to end. It does not repeat the API shapes or the data model; follow the links for those.

## Prerequisites

- A local checkout on branch `001-email-to-outline` with dependencies installed (`yarn install`).
- PostgreSQL and Redis running as the repository's development setup expects.
- A workspace with at least one admin, one manager and one viewer of a collection. Use three accounts with distinct emails.
- For the provider-independent checks, a test inbound domain value (for example `inbound.test.local`) and a test signing key. Real provider accounts are needed only for the final SES and Mailgun smoke tests.

## Environment

Set in the local environment (never committed):

```bash
INBOUND_EMAIL_PROVIDER=mailgun          # or ses
INBOUND_EMAIL_DOMAIN=inbound.test.local
MAILGUN_SIGNING_KEY=<test key>
MAILGUN_API_KEY=<test key>
```

Without these the feature must be unavailable: the collection menu offers no email option (spec User Story 7, scenario 1). Check that first.

## Setup commands

```bash
yarn install
yarn db:migrate
yarn dev
```

## Automated checks

Run the feature's unit and integration tests by file, per the repository rules:

```bash
yarn test server/utils/inboundEmail
yarn test server/commands/inboundEmailProcessor.test.ts
yarn test server/routes/api/collectionEmailAddresses
yarn test server/routes/api/inboundEmail
yarn test server/queues/tasks/ProcessInboundEmailTask.test.ts
yarn test server/emails/templates/InboundEmailConfirmationEmail.test.tsx
yarn test app/scenes/Collection
yarn tsc
yarn lint
```

Expected: all pass. The access tests for SC-004 and the reply-quote fixtures for SC-009 are in the commands and utils suites above.

## Scenario 1: Turn email on, copy, regenerate, turn off (User Story 2)

1. As a manager, open a collection menu. Expect "Turn on email" (or equivalent), then "Copy email address" once it is on.
2. Turn email on. Expect one address matching `<collection-slug>-<10 chars>@inbound.test.local` (FR-001).
3. Regenerate. Expect a different token. Send a test message to the old address: expect no page and no delivery-log entry for a filed message.
4. Turn email off. Expect the address to disappear from the Overview footer and the menu.
5. As a viewer of the same collection, expect the address and "Copy email address", but not the manage controls or the delivery log (FR-011, FR-036).

## Scenario 2: Forward an email as a new page (User Story 1)

1. Build a raw MIME fixture with the subject `Fwd: Price change for nitrile gloves, effective 1 March`, an HTML body with a table, a list and a link, and one PDF attachment under the upload limit.
2. Send it through the provider webhook (see Scenario 5 for the local signed-request approach).
3. Within 30 seconds (SC-001), expect a published top-level page with the exact title, the table, list and link preserved, the PDF as a file block at the end, and the header "Sent by <member name> via email".
4. Expect the sender's account email to receive a confirmation with the title and a link (FR-020).
5. Check the delivery log as a manager: one `Filed` entry with SPF, DKIM and DMARC results and a link to the page (FR-028, FR-030).

## Scenario 3: Viewer sends mail (User Story 3)

1. Send from the viewer's account email to the address.
2. Expect a page whose creator is the address owner and whose header reads "Sent by <viewer name> via email" (FR-018).
3. Remove the viewer's access, then send again. Expect no page and a `No access` log entry (FR-019).

## Scenario 4: Append to an existing page (User Story 4)

1. Create a page in a different collection the sender can view but cannot edit.
2. Send to `<address>+<page-urlId>` and then to `<address>+<full-slug>`. Expect a new dated section at the bottom of the page and no change to existing content (FR-014).
3. Send to `<address>+<page-the-sender-cannot-view>`. Expect a new page in the address's collection, and the confirmation must not reveal which case happened (FR-013).

## Scenario 5: Signed provider webhook, locally

Use a fixture payload and sign it with the test key. For Mailgun, compute `HMAC-SHA256(MAILGUN_SIGNING_KEY, timestamp + token)` and post the form with `signature.timestamp`, `signature.token` and `signature.signature`, plus a `message-url` pointing at a local fixture served by the test harness. Expect:

- A valid signature: `200`, a task is enqueued, the message is processed once.
- The same request again: `200`, no second page (FR-031, replay protection).
- A wrong signature or stale timestamp: `401`, nothing enqueued (FR-033).

Details of the request and response shapes are in [contracts/inbound-provider-webhook.md](./contracts/inbound-provider-webhook.md).

## Scenario 6: Reply from a mail client (User Story 5)

1. Trigger a comment notification for a thread. Check that its `Message-ID` and `References` match the pre-feature values (FR-026), and that it has `Reply-To` set to the `reply.<thread>.<sig>` address.
2. Reply from the commenter's account email with the text "Yes, approved", a quoted block and a signature. Expect one comment containing only "Yes, approved" in the thread, authored by that user, and subscribers notified (SC-009).
3. Reply to a resolved thread. Expect the thread reopened and the comment added (FR-025).
4. Reply from a non-user address. Expect no comment and no confirmation (spec Assumptions, "Reply from non-users").
5. Reply with only quoted text. Expect `Failed` with "Empty reply" (FR-027).

## Scenario 7: Workspace and operator controls (User Story 7)

1. With `INBOUND_EMAIL_PROVIDER` unset, confirm the collection menu has no email option and the reply address is absent from notifications.
2. As a workspace admin, open Settings → Features and turn "Email to Outline" off. Send mail to an address: expect no filing and no reply addresses in new notifications (FR-038).
3. Turn it back on. Expect filing to resume.

## Scenario 8: Original message and deletion

1. From a filed page's menu, open "View original message". Expect the raw message to download for a page reader (FR-009).
2. Open the same URL as a user with no read access to the page. Expect `404` (no existence disclosure).
3. Delete the page to trash: the original is still available on restore. Permanently delete it: the original is removed (FR-041, research.md Deletion).

## Expected outcomes checklist

- [ ] Feature invisible when unconfigured (FR-040)
- [ ] One active address per collection; regenerate and turn-off stop filing (FR-001 to FR-003)
- [ ] Page title, body, tables, lists, links, attachments, images preserved (FR-004 to FR-008)
- [ ] Viewer mail filed on the owner's behalf with the "Sent by" header (FR-018)
- [ ] Append works without edit permission and never changes existing content (FR-014)
- [ ] Reply posted as the sender with quotes and signatures removed (FR-024, SC-009)
- [ ] Notification threading headers unchanged (FR-026)
- [ ] Delivery log: manager only, 30-day window, outcomes and mail checks shown (FR-028 to FR-030)
- [ ] Duplicate deliveries create nothing new (FR-031)
- [ ] Unauthenticated or stale provider calls rejected (FR-033)
