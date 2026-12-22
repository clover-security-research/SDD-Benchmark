# Quickstart & Validation: Email to Outline

**Feature**: `001-email-to-outline` | Contracts: [contracts/](./contracts/) | Data model: [data-model.md](./data-model.md)

This guide proves the feature end to end. It does not contain implementation code.

## Prerequisites

- Local Outline development setup (Node per `package.json` `engines`, Postgres, Redis) with `yarn install` and `yarn db:migrate` run on this branch.
- A test workspace with: collection **Operations**; users Marco (collection Manage), Dana (Can edit), Teo (Viewer), Gina (guest with view access), Ivan (invited, never signed in), Sam (suspended), and an outsider address `x@outsider.test`.
- Fixtures in `server/test/fixtures/inbound-email/`: `html-with-images.eml` (HTML, `cid:` image, linked image, PDF), `text-only.eml`, `reply-quoted.eml`, `auto-reply.eml`, `dsn.eml`, `many-attachments.eml` (51 parts).

## 1. Automated checks (primary validation)

```bash
yarn test server/models/helpers/InboundEmailHelper.test.ts      # tokens, slug part, thread token, alignment
yarn test server/utils/InboundMessageReader.test.ts             # streaming size/attachment limits
yarn test server/commands/inboundMessageProcessor.test.ts       # outcome table (filed/appended/replied/dropped/failed)
yarn test server/queues/tasks/ProcessInboundMessageTask.test.ts # retries, idempotency, confirmation path
yarn test server/queues/tasks/CleanupInboundMessagesTask.test.ts
yarn test server/routes/api/collectionEmailAddresses/collectionEmailAddresses.test.ts
yarn test server/routes/api/inboundMessages/inboundMessages.test.ts
yarn test server/routes/api/documents/documents.test.ts          # email_sources / email_original
yarn test server/routes/api/attachments/attachments.test.ts      # rfc822 guard
yarn test server/emails/templates/NotificationEmails.test.ts     # Reply-To + unchanged Message-ID/References
yarn test plugins/inbound-email/server/providers/SNSVerifier.test.ts
yarn test plugins/inbound-email/server/providers/MailgunVerifier.test.ts
yarn test plugins/inbound-email/server/api/inboundEmail.test.ts
yarn tsc && yarn lint
```

Expected: all pass. Together they must cover each acceptance scenario in `spec.md` and the persona access table (SC-006, SC-007, SC-008).

## 2. Manual end-to-end with a simulated provider (no real mail account)

Configure `.env`:

```bash
INBOUND_EMAIL_PROVIDER=mailgun
INBOUND_EMAIL_DOMAIN=in.outline.test
INBOUND_EMAIL_MAILGUN_WEBHOOK_SIGNING_KEY=test-signing-key
INBOUND_EMAIL_MAILGUN_API_KEY=test-api-key
```

Start with `yarn dev:watch`. Post a signed webhook with `body-mime` set to a fixture (compute `signature = HMAC-SHA256(signing key, timestamp + token)`; use a fresh `token` each time):

```bash
curl -s -X POST http://localhost:3000/api/inboundEmail.mailgun.webhooks \
  --form-string "timestamp=$TS" --form-string "token=$TOKEN" --form-string "signature=$SIG" \
  --form-string "recipient=$ADDRESS" --form-string "sender=dana@example.com" \
  --form-string "X-Mailgun-Spf=Pass" --form-string "X-Mailgun-Dkim-Check-Result=Pass" \
  --form "body-mime=<server/test/fixtures/inbound-email/html-with-images.eml"
```

