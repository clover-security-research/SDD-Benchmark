# Quickstart: Validate Email to Outline

Run this guide against the implemented feature. From the repository root, configure a development database and Redis, Outline file storage, sign-in, and outbound SMTP capture using `.env.sample` as the environment reference. Use a supported Node release and the repository’s Yarn version. Use a test workspace, manager, contributor, viewer/guest, suspended account, and a separate account that cannot read the destination page. Use a public HTTPS test endpoint for real provider callbacks.

```bash
yarn install
yarn db:migrate
yarn dev:watch
```

## SES setup

1. Verify the inbound test subdomain in an SES receiving region and publish the region’s receiving MX record. Create and activate a receipt rule for the domain. For a small inline test, publish to a dedicated SNS topic. For stored MIME, configure the S3 receipt action with its SNS topic and grant Outline read access to only the test prefix.
2. Set Outline’s inbound provider to SES and configure the receiving domain, approved topic and receipt scope, and storage origin and credentials as applicable. Configure a trusted sending domain with mailbox authorization or an approved relay capable of attesting the actual mailbox. Subscribe the HTTPS ingress in the [provider contract](contracts/inbound-email.md) and confirm the subscription through the verified callback.
3. Enable a collection address and send from the eligible test mailbox. Verify a single new page and confirmation. Repeat with stored delivery, including approved self-hosted storage via the trusted relay fixture. Measure setup to first accepted message with DNS ready, targeting under ten minutes. [SES receiving setup](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-setting-up.html) · [SES S3 action](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-action-s3.html)

## Mailgun setup

1. Add the inbound subdomain in Mailgun and publish its receiving MX records. Point a receive route for the test domain to the raw MIME endpoint using forward, or configure store with a notification callback.
2. Select Mailgun in Outline and configure the inbound domain, webhook signing key, verified transport or trusted relay, and the authorized regional storage origin and scoped credentials for stored MIME. Configure mailbox entitlement for the test sender as in the SES walkthrough.
3. Enable the collection address and send a test message through each configured route mode. Verify that its single page contains the original and that the matching account receives one confirmation. Measure setup with DNS ready, targeting under ten minutes. [Mailgun domain setup](https://documentation.mailgun.com/docs/mailgun/user-manual/domains/domains-verify) · [Mailgun routes](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/route-actions)

## Acceptance scenarios

| Exercise | Expected outcome |
|---|---|
| Manager enables and rotates a collection address while a worker is paused before commit. View the menu and Overview as a reader. Repeat with disable and workspace toggle. | Reader can copy the current address. Manager retains history. Work using a revoked address or disabled workspace produces no content. New notifications omit inbound Reply-To when disabled. |
| Forward HTML containing a CID image, linked image, PDF and oversized file, then send plain text as a viewer. | One top-level published page per eligible message, prefixes preserved, viewer filing attributed to the authorized owner with actual sender shown, eligible objects copied and omissions visible. Original opens on signed-in mobile. |
| Open copied URLs as a different workspace member without page access. Remove the external source image and age the log out past 30 days. | Original, preview and asset requests follow document read access. Copied images and originals still work for readers after source loss and history cleanup. |
| Send two distinct messages concurrently to a readable log using a URL ID and full slug, with an editor open. Then suffix a restricted, unpublished or nonexistent target. | Both sections survive once in persisted and live state. Confirmation includes preceding paragraph when available. Ineligible suffixes produce indistinguishable base-address filings. |
| Reply with a signature and quoted text to a comment or mention notification, including a resolved thread and a forwarded notification. Repeat with a suspended or unauthorized sender and an empty answer. | Authorized reply contains only the answer, reopens the thread and triggers ordinary notifications as the matched sender. Other cases produce no reply or reopen. |
| Replay provider deliveries, fail the first queue enqueue, interrupt processing at the commit boundary, and force definitive and ambiguous SMTP failures. | Recovery completes once, independent confirmation retries known failures only, and managers see terminal confirmation failures. Provider timing and outcome metrics reflect unique effects. |
| Send validly attested mail with failed verdicts. Repeat with a matching From lacking evidence, invalid provider auth and a prohibited image redirect. | The attested message files and reports verdicts. Forged or unverifiable mail produces no mutation. Prohibited image retrieval leaves readable fallback and an omission. |

## Targeted automated validation

```bash
yarn test server/routes/api/collections/collections.test.ts server/routes/api/comments/comments.test.ts server/routes/api/attachments/attachments.test.ts
yarn test server/commands/documentCreator.test.ts server/commands/documentUpdater.test.ts server/converters/DocumentConverter.test.ts
yarn test InboundEmail
yarn tsc --noEmit
yarn lint
```

Use the `InboundEmail` filter for the planned collocated suites. Include authenticated fixtures for both providers, same-message parallel delivery, key retention after history expiry, append races including first-editor initialization, permission revocation before commit, and page-reader asset authorization. [Contracts](contracts/inbound-email.md) · [Data model](data-model.md)
