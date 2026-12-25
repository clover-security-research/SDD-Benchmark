# Quickstart: Email to Outline Validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

This guide proves the feature works end to end on a local development instance. It does not repeat implementation detail; see the contracts and data model for shapes and rules.

## Prerequisites

- Node.js in the range given in `package.json` `engines`, and Yarn.
- PostgreSQL and Redis running locally (see the repository's development setup).
- Dependencies installed: `yarn install`.
- Migrations applied: `yarn db:migrate`.
- A workspace admin account and at least one manager, one member and one viewer account in the same workspace, with matching email addresses.

## Environment

Set these in the local `.env` (values are examples; keep real provider keys out of the repository):

| Variable | Example | Purpose |
|---|---|---|
| `INBOUND_EMAIL_PROVIDER` | `mailgun` | Enables the feature. Unset means unavailable (FR-031). |
| `INBOUND_EMAIL_DOMAIN` | `mail.localtest.me` | Inbound domain used in addresses and reply addresses. |
| `INBOUND_EMAIL_MAILGUN_SIGNING_KEY` | a test value | Used to sign local test requests. |
| `INBOUND_EMAIL_MAILGUN_API_KEY` | a test value | Only for the stored-message fetch path. |
| `INBOUND_EMAIL_MAX_MESSAGE_BYTES` | `26214400` | Default 25 MiB. |
| `INBOUND_EMAIL_TEAM_ALLOWLIST` | empty | Empty means all workspaces. |

Start the app with `yarn dev` (API, collaboration and worker services).

## Scenario 1: Feature shown as unavailable (US5 AC1)

1. Unset `INBOUND_EMAIL_PROVIDER` and restart.
2. As a manager, open a collection's email settings.
3. **Expected**: the feature is shown as unavailable and no address can be created. `collectionEmailAddresses.create` returns `422`.

## Scenario 2: Turn on and copy an address (US1 AC1, SC-003)

1. Restore the environment and restart.
2. As a manager, open the collection and turn email on.
3. **Expected**: one address of the form `<collection-slug>-<10 characters>@mail.localtest.me` with a copy action. A member opening the same collection sees the address but no regenerate or turn-off controls (US1 AC8).

## Scenario 3: New page from a manager's email (US1 AC2 to AC5)

Send a signed Mailgun-style request (see the signed request example below) to the collection address with:
- Subject `Vendor notice 2027`.
- An HTML body with a table, a list and a link.
- One attachment under the workspace limit.
- One linked remote image on a reachable host.

**Expected**:
- A published page with that title appears at the top level of the collection within 30 seconds.
- The page content keeps the table and list.
- The attachment appears as a file block at the end of the page, and the linked image is copied (the link now points at an attachment redirect).
- The header reads "Sent by <manager> via email".
- The sender receives a confirmation with the page title and a link.
- The delivery log (Scenario 7) shows `Filed` with mail checks.

## Scenario 4: Viewer's email filed on the owner's behalf (US2)

1. As a viewer of the same collection, send a signed request from the viewer's address.
2. **Expected**: a page is created with the manager (address owner) as creator, and the header reads "Sent by <viewer> via email".
3. Remove the owner's manage ability, then repeat. **Expected**: the page is filed under a current manager or admin, and the log records the account used (US2 AC3).

## Scenario 5: Append to a running log (US4)

1. Create a page `Vendor notices log` in another collection. Copy its URL identifier (the 10-character suffix of its link).
2. Send a signed request to `<collection-slug>-<token>+<identifier>@mail.localtest.me`.
3. **Expected**: a section with date and subject heading and the converted body is appended to the bottom. Existing content is unchanged. The confirmation links to the page and quotes the paragraph above the new section.
4. Repeat using the page's full slug instead of the identifier. **Expected**: identical result.
5. Send as a reader who cannot edit the page. **Expected**: the append succeeds (FR-014).
6. Send as a user who cannot read the page, or use an identifier that matches nothing. **Expected**: filed as a new page in the collection with the same confirmation, and no existence leak (FR-015).

## Scenario 6: Regenerate and turn off (US1 AC6, AC7)

1. Regenerate the address. **Expected**: the old address is dropped at once (outcome `Address turned off`), and the new address is shown to all readers.
2. Turn email off. **Expected**: mail to the address is dropped, and the address is no longer shown.

## Scenario 7: Delivery log (US6)

1. Send one valid message, one from an unknown address and one to a turned-off address.
2. As a manager, open the delivery log. **Expected**: three entries with correct outcomes (`Filed`, `Unknown sender`, `Address turned off`), times, senders, subjects, mail checks and page links where applicable.
3. As a viewer, request `inboundMessages.list`. **Expected**: `403`.
4. As an admin, turn the feature off for the workspace. **Expected**: new mail is dropped and reply addresses are no longer added to notifications (FR-035).

## Scenario 8: Reply to a comment notification (US3)

1. As user A, comment on a document. User B is subscribed and receives a notification.
2. Inspect B's notification email. **Expected**: `Reply-To` is a 64-character hexadecimal local part at the inbound domain, and `Message-ID` and `References` are unchanged.
3. Send a signed request from B's address to that reply address, with a one-line answer and a quoted block.
4. **Expected**: a comment by B appears in the thread with only the new line. A is notified as usual.
5. Resolve the thread, then send another reply. **Expected**: the thread reopens and the reply is added.
6. Send a reply that contains only quoted text. **Expected**: no comment, outcome `Dropped` with reason "Empty reply".

## Scenario 9: Webhook security and idempotency (US5 AC4, FR-038)

1. Send a request with a wrong signature. **Expected**: `401`, no `inbound_messages` row, no task scheduled.
2. Send a request with a timestamp older than 24 hours. **Expected**: `401`.
3. Send the same signed request twice with the same message id. **Expected**: one page; the second delivery is logged as `Duplicate`.

## Signed request example (local Mailgun-style test)

Compute the signature with a short Node script stored outside the repository, then post the form. Use `--form-string` for every value.

```bash
# signature = HMAC-SHA256 hex of (timestamp + token) with the signing key
curl --silent --show-error --request POST \
  --url "http://localhost:3000/api/inboundEmail.mailgun" \
  --form-string "timestamp=$TS" \
  --form-string "token=$TOKEN" \
  --form-string "signature=$SIG" \
  --form-string "recipient=$RECIPIENT" \
  --form-string "sender=pat@example.com" \
  --form-string "from=Pat Example <pat@example.com>" \
  --form-string "subject=Vendor notice 2027" \
  --form-string "Message-Id=<test-1@example.com>" \
  --form-string "body-mime=$RAW_MIME"
```

Expected status is `200`. Check the processing result in the delivery log, or query `inbound_messages` in the local database.

## Automated checks

Run the focused test files while developing:

```bash
yarn test server/inbound
yarn test server/commands/inboundEmail
yarn test server/routes/api/inboundEmail
yarn test server/routes/api/collectionEmailAddresses
yarn test server/routes/api/attachments
yarn test server/emails/templates/NotificationEmails.test.ts
yarn test app/components/DocumentMeta
```

Before committing, run `yarn lint:changed`, `yarn format:check` and `yarn tsc`.

## Done when

- Scenarios 1 to 9 match their expected results.
- No scenario exposes a collection, page, attachment, image or original message to a user who could not read that collection before (SC-005). Scenario 5 steps 5 and 6, and Scenario 7 step 3, are the critical checks.
- The security review items in `spec.md` (sender forgery, owner-based append authorisation, original-message privacy) are recorded for the design review.
