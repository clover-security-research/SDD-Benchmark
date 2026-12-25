# Quickstart: Validate Email to Outline

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide shows how to run the feature locally and prove each capability works. It does not repeat the implementation. For request and response shapes, see the contracts. For entities and states, see the data model.

## Prerequisites

- Repository checkout on branch `001-inbound-email`.
- Node.js and Yarn as declared in `package.json`. Use `yarn` for all dependency commands.
- Local PostgreSQL and Redis, as used by `docker-compose.yml`.
- A local `.env` with `SECRET_KEY` set to 64 hex characters (`openssl rand -hex 32`).

## Environment for local testing

Set these in `.env` (names follow research R1, R7, R8 and R14):

| Variable | Purpose | Local value |
|----------|---------|-------------|
| `INBOUND_EMAIL_PROVIDER` | `mailgun` or `ses`; unset keeps the feature off (FR-041) | `mailgun` |
| `INBOUND_EMAIL_DOMAIN` | Domain used in addresses and reply headers | `mail.localtest.me` |
| `INBOUND_EMAIL_MAILGUN_SIGNING_KEY` | HMAC key for Mailgun signatures | any test value |
| `INBOUND_EMAIL_MAX_MESSAGE_SIZE` | Raw message limit in bytes (default 40 MiB) | leave default |
| `INBOUND_EMAIL_ROLLOUT_TEAM_IDS` | Cloud-only allowlist; not needed for self-hosted local runs | leave unset |

Keep `ALLOWED_PRIVATE_IP_ADDRESSES` unset to validate the cloud default for linked images, or set it to the fixture host to test private-network copying (FR-013).

## Setup

```bash
yarn install
yarn db:migrate
yarn dev
```

Then open the app, sign in as a workspace admin, and create a collection for the scenarios below.

## Scenario 1: Turn on email for a collection (User Story 1)

1. As a collection manager, open the collection Overview. The address panel appears only when the feature is available (FR-041).
2. Choose to turn email on. Confirm exactly one address appears with a copy action and an explanation that anyone who can see the collection may send to it.
3. Regenerate. Confirm the address changes. Confirm the old address is no longer active in the database (`collection_inbound_addresses` has one row with `active = true`, and the previous row has `retiredAt` set).
4. Sign in as a viewer of the same collection. Confirm the address is visible and copyable, and the manage actions are absent.
5. Turn email off as a manager. Confirm the address is no longer shown as active.

Expected: matches acceptance scenarios 1 to 5 of User Story 1. Contracts: `inboundEmailAddresses.*`.

## Scenario 2: Forward mail into a collection as a new page (User Story 2)

1. With email on, sign in as a workspace member whose account email is `dana@example.com`.
2. Post a signed Mailgun notification to `POST /api/inboundEmails.mailgun.webhooks` with a `recipient` of the collection address, `sender` and `from` of Dana's address, a subject of `Fwd: Price change for nitrile gloves`, and a `body-mime` containing an HTML body with a table, a PDF attachment, an inline image and a linked image.

   The signature is computed as described in [contracts/inbound-provider-webhooks.md](./contracts/inbound-provider-webhooks.md). A small local script that builds the multipart body and the HMAC is sufficient. Keep it outside the repository's source tree and run it with `node`.

3. Within 30 seconds, confirm a published page at the top level of the collection with that exact title, attributed to Dana.
4. Confirm the table is preserved, the PDF is listed at the end of the page, both images display, and the linked image is copied into Outline (its `src` now points to an Outline attachment).
5. Open the page menu and choose the original message view. Confirm it works for a user who can read the page and returns `403` or `404` for a user who cannot.
6. Confirm Dana receives the confirmation email with the page title and link.

Expected: matches acceptance scenarios 1 to 7 of User Story 2.

## Scenario 3: Replies from the mail client (User Story 3)

1. As a member, trigger a comment notification (another user comments on a document the member follows).
2. Inspect the notification's headers. Confirm `Reply-To` is the `reply.<token>@<domain>` address, and `Message-ID` and `References` match the pre-feature values.
3. Post a signed reply from the member's account email containing a short answer, a quoted previous message (`>` lines) and a signature after `-- `.
4. Confirm one new comment appears in the thread with only the reply text, attributed to the member.
5. Repeat from an address matching no user. Confirm nothing is posted and the log shows `Unknown sender`.
6. Resolve the thread and reply. Confirm the thread reopens and the comment is added.

Expected: matches acceptance scenarios 1 to 6 of User Story 3.

## Scenario 4: Append to an existing page (User Story 4)

1. Note the 10-character URL id at the end of a read-only page in another collection.
2. Send a signed message to `<collection-address>+<id>`.
3. Confirm the page's existing content is unchanged and a new section with date and subject heading is appended at the bottom.
4. Send the same message using the page's full slug and confirm it is appended to the same page.
5. Send to `<address>+<unknown id>`. Confirm the message is filed as a new page in the address's collection (FR-019).

Expected: matches acceptance scenarios 1 to 4 of User Story 4.

## Scenario 5: Viewer-sent mail (User Story 5)

1. As a viewer of the collection, send a signed message to its address.
2. Confirm the page is created with the address owner as creator and the header reads "Sent by <viewer name> via email".
3. Deactivate the address owner and repeat. Confirm the message is not filed and the log records `Address turned off` with a reason.

## Scenario 6: Delivery log (User Story 6)

1. As a manager, open the collection's delivery log. Confirm entries from the last 30 days with time, sender, subject, outcome, mail checks and page link.
2. Send one message that files, one from an unknown sender, and one to a turned-off address. Confirm the outcomes `Filed`, `Unknown sender` and `Address turned off`.
3. Send a message with `dmarc` set to `fail` in its `Authentication-Results`. Confirm it is still filed and the log shows the failed check (SC-008).
4. Sign in as a viewer and request the log. Confirm access is denied.

## Scenario 7: Self-hosted setup (User Story 7)

1. Unset `INBOUND_EMAIL_PROVIDER`. Confirm the feature is not offered in the UI and both webhook endpoints return `404`.
2. Set the provider and domain, restart, and send a Mailgun or SNS subscription confirmation. Confirm the instance accepts inbound mail.
3. Send a notification with a bad signature. Confirm `401`, and that no row is created in `inbound_messages`.

## Automated checks

Run only the tests for the changed areas, per repository guidance:

```bash
yarn test server/utils/inboundEmail
yarn test server/commands/inboundEmailFiler.test.ts
yarn test server/commands/inboundEmailAppender.test.ts
yarn test server/commands/commentCreator.test.ts
yarn test server/queues/tasks/InboundEmailTask.test.ts
yarn test server/emails/templates/CommentCreatedEmail.test.ts
yarn test server/routes/api/inboundEmails/inboundEmails.test.ts
```

Idempotency (SC-009) must be covered by an integration test that delivers the same provider message twice concurrently and asserts exactly one page or comment.

Lint, format and types:

```bash
yarn lint
yarn format
yarn tsc
```

## End-to-end evidence

For browser-level proof of the collection address panel, the page header and the delivery log, use the repository's `verify-outline` workflow, which starts an isolated instance and records screenshots and traces.

## Done criteria

- Every scenario above passes.
- The automated checks pass.
- No email content or signing key appears in logs or error reports.
- `inbound_messages` has no rows for rejected (unauthenticated) notifications.