| # | Scenario | Steps | Expected |
|---|---|---|---|
| 1 | Turn on (Story 2) | As Marco: Operations ⋯ → Email to collection… → Turn on email | Address `operations-<10 chars>@in.outline.test`; event `collections.email_enabled` |
| 2 | Visibility | As Teo and Gina: collection menu and Overview | Copy email address + footer visible; no Regenerate/Turn off/Recent messages. As a user without access: `collectionEmailAddresses.info` → 404 |
| 3 | File a page (Story 1) | Post fixture from Dana's address with SPF/DKIM pass aligned | Published top-level page, title = subject, tables/links kept, both images stored as attachments, PDF file block, "Sent by Dana Ruiz via email", View original message downloads `original.eml`; confirmation email in the dev mail log |
| 4 | Original access | Request `documents.email_original` as a user who cannot read the page, and `attachments.redirect` with the `.eml` attachment id as any member | 404 for both |
| 5 | Unauthenticated sender (FR-024) | Post with `X-Mailgun-Spf=Fail`, no DKIM | Status Awaiting sender confirmation; confirmation email to Dana's account address; open link while signed in as Dana → Add to Outline → page created. Re-open the link → "expired or already used". Open as Marco → not available |
| 6 | Viewer (Story 5) | Post as Teo | Page created by Marco (owner), "Sent by Teo via email"; log shows sender Teo, actor Marco. Remove Marco's Manage permission, repeat → Failed / "Address owner no longer has access" |
| 7 | Unknown / no access | Post from outsider, Ivan, Sam, and a user without collection access | Unknown sender ×3, No access ×1; no emails sent |
| 8 | Append (Story 4) | Dana posts to `<address>+<urlId>` of a page she can edit, then `+<full slug>` | Section with date + subject at the end; earlier content unchanged; confirmation quotes the paragraph above. Repeat with a page she cannot edit and a nonexistent id → filed as new page, identical confirmation wording |
| 9 | Regenerate / turn off | Regenerate, post to old and new; turn off, post to last | Old → Address turned off; new → Filed; after turn off → Address turned off; footer gone |
| 10 | Workspace switch | Admin turns off Settings → General → Features → Email to Outline | Collection menus show no email items; posts → Address turned off; comment emails have no `reply+` Reply-To |
| 11 | Reply by email (Story 3) | Create a comment mentioning Leila; inspect the dev mail Reply-To; post `reply-quoted.eml` to that address from Leila | Reply in thread authored by Leila without quote/signature; subscribers notified; resolved thread reopened when Leila can edit (stays resolved but reply added when she can only comment); empty reply → dropped "Empty reply" |
| 12 | Loops & limits | Post `auto-reply.eml`, `dsn.eml`, `many-attachments.eml`, a 26 MB message | Dropped without reply ×2; Failed (too many attachments / too large) with explanation email to the matched sender |
| 13 | Idempotency | Post the same fixture twice with different tokens and same `Message-Id`; then from a different sender with the same `Message-Id` | One page for the first pair; the second sender's message is filed separately |
| 14 | Replay & forgery (SC-008) | Re-send an earlier request (same token); send with a bad signature; send with a timestamp 25 h old; send `message-url=https://169.254.169.254/…` | All `406`; nothing stored or fetched |
| 15 | Delivery log (Story 6) | As Marco open Recent messages | All rows above with outcome, checks and links; as Dana `inboundMessages.list` → 403/404 |

## 3. SES path (LocalStack)

Set `INBOUND_EMAIL_PROVIDER=ses`, `INBOUND_EMAIL_SES_TOPIC_ARNS=arn:aws:sns:us-east-1:000000000000:outline-inbound`, `INBOUND_EMAIL_SES_BUCKET=outline-inbound`, `INBOUND_EMAIL_SNS_TEST_ENDPOINT=http://localhost:4566`. Subscribe `https://<tunnel>/api/inboundEmail.ses.webhooks` to the topic.

Expected: subscription confirmed automatically; a published receipt notification with inline `content` and one with an S3 action in the allowed bucket create pages; a notification from another topic, another bucket, or with `SigningCertURL` on a non-SNS host is rejected with 400 and nothing is fetched. With `INBOUND_EMAIL_SNS_TEST_ENDPOINT` unset, the LocalStack certificate URL is rejected.

## 4. Unconfigured install (Story 7, scenario 1)

Unset `INBOUND_EMAIL_PROVIDER` and restart. Expected: no email items in any collection menu, no Features switch, comment emails use the previous Reply-To, and both webhook routes return 404.

## 5. Retention

Run `CleanupInboundMessagesTask` with the clock advanced 8 and 31 days (covered in its test). Expected: held messages become dropped "not confirmed" after 7 days; log rows and held raw copies are gone after 30 days; page `.eml` attachments remain.
