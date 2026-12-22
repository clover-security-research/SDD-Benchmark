# Quickstart: Validating Email to Outline

This guide shows how to prove the feature works end to end. It doesn't describe the implementation. For details, see [data-model.md](./data-model.md), [contracts/](./contracts/) and [research.md](./research.md).

## Prerequisites

- A local development setup following the repository README: Postgres and Redis running, `yarn install`, and `yarn db:migrate` (which applies the three new migrations).
- A workspace with these users:
  - an admin
  - a collection manager, **Marco**
  - a member, **Dana**
  - a viewer, **Vic**
  - a guest
  - a user with no access to the test collection, **Nora**
- `.env` additions for the provider under test (see [contracts/configuration.md](./contracts/configuration.md)):

  ```bash
  INBOUND_EMAIL_PROVIDER=ses          # or mailgun
  INBOUND_EMAIL_DOMAIN=in.local.test
  INBOUND_EMAIL_SES_AWS_ACCOUNT_IDS=000000000000
  INBOUND_EMAIL_SES_TEST_SNS_HOST=localhost:4566   # LocalStack only
  ```

- Optional, for real-provider runs: a public HTTPS tunnel to the dev server, and an SES receipt rule or Mailgun route that points to `/api/inboundEmail.ses.webhooks` or `/api/inboundEmail.mailgun.webhooks`.

## 1. Automated checks (run first)

```bash
yarn test plugins/inbound-email/server            # intake, verification, pipeline, tasks
yarn test server/utils/EmailReplyParser.test.ts
yarn test server/converters/EmailConverter.test.ts
yarn test server/commands/documentAppender.test.ts
yarn test server/commands/commentCreator.test.ts
yarn test server/routes/api/documentEmailSources
yarn test server/emails/templates/NotificationEmails.test.ts
yarn tsc && yarn lint
```

The suites must cover each scenario below with fixtures. They use signed SNS envelopes produced with a test CA, Mailgun form posts signed with the test key, and `.eml` fixtures from Gmail, Outlook, Apple Mail and a mailing-list relay. Outbound fetches, S3 and mail are mocked in `__mocks__`.

## 2. Address management (Story 2)

1. As Marco, open the Operations collection, then **⋯ → Email to collection**, and turn it on.
   - **Expected**: The address `operations-<10 chars>@in.local.test` is shown with a copy button and the text "Anyone who can see this collection can send email here". An event `collection_email_addresses.create` exists.
2. As Dana, Vic and the guest (if the guest is a member), open the collection menu and the Overview tab.
   - **Expected**: **Copy email address** and the "Send email to this collection" footer are visible. **Email to collection** settings are not.
3. As Nora, call `collectionEmailAddresses.info` for Operations.
   - **Expected**: `404`.
4. As Dana, call `collectionEmailAddresses.regenerate`.
   - **Expected**: `403`.
5. As Marco, regenerate the address, then send to the old address.
   - **Expected**: Nothing is filed. The log shows "Address turned off".
6. Turn email off, then send to the last address.
   - **Expected**: Nothing is filed.

## 3. File a new page (Story 1)

Deliver the fixture `fixtures/forwarded-vendor-notice.eml`, which contains HTML, a table, a `cid:` image, a linked image on a public host, and a PDF. Send it from Dana's address with DMARC pass. Use either of these:

- **LocalStack**: publish an SES-shaped notification to an SNS topic that is subscribed to the dev endpoint.
- **Unit-level**: run `ProcessInboundEmailTask` with a signed fixture.

**Expected**

- A published, top-level page titled "Fwd: Price change for nitrile gloves" exists, created by Dana.
- The table, lists and links are present. Both images point to `/api/attachments.redirect?id=…`. The PDF is an attachment block at the end.
- `DocumentMeta` shows "Sent by Dana Ruiz via email". **View original message** downloads the `.eml` file.
- **View original message** returns `404` for Nora and `401` when signed out.
- Dana's mailbox, or the mocked mailer, receives exactly one confirmation with the title and link.
- Event `documents.create` has `authType = "email"`.

**Variants**

| Variant | Expected |
|---|---|
| Plain-text-only body | Paragraphs are preserved |
| Empty subject | Titled "Untitled" |
| Attachment over the upload limit | Skipped. A note on the page and the confirmation list it |
| Linked image on `http://169.254.169.254/…` or `http://10.0.0.5/…` | Not fetched. The link is kept. Adding `10.0.0.5` to `ALLOWED_PRIVATE_IP_ADDRESSES` makes it fetchable |
| Sent by Vic (viewer) | The page is created by Marco (owner) and shows "Sent by Vic … via email" |
| From Dana with DMARC fail (spoofed) | Created by Marco, shows "Sent by Dana … via email (unverified)". The confirmation goes to Dana's account address |
| From Nora, or an unknown or suspended address | Not filed. No mail is sent. The log shows "Unknown sender" |
| Same message delivered twice (replay the notification, or list the address in both To and Cc) | Exactly one page |
| Message with `Auto-Submitted: auto-replied` | Not filed. No confirmation |
| 31 messages to one address within a minute | The 31st is logged as Failed (rate limited) |
| Marco suspended, then Vic sends | Failed with reason "owner unavailable". The manager dialog prompts regeneration |

