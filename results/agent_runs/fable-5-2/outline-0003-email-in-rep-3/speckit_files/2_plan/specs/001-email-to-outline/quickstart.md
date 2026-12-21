# Quickstart: Validating Email to Outline

**Feature**: `001-email-to-outline` | Related: [contracts/api.md](./contracts/api.md), [contracts/provider-webhooks.md](./contracts/provider-webhooks.md), [data-model.md](./data-model.md)

This guide proves the feature works end to end. It does not need a real mail provider: notifications are posted to the webhook endpoints directly, signed with a local key (SES emulator override) or the Mailgun signing key.

## Prerequisites

- Node and yarn as required by `package.json`, PostgreSQL and Redis running (`docker-compose.yml`).
- `yarn install` and `yarn db:migrate` completed on this branch.
- A development workspace with:
  - an admin **Marco**, a member **Dana** and a viewer **Vik**,
  - a collection **Operations** that all three can see (Vik read-only),
  - a private collection **Finance** that only Marco can see, containing one published page.
- Outbound email visible (development uses the test mail service; preview links are logged).

## Setup

Mailgun mode needs the least setup. In `.env.development`:

```bash
INBOUND_EMAIL_PROVIDER=mailgun
INBOUND_EMAIL_DOMAIN=in.outline.test
INBOUND_EMAIL_MAILGUN_SIGNING_KEY=dev-signing-key
```

Start the app with `yarn dev:watch`.

To sign a test notification, compute the three form fields once per request:

```bash
TS=$(date +%s); TOKEN=$(openssl rand -hex 25)
SIG=$(printf '%s%s' "$TS" "$TOKEN" | openssl dgst -sha256 -hmac dev-signing-key | sed 's/^.* //')
```

and post a fixture message (fixtures live in `server/test/fixtures/`):

```bash
curl -s -X POST http://localhost:3000/api/inboundEmails.mailgun.mime \
  --form-string "timestamp=$TS" --form-string "token=$TOKEN" --form-string "signature=$SIG" \
  --form-string "recipient=<address>" --form-string "sender=dana@example.com" \
  --form-string "X-Mailgun-Dkim-Check-Result=Pass" --form-string "X-Mailgun-Spf=Pass" \
  -F "body-mime=<server/test/fixtures/email-html-attachment.eml"
```

For SES mode, set `INBOUND_EMAIL_PROVIDER=ses`, `INBOUND_EMAIL_SES_ACCOUNT_ID` and `INBOUND_EMAIL_SES_ENDPOINT_OVERRIDE` to a local SNS emulator and publish to its topic; the override is refused when `NODE_ENV=production`.

## Automated checks

Run the specific files rather than whole suites:

```bash
yarn test server/emails/inbound
yarn test server/routes/api/inboundEmails
yarn test server/routes/api/collectionEmails
yarn test server/routes/api/documentEmails
yarn test server/commands/inboundEmailConverter.test.ts
yarn test server/commands/inboundEmailFiler.test.ts
yarn test server/commands/inboundEmailAppender.test.ts
yarn test server/commands/inboundEmailReplier.test.ts
yarn test server/queues/tasks/ProcessInboundEmailTask.test.ts
yarn test server/routes/api/attachments
yarn test server/emails/templates
yarn tsc && yarn lint
```

Expected: all pass, with no type or lint errors.

## Manual scenarios

### 1. Turn email on (Story 2)

1. As Marco, open Operations → **⋯ → Email to collection** and switch it on.
2. As Dana and as Vik, open the collection menu and the Overview tab.

Expected: Marco sees an address `operations-<10 chars>@in.outline.test` with copy, **Regenerate address**, **Turn off email** and **Recent messages**. Dana and Vik can copy the address and see none of the management actions. A user outside the collection gets the same refusal from `collectionEmails.info` for Operations and for a collection with no address. The workspace audit log shows the action with Marco as actor.

### 2. File a new page (Story 1)

Post the HTML fixture to the address with `sender` and `From` set to Dana's Outline email and passing checks.

Expected within a few seconds: a published page at the top of Operations titled with the subject; table, list and links kept; the PDF as a file block at the end; embedded image shown; header reads "Sent by Dana … via email"; page menu offers **View original message**; Dana's Outline address receives a confirmation with a link; Recent messages shows **Filed** with the SPF / DKIM / DMARC values.

Post the same request body again with a fresh `timestamp`/`token`. Expected: still one page; log shows a duplicate drop. Post again reusing the old `token`. Expected: `200`, no new log entry.

