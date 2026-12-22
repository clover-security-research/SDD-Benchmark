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

### Configuration examples

Use distinct 32-byte secrets for route signing and relay attestation. Generate both with `openssl rand -hex 32`. Keep the provider setting empty until the domain and credentials are ready.

For SES inline delivery, set `INBOUND_EMAIL_PROVIDER=ses`, `INBOUND_EMAIL_DOMAIN=inbound.example.com`, and `INBOUND_EMAIL_SES_TOPIC=arn:aws:sns:us-east-1:123456789012:outline-inbound`. Restrict the topic's publish policy to your SES account and receipt rule. Add the Outline HTTPS endpoint as an HTTPS subscription. Outline verifies the SNS envelope before confirming the subscription against the topic's regional SNS endpoint. An explicitly trusted domain must enforce per-mailbox Send As; set `INBOUND_EMAIL_TRUSTED_DOMAINS=example.com` to accept a signed SES receipt reporting passing SPF and DMARC when its SMTP sender matches the outer MIME From. With an approved relay, configure `INBOUND_EMAIL_RELAY_SECRET` and have it send `X-Outline-Verified-Mailbox` and `X-Outline-Relay-Signature`. Sign the exact mailbox header, a zero byte, and the exact SNS body with HMAC-SHA256.

For SES S3 mode, set `INBOUND_EMAIL_SES_BUCKET=outline-inbound-mime` and `INBOUND_EMAIL_SES_PREFIX=receipts/`. Grant the Outline AWS identity `s3:GetObject` for this bucket and prefix. For an approved self-hosted relay serving the same object references, set `INBOUND_EMAIL_STORAGE_ORIGIN=https://mail-storage.example.com` and `INBOUND_EMAIL_STORAGE_TOKEN` to the relay's scoped bearer credential. The relay serves the raw MIME at `/<bucket>/<object-key>`. [SNS signature verification](https://docs.aws.amazon.com/sns/latest/dg/sns-verify-signature-of-message.html) · [SES notification fields](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-notifications-contents.html)

For Mailgun, set `INBOUND_EMAIL_PROVIDER=mailgun`, `INBOUND_EMAIL_DOMAIN=inbound.example.com`, `INBOUND_EMAIL_MAILGUN_SIGNING_KEY`, and `INBOUND_EMAIL_RELAY_SECRET`. Use `forward("https://relay.example.com/outline/raw-mime")` or `store(notify="https://relay.example.com/outline/stored")` to send the provider callback to the trusted relay. The relay verifies the provider submission and per-mailbox entitlement, then forwards URL-encoded `timestamp`, `token`, `signature`, `recipient`, `verified-mailbox`, and `body-mime` fields. For storage notifications it sends `message-url` in place of `body-mime`. Send the lowercase hex HMAC-SHA256 of the complete submitted form in `X-Outline-Relay-Signature`. Keep immutable multipart or stored MIME bytes intact when adapting the provider's request. For stored receipts from the regional Messages API, use the provider origin, set `INBOUND_EMAIL_STORAGE_AUTH=mailgun-basic`, and use a key authorized to read the stored messages as the storage token. Use `bearer` for an approved relay serving raw MIME.

To copy images from an internal HTTPS service, explicitly include its origin in `INBOUND_EMAIL_IMAGE_ORIGINS`. Redirects are evaluated independently. If a submission produces no page, check workspace availability, the current address, and the delivery log. A matching From without authenticated mailbox entitlement is recorded as an unknown sender. A temporary receipt failure returns 503 and can be retried with the same provider request.

Once DNS and provider prerequisites are ready, start a timer before applying Outline's configuration. Start the web and worker services, enable a collection address, submit one message from an eligible account, and stop the timer when the page appears. Repeat for each provider. Record the duration and provider mode against the ten-minute setup target.

## Implementation verification

Validated against PostgreSQL 16 and Redis 7. All six inbound-email migrations applied, rolled back, and reapplied. The targeted regression run passed 493 tests across collection, comment, attachment, event, document command, converter, local storage, MCP attachment, heading, and inbound email suites. The seven inbound tests also passed with an active Hocuspocus room subscribed to Redis for the append exercise.

The inbound fixtures cover signed SES inline delivery, authenticated Mailgun raw delivery, invalid auth, durable retries, address revocation before processing, Message-ID deduplication and retained keys after history expiry, protected original and PDF downloads, viewer attribution, confirmation suppression after access loss, concurrent appends using ID and slug, and cleaned replies reopening a resolved thread. Append verification reads both the persisted Yjs state and the active collaboration room. The workspace can set `preferences.inboundEmailTimeZone` through the existing team update RPC. Appends use UTC when the preference is unset.

TypeScript, lint, the backend build, and the Vite production build completed. Lint reported existing repository warnings and Vite reported large chunks.

Live SES subscription, S3 and relay retrieval, Mailgun forwarding and stored retrieval, SMTP delivery and uncertain acceptance, permitted internal image retrieval, and browser or mobile verification require configured test providers, a publicly reachable HTTPS callback, DNS and credentials, a trusted mailbox relay or sending domain, and a reachable image and SMTP test service. These live checks and the measured provider setup durations were outside this local fixture run.

For rollout metrics, set `INBOUND_EMAIL_GA_DATE` to the actual launch date in UTC. The worker reports adoption and unique final outcomes over the first 60 days and counts email replies among thread replies in notification-enabled workspaces over the first 90 days. Workspace activity is based on the stored last-active timestamp.