## 4. Append to a page (Story 4)

1. Create "Vendor notices 2027" in Operations and copy its URL id.
2. Send to `<address>+<urlId>` from Dana (verified, can edit).
   - **Expected**: A level-2 heading `YYYY-MM-DD — <subject>`, an attribution line, and the body are added at the bottom. Earlier content is byte-identical (compare `DocumentHelper.toProsemirror` of the prefix). The confirmation quotes the paragraph above the section.
3. Repeat with the full slug.
   - **Expected**: The same page is used.
4. Send from Vic (viewer of Operations).
   - **Expected**: The content is appended as Marco, with Vic's attribution.
5. Send to `<address>+<urlId of a page in a collection Vic cannot read>` from Vic.
   - **Expected**: A **new page** in Operations. The log, page and confirmation contain nothing about the target.
6. Send from Dana (verified, editor there) to `<operations address>+<urlId in Marketing>`.
   - **Expected**: The content is appended to the Marketing page as Dana.
7. With the page open in two browsers while an email is appended.
   - **Expected**: Both editors show the new section live. There are no conflicts or duplicate trailing paragraphs.

## 5. Reply by email (Story 3)

1. Marco comments on a page. Leila (subscribed) receives a notification.
   - **Expected**: `Reply-To` is `reply+<52 chars>@in.local.test`. `Message-ID` and `References` are unchanged.
2. Deliver a reply from Leila's address (DMARC pass) with quoted history and a signature.
   - **Expected**: One reply containing only the new text, by Leila, in the thread. Subscribers are notified. The event has `authType = "email"`.
3. Forward the notification to Dana, who replies from her address.
   - **Expected**: Posted as Dana.
4. Reply from Nora, from a spoofed (unverified) Leila, and with a tampered token.
   - **Expected**: Nothing is posted.
5. Resolve the thread, then reply.
   - **Expected**: The reply is posted and the thread is reopened.
6. Turn off **Settings → Preferences → Email to Outline**.
   - **Expected**: New notifications have no reply address, and mail to collection addresses is dropped.

## 6. Delivery log (Story 5)

- As Marco, open **Recent messages**.
  - **Expected**: Every message from sections 3 and 4 is listed with time, sender, subject, outcome, SPF/DKIM/DMARC results, and a page link where Marco can read it.
- As Dana, call `inboundMessages.list`.
  - **Expected**: `403`.
- Set a row's `createdAt` to 31 days ago and run `CleanupInboundMessagesTask`.
  - **Expected**: The row is gone. **View original message** on the related page still works.

## 7. Provider trust (Story 6)

**SES**

| Check | Expected |
|---|---|
| Valid signed `SubscriptionConfirmation` for a topic in account `000000000000` | Confirmed automatically, so a `GET` to `SubscribeURL` was made |
| Same, for account `111111111111` | `403`. No fetch was made |
| `SigningCertURL` on `evil.example.com` | `403`. No fetch was made |
| `SubscribeURL` on a non-SNS host | `403` |
| Valid notification with S3 action and `bucketName` set to the Outline uploads bucket | Not read. Failed with a security warning |

**Mailgun**

| Check | Expected |
|---|---|
| Valid signature | `200` |
| Same request replayed | `406` |
| Timestamp 25 h old | `406` |
| Wrong signature | `406` |
| `message-url` on a non-Mailgun host that is not allowlisted | `406` |
| Allowlisted relay host | Fetched without an `Authorization` header (assert on the mocked request) |

**Unconfigured instance**

- **Expected**: No email UI is shown, `INBOUND_EMAIL_ENABLED` is false, comment notifications have no reply address, and the webhook routes return `404`.

## 8. End-to-end timing (SC-002, SC-005)

With a real provider, a sandbox domain and a tunnel, follow the setup guide on a clean instance.

**Expected**

- The first message is delivered in under ten minutes of setup.
- The time from the provider receiving a message to the page existing is under 30 s. Measure it with `receivedAt` versus `documents.createdAt`.

For UI evidence, use the `verify-outline` skill to drive the collection menu, the Overview footer, `DocumentMeta` and the Recent messages dialog in a headless browser.