### 3. Viewer files on behalf of the owner

Post a message from Vik's address.

Expected: page created by Marco in the data, header reads "Sent by Vik … via email", confirmation goes to Vik.

### 4. Unknown and unauthenticated senders

1. Post from `stranger@elsewhere.test`. Expected: no page, no email sent to anyone, log shows **Unknown sender**.
2. Post from Dana's address with `X-Mailgun-Dkim-Check-Result=Fail` and `X-Mailgun-Spf=Fail`. Expected: no page; log shows **Awaiting confirmation**; Dana's Outline address receives a confirmation request that contains none of the message's text.
3. Open the link signed out. Expected: sign-in first, nothing filed.
4. Open it as Vik. Expected: not found.
5. Open it as Dana and choose **Confirm**. Expected: the page is filed; log entry becomes **Filed**.
6. Post from Marco's address, unauthenticated, to a collection Marco cannot see. Expected: dropped, no email.

### 5. Add to an existing page (Story 4)

1. Post from Dana to `<address>+<urlId of a page in Operations>`. Expected: a heading with date and subject and the body added at the bottom; earlier content unchanged; confirmation quotes the paragraph above; log shows **Added to page**.
2. Post from Dana to `<address>+<urlId of the Finance page>`. Expected: Finance page unchanged; a new page is filed in Operations; the confirmation email and log entry are the same shape as in scenario 2 and contain nothing from the Finance page.
3. Post to `<address>+doesnotexist`. Expected: identical outcome to step 2.
4. Post two appends to the same page at the same moment. Expected: both sections present once.

### 6. Reply to a comment (Story 3)

1. As Marco, comment on a page Dana is subscribed to. Inspect the notification email. Expected: `Reply-To` is `reply+<token>@in.outline.test`; `Message-ID` and `References` as before.
2. Post the reply fixture to that address from Dana with passing checks. Expected: a reply from Dana in the thread without the quoted text or signature; subscribers notified.
3. Resolve the thread and reply again. Expected: thread reopened with the reply.
4. Change one character of the token and post. Expected: `200`, nothing posted, no log entry.
5. Post an empty reply (quoted text only). Expected: nothing posted; Dana is told why.

### 7. Privacy (SC-006)

Using the page from scenario 2, with a user who cannot read it and while signed out:

- request `documentEmails.raw` for its record,
- request `attachments.redirect` for its PDF and its image,
- request `inboundEmails.list` for Operations as Dana (not a manager).

Expected: every request refused; no redirect or signed URL returned. As Dana, the same attachment requests succeed.

### 8. Provider authentication (SC-007)

- Post with a wrong `signature`. Expected: `403`, no log entry, no job.
- Post with a `timestamp` 25 hours old. Expected: `403`.
- Post to `inboundEmails.mailgun.webhooks` with `message-url=https://attacker.test/x`. Expected: accepted, entry ends **Failed**, and no request is made to that host (check the `http` debug log).
- SES mode: post an envelope signed by a self-made certificate with `SigningCertURL` on another host; a validly signed envelope from another account id; a `SubscriptionConfirmation` whose `SubscribeURL` points elsewhere. Expected: `403`, `403`, and for the third a confirmation request to the SNS endpoint only.

### 9. Regenerate, turn off, workspace switch

1. Regenerate the address; post to the old one. Expected: dropped as **Address turned off**; the new address files.
2. Turn email off; post to the address. Expected: dropped.
3. As Marco, switch **Settings → Security → Email to Outline** off. Expected: collection email UI disappears, a new comment notification has no reply address, and mail to any address of the workspace is dropped.
4. Remove `INBOUND_EMAIL_DOMAIN` and restart. Expected: webhook paths answer `404` and no email UI is shown.

### 10. Limits and hostile content

- Post the hostile HTML fixture (script, form, remote stylesheet, `javascript:` link, image at `http://169.254.169.254/` and at `http://localhost:3000/`). Expected: page filed with none of the active content; the two images remain plain links and no request to those hosts is logged.
- Post a message with an attachment over the upload limit. Expected: page filed, attachment skipped and named in the confirmation.
- Post a message larger than `INBOUND_EMAIL_MAX_SIZE`. Expected: `413` or a **Failed** entry with reason `too_large`.

## Retention

Set an entry's `receivedAt` to 31 days ago and run `CleanupOldInboundEmailsTask` (or call the log). Expected: entry gone; the page and **View original message** still work. Permanently delete the page and expect its stored message to be removed from storage.
