# Validation after implementation

Use a disposable checkout with supported Node, Yarn, Docker, private storage, outbound SMTP capture, an inbound domain with working DNS and a test workspace. Configure local database and Redis URLs from .env.development and provide development secrets. Use a separate migrated test database for Vitest.

```sh
yarn install --immutable
docker compose up -d postgres redis
yarn db:migrate
yarn build
yarn dev
```

In another terminal run the proposed focused tests and existing regressions.

```sh
yarn test server/queues/tasks/InboundEmailTask.test.ts
yarn test server/routes/api/collectionEmails/collectionEmails.test.ts
yarn test server/routes/api/comments/comments.test.ts
yarn test server/commands/documentUpdater.test.ts
yarn tsc
```

## Provider walkthroughs

Time each separately from an unconfigured instance. Use the [provider contract](contracts/providers.md) and proposed environment keys INBOUND_EMAIL_DOMAIN and INBOUND_EMAIL_PROVIDER. Verify intake stays unavailable with incomplete configuration. Restart web and worker services after configuration.

1. **SES** — Select ses. Configure permitted SNS topics, receipt regions and private S3 bucket/prefix with scoped reads. Point inbound MX to SES and activate a domain receipt rule. Subscribe the HTTPS SES hook to the trusted topic and check automatic confirmation. Test inline SNS delivery with a small notice. Switch to an S3 receipt action with SNS notification and send a larger notice. Verify equivalent formatting and one page per message. Exercise failover and all three partitions with signed fixtures.
2. **Mailgun** — Select mailgun. Configure the domain’s receiving MX, signing key, regional retrieval credentials and allowed storage origin. Route domain mail to the HTTPS Mailgun hook with raw MIME or use store-and-notify. Verify both paths preserve the original. Test regional and approved relay storage with fixtures. Reject future, expired and altered proofs and accept a retry exactly 24 hours old.

For each provider enable intake as a manager, copy the address and forward a notice from an active account. Repeat via a Google Group and an Exchange shared mailbox transport rule preserving the intended single From and exact envelope destination including plus tags. Match the shared mailbox to an active account if it sends as itself. Check failed and unreported verdicts remain visible. Target first filing in under ten minutes per guide.

## Acceptance checks

- Compare reader and manager menus with [application contract](contracts/application.md). Rotate, disable and switch off while jobs wait. Confirm retired addresses stay inactive after re-enabling. Check unknown, suspended, ambiguous and unauthorized senders leave no files or confirmations.
- Send HTML with table, links, CID and remote images, PDF at the limit and an oversized file. Check formatting, warnings, title, attribution and mobile original. Repeat as a guest with plain text and then revoke the manager’s creation right. Expect delegated creation then failure. Remove page access and verify every saved file and preview URL denies access, including after history expiry.
- Append to another readable collection by short ID and slug during a live edit. Race duplicate deliveries and first-editor initialization. Reload and decode Y.js state. Expect prior edits, one section and confirmation per distinct message, correct preceding paragraph and unchanged sharing. Compare fallback for missing, foreign and inaccessible targets. Force SMTP failure and check publication count.
- Reply on mobile to a resolved thread and forward a mention to another commenter. Verify shared address, actual author, reopened thread, clean text and subscriber notifications. Repeat with only quotes, a deleted root, revoked rights and auto-replies. Expect no mutations.
- Simulate storage outage, queue dispatch failure and worker restart. Verify [retry and retention rules](data-model.md), manager-only history and expiry. Test disallowed redirects and bounded reads. Confirm logs include provider request/message IDs where present and exclude bodies, tokens and credentials.

## Release measurements

Track provider received, filed and dropped counts, top drop reasons and median processing time. Measure median receipt-to-new-page below 30 seconds and terminal failures below 1% of distinct valid-address deliveries including intentional drops in the denominator, reporting drops separately. At GA +60 days measure active cloud teams with an enabled address (≥25%). At +90 days measure email replies among all comment replies in notification-enabled teams (≥15%). Require unassisted completion of running log, group forwarding, private images, viewer capture and mobile reply with correct attribution, destination and zero unauthorized reads.
