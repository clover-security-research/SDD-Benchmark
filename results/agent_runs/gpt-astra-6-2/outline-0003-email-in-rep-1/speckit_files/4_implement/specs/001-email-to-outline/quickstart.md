# Validate Email to Outline

Run these scenarios on a disposable instance after implementation. Use the Node version in `.nvmrc`, Corepack, Docker, local Outline sign-in and a test SMTP destination. Provider smoke tests need an inbound subdomain, receiving-enabled provider account, public HTTPS callback and DNS access. Use [mail contracts](contracts/mail.md) for callback paths, routing and trust requirements.

## Start the application

From the repository root, supply the normal development secrets and file-storage configuration in the local environment. Match the PostgreSQL and Redis URLs to the Compose ports. Keep the worker, web, cron and collaboration services running.

```sh
corepack enable
yarn install --immutable
docker compose up -d postgres redis
NODE_ENV=development yarn db:migrate
yarn dev:watch
```

Use a separate test database matching `.env.test` for Vitest. With the test database created and migrated, run the existing regression anchors and each collocated inbound-email suite added by implementation.

```sh
yarn test server/converters/DocumentConverter.test.ts server/commands/documentCreator.test.ts server/commands/documentUpdater.test.ts
yarn test server/policies/collection.test.ts server/policies/document.test.ts
yarn tsc
```

Create Operations, a second collection with a vendor log, a manager, a page creator, a reader who can comment, and an unrelated account. Give the reader read-only access to the log. Enable workspace email and generate an Operations address. Use an authenticated test mailbox for each eligible sender.

## Amazon SES walkthrough

1. Select SES and the receiving domain. Configure the exact permitted topic ARN, region/partition, storage bucket and inbound key prefix. Grant narrowly scoped read access and configure the authorized sender-evidence source described in the mail contract.
2. Verify the domain, publish the regional SES inbound MX and activate a receipt rule for it. Configure S3 delivery with notification to the permitted SNS topic. Subscribe the instance’s SES HTTPS handler. Check that the authorized subscription confirms automatically.
3. Time a first filing using the procedure below. Send a message over 150 KB via storage. Separately exercise inline delivery with a small message using an SNS receipt action with base64 encoding. Repeat against the configured failover region and check that both paths preserve original bytes.

## Mailgun walkthrough

1. Select Mailgun and the receiving domain. Verify the domain and inbound MX in the chosen region. Configure the signing key, approved regional storage origin, least-privilege retrieval credential and trusted sender-evidence source.
2. Create an incoming recipient route for the domain with the store action notifying the Mailgun HTTPS handler. Deliver a multipart message, verify provider storage retrieval, then trigger redelivery. Check for a single filing. Run the self-hosted relay variant using its own approved endpoint and credentials.
3. Time first filing separately for this walkthrough. Both providers should reach a page within ten minutes of starting setup with account and domain ready. Exercise a valid 24-hour retry with a controlled clock and reject an older callback.

## Acceptance checks

| Action | Expected observation |
| --- | --- |
| From a phone forward a table, inline image, linked image and price list. Include a file exactly at the workspace limit, one larger, and an unavailable image. | One published top-level page retains the subject prefixes, ordering and actual sender. Files at the limit work. The receipt links to the page and lists omissions. Download the original on mobile and compare bytes with the provider fixture. |
| Repeat as the reader, then try plain text with blank lines, attachment-only mail and a blank subject. | Reader attribution and enabling-manager filing actor are distinct. Paragraphs and files survive. Blank subject becomes “Untitled email”. Losing the manager’s delegation rights prevents subsequent delegated filings. |
| Copy an original, file and preview URL. Revoke page access, then reopen each in a fresh request. | Every read requires current access. The same user can still open assets for pages they retain access to. |
| Send to short-ID and full-slug variants across collections. Send two concurrent appends during a live editor change. Try an unreadable, foreign and missing ID. | Both complete dated sections and the live change survive a reload. Each append receipt contains the preceding paragraph when eligible. All unavailable targets produce the ordinary new-page receipt without target details. |
| Reply to comment, reply and mention mail from mobile. Forward a notification to another eligible user. Reply to a resolved thread with a signature and history. Repeat with quote-only text, a deleted thread and a user barred from commenting. | Nonempty replies appear once under the actual replier, reopen the thread and notify subscribers. Empty or unauthorized replies and deleted threads cause no mutation. |
| As reader and manager inspect the menu, Overview and Recent messages. Rotate, send to the old address and its suffix, disable the new address, then disable the workspace feature with work queued. | Only readers discover an active address. Only managers/admins manage it or see recent deliveries. Retired routes and queued work respect disablement. New notifications omit inbound Reply-To. |
| Replay one authenticated message concurrently, restart workers after mutation, interrupt queue publication and inject transient retrieval failures. Advance the clock past retention. | One mutation, file set and receipt per destination. Three increasing retry delays precede terminal Failed. Counters and manager history distinguish success, unknown sender, access denial and retired addresses. History expires at 30 days while accessible originals survive. |
| Remove the manager’s cross-collection page access. Inspect history, event payloads and receipts after recipient access changes. | Manager-visible links and excerpts use current permissions. Restricted logs correlate deliveries by provider request ID and message ID without message contents or credentials. |

Record provider, elapsed setup time, median receipt-to-publication and distinct Failed/valid-message ratio. Review the [data model](data-model.md) for durable checkpoints when diagnosing discrepancies.

## Local implementation verification

Signed HTTP notifications passed through the Koa routes, PostgreSQL inbox, filing worker and receipt outbox. Each message was replayed. Tests used local Redis and HTTP fixtures for provider, private storage, identity evidence and receipt services. A snapshot of three distinct messages per provider gave the following medians.

| Source | Address enabled to publication | Provider receipt to publication | Terminal failures / distinct messages to valid addresses |
| --- | ---: | ---: | ---: |
| SES | 0.272 s | 0.262 s | 0 / 3 |
| Mailgun | 0.273 s | 0.968 s | 0 / 3 |

The address measurement starts after fixture infrastructure exists. Live operator setup times for SC-005, production latency and failure rates, and the physical mobile mail client walkthrough remain unmeasured. Live verification requires a receiving domain, provider accounts, configured identity evidence and receipt services, and a mobile mailbox. Automated checks cover the association between each appended heading and its original-message action, concurrent edits, current authorization, queued-work pause, retention and replay.

For SC-001, sample the daily enabled-cloud-workspaces gauge divided by active-cloud-workspaces through day 60 after general availability. Both use nondeleted cloud workspaces active in the previous 30 days. The numerator additionally requires effective enablement and an active address on a surviving collection. For SC-003, sum committed comment replies tagged with source email and divide by all source-tagged replies from general availability through day 90. Count replies where outbound notification email is configured, independent of the individual replier’s subscription. Count each terminal delivery identity once when calculating the failure ratio. Use the publication latency histogram for SC-002. These observation windows begin at general availability.
