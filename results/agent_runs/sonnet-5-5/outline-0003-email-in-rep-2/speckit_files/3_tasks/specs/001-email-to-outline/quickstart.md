# Quickstart: validating Email to Outline

## Prerequisites
- `yarn install`, local Postgres and Redis as for normal development, `yarn db:migrate`.
- Set, for a local test double: `INBOUND_EMAIL_PROVIDER=mailgun`, `INBOUND_EMAIL_DOMAIN=mail.example.test`, `INBOUND_EMAIL_MAILGUN_SIGNING_KEY=testkey`. For SES: `INBOUND_EMAIL_PROVIDER=ses`, `INBOUND_EMAIL_SES_TOPIC_ARNS=<arn>`, and for tests only `INBOUND_EMAIL_SES_ALLOW_TEST_CERT_HOSTS`.

## Automated checks
```bash
yarn test plugins/inbound-email
yarn test server/models/CollectionEmailAddress.test.ts
yarn test server/emails/templates/NotificationEmails.test.ts
yarn tsc && yarn lint
```
Expected: all green, covering signature rejection (bad, stale, replayed, wrong topic, wrong cert host), idempotent delivery, access denial without disclosure, private storage of attachments, and SSRF refusal of internal image hosts.

## Manual scenarios (see [spec.md](../001-email-to-outline/spec.md))
1. **Address management (US2)**: as a manager, open a collection menu, turn on email, copy the address, regenerate, confirm the old address is dropped (log shows "Address turned off"). As a viewer, confirm copy only and no log.
2. **Forward to collection (US1)**: POST a signed Mailgun payload (HTML, a PDF, a `cid:` image) to `/api/inboundEmail.mailgun` using the generated address. Expect a published top-level page, attachments as file blocks, "Sent by … via email", a working "View original message", and a confirmation email in the dev mail catcher.
3. **Viewer sender**: repeat from a viewer's address; page is created as the address creator and the header names the viewer.
4. **Append (US4)**: send to `<address>+<page-id>`; a dated heading and body appear at the bottom, existing content unchanged, confirmation quotes the previous paragraph. Repeat with an unreadable page and confirm a new page is filed and the log says page not found.
5. **Reply (US3)**: trigger a comment notification, check `Reply-To` is `reply+…`, POST a reply with a quoted tail; the thread shows the cleaned reply as the recipient. Reply to a resolved thread and confirm it reopens.
6. **Rejections (US6)**: send unsigned, wrongly signed, 25-hour-old, and replayed requests; confirm nothing is filed.
7. **Delivery log (US5)**: confirm outcomes and mail checks appear for managers only, and that entries past 30 days are removed by the cleanup task.

Real-browser evidence for the UI surfaces can be gathered with the `verify-outline` skill.

Contracts: [provider-webhooks](./contracts/provider-webhooks.md), [collections-api](./contracts/collections-api.md), [addressing-and-email](./contracts/addressing-and-email.md). Entities: [data-model](./data-model.md).
