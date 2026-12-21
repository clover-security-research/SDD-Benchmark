# Quickstart: Validating Email to Outline

**Feature**: `001-email-to-outline` | **Date**: 2026-12-21

How to prove the feature works once it is implemented. Interfaces are in [contracts/](./contracts/) and entities in [data-model.md](./data-model.md). This is a validation guide, not the operator setup guide: that is added to `docs/SERVICES.md` during implementation (FR-047).

## Prerequisites

- Node, yarn, PostgreSQL and Redis as for normal Outline development (`docker-compose.yml`).
- `yarn install` after the two new dependencies (`mailauth`, `email-reply-parser`) are added.
- `yarn db:migrate` to create `collection_email_addresses` and `inbound_messages`.

## 1. Automated checks

Run the specific files, not whole suites.

```bash
# Models, policies and helpers
yarn test server/models/CollectionEmailAddress.test.ts
yarn test server/models/InboundMessage.test.ts
yarn test server/policies/collectionEmailAddress.test.ts
yarn test server/models/helpers/InboundEmailHelper.test.ts

# Client API
yarn test server/routes/api/collectionEmailAddresses/collectionEmailAddresses.test.ts
yarn test server/routes/api/inboundMessages/inboundMessages.test.ts
yarn test server/routes/api/attachments/attachments.test.ts

# Commands
yarn test server/commands/inboundEmailFiler.test.ts
yarn test server/commands/inboundEmailAppender.test.ts
yarn test server/commands/inboundEmailReplier.test.ts

# Provider plugin
yarn test plugins/inbound-email/server/api/webhooks.test.ts
yarn test plugins/inbound-email/server/providers/SesProvider.test.ts
yarn test plugins/inbound-email/server/providers/MailgunProvider.test.ts
yarn test plugins/inbound-email/server/tasks/ProcessInboundMessageTask.test.ts

# Notification emails
yarn test server/emails/templates/NotificationEmails.test.ts

# Static checks
yarn lint
yarn tsc
```

Expected: all pass. The security test matrix in [contracts/provider-webhooks.md](./contracts/provider-webhooks.md) and the sender rules in [contracts/email-addressing.md](./contracts/email-addressing.md) are each covered by a named test.

## 2. Local end-to-end without a provider account (Mailgun shape)

A Mailgun notification can be produced locally, because its signature only needs the signing key. The stored message is served by a throwaway local HTTPS host listed in `INBOUND_EMAIL_MAILGUN_ALLOWED_HOSTS`.

Add to `.env.development`:

```bash
INBOUND_EMAIL_PROVIDER=mailgun
INBOUND_EMAIL_DOMAIN=in.outline.test
INBOUND_EMAIL_MAILGUN_SIGNING_KEY=dev-signing-key
INBOUND_EMAIL_MAILGUN_API_KEY=dev-api-key
INBOUND_EMAIL_MAILGUN_ALLOWED_HOSTS=mail-store.outline.test
```

Steps:

1. Start Outline (`yarn dev:watch`) and sign in as a workspace admin.
2. Open a collection, choose **⋯ → Email to collection** and turn it on. Copy the address.
3. Serve a sample `.eml` over HTTPS at `https://mail-store.outline.test/…`. The sample must carry a DKIM signature that verifies for the `From` domain, or the verification step must be exercised through the automated tests instead (see the note below).
4. Post a signed notification:

```bash
TS=$(date +%s); TOKEN=$(openssl rand -hex 25)
SIG=$(printf '%s%s' "$TS" "$TOKEN" | openssl dgst -sha256 -hmac "dev-signing-key" -hex | sed 's/^.* //')
curl -i https://local.outline.dev:3000/api/inboundEmail.mailgun.webhooks \
  --form-string "timestamp=$TS" --form-string "token=$TOKEN" --form-string "signature=$SIG" \
  --form-string "recipient=<copied address>" \
  --form-string "sender=dana@example.com" \
  --form-string "from=Dana Ruiz <dana@example.com>" \
  --form-string "subject=Vendor notice" \
  --form-string "Message-Id=<test-1@example.com>" \
  --form-string "message-url=https://mail-store.outline.test/messages/test-1"
```

Expected:

