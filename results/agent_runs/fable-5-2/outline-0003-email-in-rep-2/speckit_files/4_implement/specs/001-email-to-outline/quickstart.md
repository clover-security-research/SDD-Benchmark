# Quickstart: Validating Email to Outline

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

How to run and prove the feature end to end once it is implemented. Interface details are in [contracts/](./contracts/); entities and states are in [data-model.md](./data-model.md). This is a validation guide, not an implementation guide.

## Prerequisites

- Node, Yarn, PostgreSQL and Redis as for normal Outline development (`docker-compose.yml`, `.env.development`).
- Outbound email working locally. In development the mailer falls back to a test service and logs a preview URL for every email.
- Dependencies installed and migrations applied:

```bash
yarn install
yarn db:migrate
```

## 1. Automated checks

Run the specific files for the area being validated (preferred over whole suites):

```bash
# Endpoint authentication, replay and source binding
yarn test server/routes/api/inboundEmail/ses.test.ts
yarn test server/routes/api/inboundEmail/mailgun.test.ts

# Processing: matching, verification, hold, permissions, filing, append, reply, idempotency
yarn test server/queues/tasks/ProcessInboundEmailTask.test.ts
yarn test server/commands/inboundEmailFiler.test.ts
yarn test server/commands/inboundEmailReplier.test.ts

# Address management, delivery log, confirmation
yarn test server/routes/api/collectionEmailAddresses/collectionEmailAddresses.test.ts
yarn test server/routes/api/inboundEmails/inboundEmails.test.ts

# Attachment privacy and policies
yarn test server/routes/api/attachments/attachments.test.ts
yarn test server/policies/collection.test.ts

# Notification reply addresses and new templates
yarn test server/emails/templates/NotificationEmails.test.ts

# Static checks
yarn tsc
yarn lint
yarn format:check
```

Expected: all pass. Server test files that mock modules start with `// @vitest-isolate true`.

## 2. Local end-to-end without a real provider

Tests and local runs use fixtures, not live providers.

1. Enable the feature for development in `.env.development` with the Mailgun provider and throwaway keys (see [contracts/configuration.md](./contracts/configuration.md)), then start the app:

   ```bash
   yarn dev:watch
   ```

2. Confirm startup logs no "inbound email is not fully configured" warning. Remove one required variable and restart: the warning names it, and the email controls disappear (FR-048).
3. As a collection manager, open the collection menu → **Email to collection…**, switch it on and copy the address (US2).
4. Post a signed fixture notification to the local endpoint. The fixture script signs with the configured key and serves the `.eml` from a host listed in `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS`:

   ```bash
   node build/server/scripts/inbound-email-fixture.js --to "<address>" --from "<your user email>" --eml server/test/fixtures/inbound/html-with-attachment.eml
   ```

   The script is a development aid added with the feature (`server/scripts/inbound-email-fixture.ts`, compiled with the server build). It refuses to run when `NODE_ENV` is `production`.

5. Expected (US1): a published page at the top of the collection titled with the subject; "Sent by <you> via email"; the PDF as a file block; images rendered; **View original message** in the page menu; a confirmation email in the log preview. Because the fixture carries no aligned DKIM signature, the delivery log first shows "Awaiting confirmation" and a confirmation request is sent (US4). Open its link, press the button, and the page appears.

## 3. Scenario checklist

| # | Do | Expect | Covers |
|---|---|---|---|
| 1 | Send the same fixture twice. | One page. Second delivery has no effect. | FR-041, FR-042, SC-011 |
| 2 | Send with a `From` that matches no user. | Nothing filed, no email, log shows "Unknown sender". | FR-019 |
| 3 | Send from a user who cannot see the collection. | Nothing filed, no email, "Not permitted". | FR-025, SC-009 |
| 4 | Send from a viewer of the collection. | Page created by the address owner, shows "Sent by <viewer> via email". | FR-027 |
| 5 | Send with an aligned DKIM fixture (test key served by the DNS stub). | Filed immediately, no confirmation request. | FR-020 |
| 6 | Open a confirmation link with `curl` (GET) only. | Message still "Awaiting confirmation". | FR-022 |
| 7 | Send 7 unverified messages as one user. | 5 confirmation requests; the rest wait for the digest. | FR-023 |
| 8 | Send to `<address>+<urlId>` for a page in the collection. | Section appended under a date-and-subject heading; earlier content unchanged; confirmation quotes the paragraph above. | FR-014, FR-018 |
| 9 | Send to `<address>+<urlId>` for (a) a page you cannot read, (b) a non-existent id. | Both filed as new pages; the two confirmation emails are identical apart from the new page's link. | FR-017, SC-009 |
| 10 | Regenerate the address; send to the old one. | Dropped, "Address turned off". | FR-003 |
| 11 | Reply fixture to a `reply+<token>` address from a commenter. | Reply appears in the thread without quoted text; subscribers notified. | FR-029 – FR-032 |
| 12 | Reply fixture with one character of the token changed. | Nothing posted, nothing logged for any collection. | FR-030 |
| 13 | Reply to a resolved thread. | Thread reopened with the reply. | FR-033 |
| 14 | As a member who cannot read the page, request an email-derived attachment by `attachments.redirect?id=…`; repeat signed out. | Both refused. | FR-011, SC-009 |
| 15 | Email with an image linked on `http://169.254.169.254/…` and one on a public host. | Public image copied; the other stays a link; page filed. | FR-009, FR-010 |
| 16 | Fixture with `Auto-Submitted: auto-replied`. | Not filed, no email of any kind. | FR-044 |
| 17 | As a non-manager, call `inboundEmails.list`. | Refused. | FR-045 |
| 18 | Admin switches **Settings → Features → Email to Outline** off; send again; trigger a comment notification. | Message dropped; notification has no reply address. Switch on: the same address works. | FR-050 |

## 4. Endpoint security checks

Using the fixture script's `--tamper` modes (each must be refused with nothing stored, queued or requested; verify with the database, the queue and the stub servers' access logs):

| Mode | Expect |
|---|---|
| Unsigned / wrong signature | 401 |
| SES: certificate URL on a non-Amazon host | 403, stub receives no request |
| SES: valid signature from an undeclared account | 403 |
| SES: subscription confirmation with a non-Amazon `SubscribeURL` | Not visited |
| SES: S3 action naming the file-storage bucket or another bucket | Failed, object not read |
| Mailgun: `message-url` on an undeclared host | 403, API key not sent |
| Timestamp older than the window | 401 |
| Replay of an accepted notification | No effect |
| Endpoint of the provider that is not configured | 404 |

## 5. Real provider smoke test (staging)

Follow the setup guide in [contracts/configuration.md](./contracts/configuration.md) for each provider with a stopwatch. Expected: under ten minutes from first environment variable to a filed test email, with no manual subscription approval for SES (SC-005). Then move the SNS topic to another region with only the account id declared and confirm mail still flows (US7-6).

## 6. Retention

```bash
yarn test server/queues/tasks/CleanupInboundEmailsTask.test.ts
```

Expected: holds older than 7 days become "Not confirmed" and their stored message is deleted; rows older than 30 days are removed (FR-022, FR-046).
