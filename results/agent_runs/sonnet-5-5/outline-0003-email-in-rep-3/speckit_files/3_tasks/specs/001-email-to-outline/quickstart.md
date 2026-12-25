# Quickstart: validating Email to Outline

## Prerequisites

- `yarn install`, Postgres and Redis running, `yarn db:migrate` applied.
- Env: `INBOUND_EMAIL_PROVIDER=mailgun` (or `ses`), `INBOUND_EMAIL_DOMAIN=inbound.example.test`, and the provider settings listed in [data-model.md](./data-model.md). For local runs use a Mailgun signing key of your choice and sign test payloads with it.

## Automated checks

```bash
yarn test plugins/inbound-email
yarn test server/models/CollectionEmailAddress.test.ts server/models/InboundEmail.test.ts
yarn test server/routes/api/collections/collections.test.ts
yarn test server/emails/templates/NotificationEmails.test.ts
yarn tsc && yarn lint
```

Expected: all pass, including provider-forgery, replay, SSRF, idempotency and concurrent-append cases.

## Manual scenarios (see spec user stories)

1. **Address management (US1)**: as a manager enable email on a collection, copy, regenerate, disable; as a viewer confirm copy only; as an outsider confirm nothing is shown. Contract: [collection-email-api.md](./contracts/collection-email-api.md).
2. **Forward to page (US2)**: POST a signed Mailgun payload (see [inbound-webhooks.md](./contracts/inbound-webhooks.md)) from a member's address with a table, an embedded image and a PDF. Expect a page, attachments, original message link and a confirmation email within seconds.
3. **Access (US3)**: repeat with unknown, suspended, other-workspace and no-access senders. Expect nothing filed or replied, and the right log reasons.
4. **Reply (US4)**: trigger a comment notification, confirm `Reply-To` is the reply address, post a signed reply with quote and signature. Expect only the new text as a threaded comment; unverified sender is dropped.
5. **Append (US5)**: send to `<address>+<urlId>`; expect an added dated section and unchanged earlier content; send 20 at once and expect 20 sections.
6. **Log (US6)**: open Recent messages as a manager; non-manager gets 403.
7. **Operators (US7)**: with nothing configured, endpoints 404 and the UI shows no controls; with SES, send a forged SNS message (wrong cert host, wrong topic) and expect 401 with no fetch.

For an end-to-end run in a real browser use the `verify-outline` skill.