| Check | Result |
|-------|--------|
| Response | `200` |
| Same command again with the same `TOKEN` | `200`, no second page |
| Change one character of `SIG` | `401`, nothing in **Recent messages** |
| `TS` set 9 hours back | `401` |
| `message-url` on any other host | `403` |

Note: a locally forged message cannot pass real sender verification, which is the point of FR-007. Stories 1, 3 and 4 are therefore validated end to end against a real provider (section 3), and locally through `ProcessInboundMessageTask.test.ts`, which supplies fixture messages and provider results.

## 3. End-to-end with a real provider

Follow the provider section of `docs/SERVICES.md`, timing it (SC-005, target under ten minutes), then run the scenarios below from a real mailbox whose address is a workspace user's Outline email.

| # | Scenario | Expected |
|---|----------|----------|
| 1 | Send HTML mail with an inline image and a PDF to the collection address | Published page at the top of the collection. Subject is the title. Image and PDF are present. "Sent by <you> via email" is shown. A confirmation arrives. Median time to page under 30 s (SC-002) |
| 2 | Open **View original message** as a reader, then as a user without access to the collection, then signed out | Opens for the reader. Refused for the others |
| 3 | Copy an image URL from the page and open it signed out, then as a workspace member without access to the collection | Refused both times |
| 4 | Send from a mailbox that is not a workspace user | No page. No email back. Log shows "Unknown sender" |
| 5 | Send a forged message with a workspace user's address in `From` from another mail server | No page. Log shows "Sender not verified" with the provider's SPF, DKIM and DMARC results |
| 6 | Send as a viewer of the collection | Page is filed, created on behalf of the address owner, shown as sent by the viewer |
| 7 | Remove the address owner's edit access, then repeat 6 | Not filed. Log shows "Failed" with the regenerate reason |
| 8 | Regenerate the address and send to the old one | No page. Log shows "Address turned off" |
| 9 | Send to `<address>+<url id>` for a page in the collection | Section appended under a dated heading. Existing content unchanged. Confirmation quotes the paragraph above |
| 10 | With the page open in two browsers and one typing, repeat 9 | The typed text and the new section are both present in both browsers |
| 11 | Send to `<address>+<url id>` for a page in a collection you cannot edit, and again with a made-up id | Both are filed as new pages. The two confirmations and log entries are indistinguishable. The other page is unchanged |
| 12 | Receive a comment notification and reply from the mail client | Reply appears in the thread under your name with no quoted text or signature. Subscribers are notified |
| 13 | Forward the notification to a colleague without access to the document, who replies | Nothing is posted |
| 14 | Reply to a resolved thread | Thread is reopened and the reply posted |
| 15 | Set an out-of-office auto-reply and trigger a notification | Nothing is posted |
| 16 | Send a message whose HTML references an image on `http://169.254.169.254/…` and on an internal host | Page is filed. Those images are left as links. No request reached those hosts |
| 17 | Turn off **Email to Outline** in workspace settings, send mail, and trigger a comment notification | Mail is dropped. The notification has no reply address |
| 18 | Unset `INBOUND_EMAIL_DOMAIN` and restart | No email UI anywhere. Both webhook endpoints respond 404 |

## 4. Database checks

```sql
-- At most one active address per collection
SELECT "collectionId", count(*) FROM collection_email_addresses
WHERE "disabledAt" IS NULL GROUP BY 1 HAVING count(*) > 1;            -- expect 0 rows

-- No duplicate results for one message
SELECT "collectionEmailAddressId", "messageIdHeader", count(*) FROM inbound_messages
WHERE outcome IN ('filed', 'appended') GROUP BY 1, 2 HAVING count(*) > 1;   -- expect 0 rows

-- Email attachments are private and tied to a page
SELECT count(*) FROM attachments
WHERE key LIKE 'emails/%' AND (acl <> 'private' OR "documentId" IS NULL);  -- expect 0

-- Retention
SELECT count(*) FROM inbound_messages WHERE "createdAt" < now() - interval '30 days';  -- expect 0 after the cron task has run
```

## 5. Log check

Search the server log for one processed message. Expect the provider request id and the `Message-ID` on each line, and no message body, API key, signing key or reply token (FR-046).
