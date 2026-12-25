# Quickstart: Validating Email to Outline

Commands run from the repository root. Behaviour is defined in [contracts/](./contracts/) and [data-model.md](./data-model.md). Test files named here are created during implementation.

## Prerequisites

- Node, Yarn, PostgreSQL and Redis as for normal development
- For live provider checks: a domain with an MX record for SES or Mailgun, a public HTTPS URL, and working SMTP

```bash
yarn install
yarn db:migrate
```

## 1. Automated checks

```bash
yarn test server/utils/inboundEmail
yarn test server/routes/email
yarn test server/routes/api/emailAddresses
yarn test server/routes/api/inboundMessages
yarn test server/commands/inboundEmailFiler.test.ts
yarn test server/commands/documentEmailAppender.test.ts
yarn test server/commands/inboundEmailReplier.test.ts
yarn test server/routes/api/attachments/attachments.test.ts
yarn tsc
yarn lint
```

Expected: all pass. The provider tests generate their own signing keys and mock the network.

## 2. Local run without a provider account

Mailgun mode needs only an HMAC, so it can be exercised with `curl`. Serve a JSON file `{"body-mime": "..."}` from a local web server and set:

```bash
INBOUND_EMAIL_PROVIDER=mailgun
INBOUND_EMAIL_DOMAIN=in.example.test
MAILGUN_WEBHOOK_SIGNING_KEY=local-signing-key
MAILGUN_API_KEY=unused-locally
INBOUND_EMAIL_MESSAGE_HOSTS=localhost:8025
SMTP_FROM_EMAIL=outline@example.test
```

```bash
TS=$(date +%s); TOKEN=$(openssl rand -hex 25)
SIG=$(printf '%s%s' "$TS" "$TOKEN" | openssl dgst -sha256 -hmac local-signing-key | awk '{print $NF}')
curl -i http://localhost:3000/email/inbound/mailgun \
  --form-string "timestamp=$TS" --form-string "token=$TOKEN" --form-string "signature=$SIG" \
  --form-string "recipient=<collection address>" --form-string "sender=<your account email>" \
  --form-string "message-url=http://localhost:8025/message.json"
```

Expected: `200`, and the message is **held**, because the test message has no valid DKIM signature. The confirmation email appears in the development mail log (development mode prints email text; production does not). Confirming it creates the page.

| Then | Expected |
|---|---|
| Send the same command again | `200`, no second message |
| Same token, other `message-url` | `406`, nothing processed |
| Wrong signature | `406`, no database row, no request to port 8025 |
| Remove `localhost:8025` from the setting | `406`, no request |

## 3. End-to-end scenarios

| # | Do | Expect | Covers |
|---|---|---|---|
| 1 | As a manager, turn email on and copy the address | Under 30 s; a viewer sees only address and copy | US2, SC-011 |
| 2 | Send a message with a table, embedded image, linked image and PDF from a real mailbox | Published page, files in place, confirmation with link, under 30 s | US1, SC-002 |
| 3 | Repeat as a Viewer | Page by the viewer, who cannot edit it | FR-013 |
| 4 | Send with a forged `From` | Held; nothing visible; request only to the real account | US3, SC-006 |
| 5 | Open the confirmation link in a headless browser without clicking | Still held | FR-009 |
| 6 | Regenerate the address, then confirm the held message | Address turned off; no page | FR-002 |
| 7 | Send to `+<page id>` with editing, with view only (setting off, then on), and with no access | Added; new page; added; new page. The last two new-page confirmations are identical | US4 |
| 8 | Add by email while two people type in the page | No text lost | US4.6 |
| 9 | Reply to a comment notification, also on a resolved thread | Clean reply; thread reopened | US5 |
| 10 | As a member without access, open the PDF, image and original by URL; then paste the image link into an own page, share it publicly and export it | Refused or missing every time | FR-022, FR-023, SC-007 |
| 11 | Duplicate the page to another collection | Its readers can open the files | R12 |
| 12 | Link an image to `http://169.254.169.254/` and to an unlisted internal host | No request; link kept; rest filed | US6.5 |
| 13 | Deliver the same message 10 times | One page | SC-010 |
| 14 | Turn the workspace switch off, send, and trigger a notification | Nothing filed; normal reply address | US8 |
| 15 | Permanently delete the page | Original and restricted files leave storage | FR-021 |

## 4. Provider checks before release

Do these once per provider with a real account and record results in the pull request:

1. Follow the "Inbound email" section of `docs/SERVICES.md` from a fresh instance. Target: first page in under 10 minutes (SC-005).
2. SES: subscription confirms by itself; an unlisted topic does not; fail over to a second region; send a message over 150 KB through S3.
3. Mailgun: send a DKIM-signed message with non-ASCII text and check it is filed without being held. Send one whose sender added `X-Mailgun-Dkim-Check-Result: Pass` and check it is held.
4. Search the logs for message text and confirmation tokens. Expected: none.
