# Quickstart: Validating Email to Outline

Contracts: [API](./contracts/api.md), [webhooks](./contracts/provider-webhooks.md), [configuration](./contracts/configuration.md), [emails and UI](./contracts/email-and-ui.md). Data: [data-model.md](./data-model.md).

## Prerequisites

Node as in `package.json`, Yarn, PostgreSQL and Redis, outbound SMTP or the development test mailbox.

```bash
yarn install
yarn db:migrate
yarn dev:watch
```

For local use set `INBOUND_EMAIL_PROVIDER=mailgun`, `INBOUND_EMAIL_DOMAIN=in.example.test`, a made-up `MAILGUN_SIGNING_KEY`, and a local `MAILGUN_STORAGE_ORIGINS`. Post a signed form with an inline `body-mime` to `/api/mailgun.webhooks`. For SES, use an SNS emulator through `SES_INBOUND_SNS_ENDPOINT`.

## Automated checks

```bash
yarn test plugins/ses plugins/mailgun
yarn test server/commands/inboundEmailReceiver.test.ts server/commands/inboundEmailProcessor.test.ts
yarn test server/routes/api/collectionEmails server/routes/api/inboundEmails server/routes/api/emailMessages
yarn tsc && yarn lint && yarn format
```

Test files that mock modules must start with `// @vitest-isolate true`.

## Scenarios

| # | Do | Expect |
| --- | --- | --- |
| 1 | As manager, viewer and outsider, call each `collectionEmails.*` endpoint; regenerate | Only managers change it; outsiders learn nothing; mail to the old address is not filed, including mail already received |
| 2 | Send verified mail with a table, list, embedded and linked image and a PDF, as an editor | One published page; images stored in Outline; file block at the end; one confirmation email |
| 3 | Repeat as a viewer; then suspend the responsible person and repeat | First: filed, history shows the viewer on behalf of the manager. Second: not filed, sender told, managers see the notice; after take over it works at the same address |
| 4 | Send the same notification twice, at the same time, and again with a new provider id | One page and one email |
| 5 | Send mail with a member's `From` but failing checks; open the link without pressing anything; then confirm | Nothing fetched or filed until the button is pressed; then filed once. A second confirmation is refused |
| 6 | Send a forged message, then the genuine one with the same `Message-ID` | The genuine one is filed; confirming the forged one later creates nothing |
| 7 | Reply to a comment email as the recipient, as a colleague with and without access, and to a resolved thread | Posted as the actual sender or not at all; quotes removed; thread reopened |
| 8 | Send to `+<page>` while two people edit the page | Section at the bottom, all edits kept in open editors and after reload, sender credited in history |
| 9 | Send to `+` a missing page, another workspace's page, and a page the sender cannot see | New page each time, with identical confirmation text |
| 10 | Open an original as a reader, a non-reader, signed out, through a share, and via `files.get?key=` | Only the reader succeeds |
| 11 | Delete a page permanently; decline a held message; let one expire | Stored files are gone |
| 12 | Link images on a private address, with and without the allow-list, and through a redirect | Copied only when allowed; otherwise a plain link |
| 13 | Turn the workspace setting off, then send mail, reply, and confirm a held message | Nothing filed; new notifications have no thread address. Turning it on restores the same address |

## Forgery set (SC-005)

No case may file or post without confirmation: SPF or DKIM pass for another domain; two `From` headers or mailboxes; sender-written `Authentication-Results` or `X-Mailgun-*`; two DKIM signatures where only one matches; missing or `GRAY` results; a lookalike domain; display name containing another address.

Webhook forgery: unlisted AWS account with a valid signature; certificate on `sns.s3-us-west-2.amazonaws.com`; altered body; stale timestamp; reused Mailgun token with a different body; `message-url` on another host, with a port, with credentials, or redirecting. Assert that no outbound request is made.

## Before the beta, with real providers

1. Send from Gmail, Microsoft 365 and a domain without DMARC through each provider. Record the checks received and resolve the **Verify** items in [research.md](./research.md).
2. Send a message over 150 KB and one near 25 MB.
3. Follow the setup guide on a clean instance and time it (SC-008).
4. Drive scenarios 1, 2, 5, 7 and 8 in the running app with the repository's `verify-outline` skill.
