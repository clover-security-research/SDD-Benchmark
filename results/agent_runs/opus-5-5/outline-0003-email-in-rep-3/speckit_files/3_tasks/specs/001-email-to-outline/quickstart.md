# Quickstart: Validating Email to Outline

**Feature**: `001-email-to-outline` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end. It references the contracts instead of repeating them: [rpc-api.md](./contracts/rpc-api.md), [provider-webhooks.md](./contracts/provider-webhooks.md), [processing.md](./contracts/processing.md), [configuration.md](./contracts/configuration.md), [ui.md](./contracts/ui.md), and [data-model.md](./data-model.md).

## Prerequisites

- Node and Yarn versions from `package.json`, Docker for Postgres/Redis (as for normal development).
- `yarn install` (adds `mailauth` and `email-reply-parser`).
- `yarn db:migrate` (creates `collection_email_addresses`, `inbound_emails`).
- `.env` with SMTP configured (or development mailer) and the inbound settings from [configuration.md](./contracts/configuration.md).

## 1. Automated checks (fast feedback)

Run the collocated test files (preferred over whole suites):

```bash
yarn test server/models/CollectionEmailAddress.test.ts
yarn test server/models/InboundEmail.test.ts
yarn test server/policies/collectionEmailAddress.test.ts
yarn test server/routes/api/emailAddresses/emailAddresses.test.ts
yarn test server/routes/api/inboundEmails/inboundEmails.test.ts
yarn test server/commands/commentReplier.test.ts
yarn test plugins/inbound-email/server/api/inboundEmail.test.ts
yarn test plugins/inbound-email/server/utils/SnsVerifier.test.ts
yarn test plugins/inbound-email/server/utils/MailgunVerifier.test.ts
yarn test plugins/inbound-email/server/utils/MailChecks.test.ts
yarn test plugins/inbound-email/server/utils/ReplyParser.test.ts
yarn test plugins/inbound-email/server/tasks/ProcessInboundEmailTask.test.ts
yarn test plugins/inbound-email/server/tasks/CleanupInboundEmailsTask.test.ts
yarn test server/emails/templates/NotificationEmails.test.ts
yarn tsc && yarn lint
```

**Expected**: all pass. The task tests must cover every row of the decision tables in [processing.md](./contracts/processing.md).

## 2. Local end-to-end with Mailgun-style webhook (no external provider)

Configure a fake Mailgun storage host served locally:

```bash
INBOUND_EMAIL_PROVIDER=mailgun
INBOUND_EMAIL_DOMAIN=in.outline.test
MAILGUN_WEBHOOK_SIGNING_KEY=test-signing-key
MAILGUN_API_KEY=unused-in-local
INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS=localhost:4010|local-key
ALLOWED_PRIVATE_IP_ADDRESSES=127.0.0.1
```

1. `yarn dev`. Sign in as a manager; open a collection → **⋯ → Email to collection** → switch on. **Expect** an address `<slug>-<10 chars>@in.outline.test` with a copy button ([ui.md](./contracts/ui.md)).
2. Serve a `.eml` file (HTML with table, list, link, `cid:` image and PDF attachment, signed with DKIM for a test domain, or use the test DNS stub) on `https://localhost:4010/messages/1`.
3. POST a signed notification to `/api/inboundEmail.mailgun` (signature = HMAC-SHA256 of `timestamp+token` with the signing key; fields per [provider-webhooks.md](./contracts/provider-webhooks.md)).
4. **Expect** `200`, then within seconds a published page at the top level of the collection with the subject as title, table/list/link/image kept, the PDF as a file block, header "Sent by … via email", **View original message** opening the `.eml` via a signed URL, and a confirmation in the dev mailer log addressed to the user's account email.
5. Re-POST the same body: **expect** `406` (replayed token). POST with a new token and same `Message-Id`: **expect** no second page (`inbound_emails` has one row for the dedupe key).
6. Change `message-url` to `https://169.254.169.254/latest`: **expect** `200` and a Failed `storage_not_allowed` log entry; nothing fetched.

## 3. Sender checks and authorization

Using the same harness, verify (each yields exactly one **Recent messages** entry):

| Scenario | Expected outcome |
|---|---|
| `From` not a workspace user | Unknown sender; no email sent |
| `From` is a member, DKIM fails, no relay | Sender not verified; notice to the member's account email |
| Member's mail via a domain in `INBOUND_EMAIL_TRUSTED_RELAYS`, account domain allowed | Filed |
| Viewer sends | Filed as address owner with "Sent by <viewer> via email" |
| Owner demoted, viewer sends | Not allowed; dialog shows "needs a new owner" |
| Regenerated / turned-off address | Address turned off |
| Workspace toggle off | Address turned off; notifications lack reply address |
| HTML with `<script>`, `onclick`, `javascript:` link, form | Page contains none of them |
| Linked image at `http://127.0.0.1:…` not in the allow-list | Not fetched; link left in page |

## 4. Append to page

Send to `<slug>-<token>+<urlId>@in.outline.test` and to `+<full-slug>`. **Expect** a new section at the bottom (heading with date and subject), earlier content unchanged (compare the document's ProseMirror JSON before/after), and a confirmation quoting the paragraph above. Use a page in another collection or a non-existent id: **expect** a new page instead and a confirmation that does not mention the requested page.

## 5. Reply by email

1. Have user A comment on a document user B follows. Inspect the notification in the dev mailer: `Reply-To: reply+<58 chars>@in.outline.test`, `Message-ID`/`References` unchanged.
2. Post a Mailgun notification for a message from B to that reply address with quoted text and a signature. **Expect** a reply from B in the thread containing only the new text; thread notifications sent; a resolved thread becomes unresolved.
3. Flip one hex character in the token: **expect** no comment.

## 6. SES path

```bash
INBOUND_EMAIL_PROVIDER=ses
INBOUND_EMAIL_SES_ALLOWED_TOPICS=000000000000:outline-inbound
INBOUND_EMAIL_SES_S3_LOCATIONS=inbound-mail/incoming/
INBOUND_EMAIL_SES_S3_REGION=us-east-1
INBOUND_EMAIL_SES_S3_ENDPOINT=http://localhost:4566
INBOUND_EMAIL_SES_SNS_ENDPOINT=http://localhost:4566
```

With LocalStack (SNS + S3): subscribe the HTTPS endpoint, **expect** automatic confirmation. Upload a `.eml` to `inbound-mail/incoming/abc` and publish an SES `Received` notification referencing it: **expect** a page. Publish one from a topic not in the list, or referencing bucket `outline-uploads`: **expect** `403` / Failed `storage_not_allowed` respectively, with no S3 read (check LocalStack logs).

## 7. Retention

Set an `inbound_emails.createdAt` to 31 days ago and run `CleanupInboundEmailsTask` (`yarn test plugins/inbound-email/server/tasks/CleanupInboundEmailsTask.test.ts` or trigger via `/api/cron.daily`). **Expect** the row removed and the page intact.

## 8. Real app verification (optional)

Use the `verify-outline` skill to launch an isolated instance and capture screenshots of the collection dialog, Overview footer, page header and Recent messages table.
