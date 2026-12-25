# Validation after implementation

Use a disposable checkout with supported Node, Yarn, Docker, private storage, outbound SMTP capture, an inbound domain with working DNS and a test workspace. Configure local database and Redis URLs from .env.development and provide development secrets. Use a separate migrated test database for Vitest.

```sh
yarn install --immutable
docker compose up -d postgres redis
yarn db:migrate
yarn build
yarn dev
```

In another terminal run the focused tests and existing regressions.

```sh
yarn test server/queues/tasks/InboundEmailTask.test.ts server/converters/InboundEmailConverter.test.ts server/routes/inbound/ses.test.ts
yarn test server/routes/api/collectionEmails/collectionEmails.test.ts
yarn test server/routes/api/comments/comments.test.ts
yarn test server/commands/documentUpdater.test.ts
yarn tsc
```

## Provider walkthroughs

Use a dedicated receiving subdomain, for example `in.example.org`. Set `INBOUND_EMAIL_DOMAIN=in.example.org` and configure outgoing SMTP including `SMTP_FROM_EMAIL`. Keep the same durable `SECRET_KEY` on web and worker instances and protect database backups. Inline originals and copied images are encrypted in PostgreSQL. Plan for base64 overhead and the 32 MiB message ceiling. Set `FILE_STORAGE_IMPORT_MAX_SIZE` high enough for the encoded original, including MIME overhead. Individual files use `FILE_STORAGE_UPLOAD_MAX_SIZE`. Keep the database and Redis private. Run hourly cron for queue recovery and expiry. Use a test SMTP inbox before production.

Terminate HTTPS at Outline or an authenticated reverse proxy. Strip client-supplied forwarding and ingress headers. Only enable trusted proxy headers behind that boundary. Restrict sender spoofing at the mail gateway. A provider delivery signature attests to transport, not the owner of From. Do not grant open posting to lists that forward here.

### Amazon SES

1. Verify the receiving domain and publish its DNS verification records. In a supported receiving region, set MX priority 10 to the SES inbound endpoint supplied for that region. Create a private S3 bucket and `incoming/` prefix. Permit the receipt rule to write there and give the Outline identity only GetObject under that prefix. Add scoped KMS permissions only when required.
2. Set `INBOUND_EMAIL_PROVIDER=ses`, `INBOUND_SES_BUCKET`, `INBOUND_SES_PREFIX=incoming/`, `INBOUND_SES_ACCESS_KEY_ID` and `INBOUND_SES_SECRET_ACCESS_KEY` through the secret manager. Set `INBOUND_SES_TOPICS` to comma-separated full topic ARNs, e.g. `arn:aws:sns:us-east-1:123456789012:incoming,arn:aws:sns:us-west-2:123456789012:incoming`. Use one account and partition. Limit publishing to SES for the intended rules. Configure failover DNS and equivalent receipt rules for every listed region. An S3 action must use the authorized bucket in the selected region.
3. Commercial and GovCloud topics use `aws` and `aws-us-gov` respectively and regional SNS hosts under amazonaws.com. China uses `aws-cn` and amazonaws.com.cn. Supply base64-encoded PEM intermediates in `INBOUND_SES_CERT_CHAIN` if the SNS signing certificate response omits them. For isolated development only, `INBOUND_SES_LOCAL_ENDPOINT=http://127.0.0.1:4566` directs SNS and path-style S3 to a loopback emulator. Use disposable credentials. Local signatures are still required.
4. Restart workers and web. Subscribe `https://outline.example.org/hooks/inbound/ses` to each topic using standard SNS JSON envelopes. Check subscription confirmation. Activate a domain-wide receipt rule with an SNS action and Base64 encoding for a small test message. For production use an S3 action with SNS notification for larger mail. Verify a stored test as well as the inline test. Avoid overlapping rules.

### Mailgun or a compatible relay

1. Verify the domain in the selected region and publish both receiving MX records from the provider dashboard. Set `INBOUND_EMAIL_PROVIDER=mailgun`. Put the webhook signing key in `INBOUND_MAILGUN_SIGNING_KEY`. Generate a separate random `INBOUND_MAILGUN_INGRESS_SECRET`. Configure a gateway that authenticates the provider or trusted relay, removes any incoming X-Inbound-Secret, and adds its own matching X-Inbound-Secret. Block direct access to the upstream endpoint.
2. Route matching recipients on the receiving subdomain to the gateway. Use a raw MIME forwarding endpoint ending in /mime and proxy the unchanged POST to `https://outline.example.org/hooks/inbound/mailgun`. Preserve timestamp, token, signature, recipient and body-mime. Use a binary multipart file for non-UTF-8 originals. Forward only trusted verdict fields X-Mailgun-Spf, X-Mailgun-Dkim and X-Mailgun-Dmarc. Synchronize clocks. Proofs expire after 24 hours.
3. For store-and-notify, supply a restricted `INBOUND_MAILGUN_API_KEY` and set `INBOUND_MAILGUN_STORAGE_URL` to the exact HTTPS origin and account-specific path prefix in the provider's message-url. Match the selected US or EU storage host. Never configure the origin root. For MinIO use a dedicated HTTPS relay path such as `https://relay.example.org/accounts/outline/messages/`. The relay must validate Basic credentials for user api, map only that prefix to the private bucket, and return raw MIME directly. Keep the MinIO credentials on the relay. Redirects are rejected.
4. Restart workers and web. Test raw delivery, then store-and-notify. Verify an identical retry produces no second page. A changed signed payload with the same token should receive 403.

### Forwarding and first filing

Enable Email to Outline under Settings → Features. Choose the collection menu → Email to collection → Enable. Copy the mailbox and send a notice from a signed-in workspace account. Check Recent messages, page formatting, sender, original download and receipt. Repeat with a ten-character page URL ID inserted after a plus before @. Preserve case. For approved self-hosted image servers set e.g. `INBOUND_EMAIL_IMAGE_HOSTS=images.example.org=10.2.0.0/16`. Both the exact host and resolved private subnet must match.

For Google Groups add the mailbox as a forwarding recipient, restrict posting and preserve the original single From. For Exchange configure a shared mailbox transport redirect to the exact recipient instead of wrapping the message in a new forward. If it sends as the shared mailbox, match that address to an active workspace account. Verify the envelope retains plus tags after forwarding. Compare failed and missing verdicts with Recent messages. Reject unauthorized posting upstream.

## Acceptance checks

- Compare reader and manager menus with [application contract](contracts/application.md). Rotate, disable and switch off while jobs wait. Confirm retired addresses stay inactive after re-enabling. Check unknown, suspended, ambiguous and unauthorized senders leave no files or confirmations.
- Send HTML with table, links, CID and remote images, PDF at the limit and an oversized file. Check formatting, warnings, title, attribution and mobile original. Repeat as a guest with plain text and then revoke the manager’s creation right. Expect delegated creation then failure. Remove page access and verify every saved file and preview URL denies access, including after history expiry.
- Append to another readable collection by short ID and slug during a live edit. Race duplicate deliveries and first-editor initialization. Reload and decode Y.js state. Expect prior edits, one section and confirmation per distinct message, correct preceding paragraph and unchanged sharing. Compare fallback for missing, foreign and inaccessible targets. Force SMTP failure and check publication count.
- Reply on mobile to a resolved thread and forward a mention to another commenter. Verify shared address, actual author, reopened thread, clean text and subscriber notifications. Repeat with only quotes, a deleted root, revoked rights and auto-replies. Expect no mutations.
- Simulate storage outage, queue dispatch failure and worker restart. Verify [retry and retention rules](data-model.md), manager-only history and expiry. Test disallowed redirects and bounded reads. Confirm logs include provider request/message IDs where present and exclude bodies, tokens and credentials.

## Release measurements

Track provider received, filed and dropped counts, top drop reasons and median processing time. Measure median receipt-to-new-page below 30 seconds and terminal failures below 1% of distinct valid-address deliveries including intentional drops in the denominator, reporting drops separately. At GA +60 days measure active cloud teams with an enabled address (≥25%). At +90 days measure email replies among all comment replies in notification-enabled teams (≥15%). Require unassisted completion of running log, group forwarding, private images, viewer capture and mobile reply with correct attribution, destination and zero unauthorized reads.

## Deployment and recovery

1. Back up PostgreSQL and its encryption key. Apply the additive migration before deploying workers, then deploy web. The migration creates no active mailbox. Configure the shared inbound environment on both services. Verify the hourly cron endpoint schedules SweepInboundEmailTask. Staging is part of the receipt transaction, so a rollback cannot leave a detached staging object. Provider buckets need their own lifecycle rule after the retry window.
2. Set INBOUND_EMAIL_PARTNERS to comma-separated team UUIDs. Cloud capture, management and replies start January 18, 2027 UTC. Append and Recent messages open February 12. Publish both guides with general availability on April 6. Self-hosted eligibility follows complete configuration independently.
3. To roll back, close the workspace switches first and stop forwarding. Drain workers and inspect claimed confirmations. Pending jobs recheck the switch. Never reset an uncertain confirmation without independently establishing the SMTP outcome. Retain the migration, private file endpoint, encryption key and lookup digests. Older pages must continue to open. Do not roll back the schema after live intake.

## Measurement calendar

Use UTC and record the reporting cohorts at each cutoff. Exclude suspended and deleted teams. Define active as workspace activity in the previous 30 days. On June 5, 2027 (GA +60) run SC-001 on the cloud reporting database.

```sql
WITH active AS (
  SELECT id FROM teams
  WHERE "deletedAt" IS NULL AND "suspendedAt" IS NULL
    AND "lastActiveAt" >= DATE '2027-06-05' - INTERVAL '30 days'
    AND COALESCE((preferences->>'inboundEmail')::boolean, true)
), enabled AS (
  SELECT DISTINCT a."teamId" FROM "collectionEmailAddresses" a
  JOIN collections c ON c.id = a."collectionId" AND c."teamId" = a."teamId"
  JOIN active t ON t.id = a."teamId"
  WHERE a."retiredAt" IS NULL AND c."deletedAt" IS NULL AND c."archivedAt" IS NULL
)
SELECT 100.0 * (SELECT count(*) FROM enabled) / NULLIF(count(*),0) AS percent
FROM teams WHERE "deletedAt" IS NULL AND "suspendedAt" IS NULL
  AND "lastActiveAt" >= DATE '2027-06-05' - INTERVAL '30 days';
```

On July 5, 2027 (GA +90), measure SC-003 using the retained comment activity events. Count each reply once in workspaces with at least one active account receiving comment notifications.

```sql
WITH notified AS (
 SELECT DISTINCT u."teamId" FROM users u JOIN teams t ON t.id=u."teamId"
 WHERE u."deletedAt" IS NULL AND u."suspendedAt" IS NULL AND u."lastActiveAt" IS NOT NULL
 AND t."deletedAt" IS NULL AND t."suspendedAt" IS NULL
 AND COALESCE((u."notificationSettings"->>'comments.create')::boolean,true)
), replies AS (
 SELECT c.id, EXISTS (SELECT 1 FROM events e WHERE e."modelId"=c.id
 AND e.name='comments.create' AND e.data->>'viaEmail'='true') AS emailed
 FROM comments c JOIN documents d ON d.id=c."documentId"
 JOIN notified n ON n."teamId"=d."teamId"
 WHERE c."parentCommentId" IS NOT NULL AND c."createdAt">=DATE '2027-04-06'
 AND c."createdAt"<DATE '2027-07-05'
)
SELECT 100.0 * count(*) FILTER (WHERE emailed) / NULLIF(count(*),0) AS percent FROM replies;
```

For SC-002 use the p50 of outline.inbound.publication in milliseconds. Track worker time separately with outline.inbound.processing. For SC-004 divide outline.inbound.distinct with status Failed by all statuses of that counter, including Dropped. Group by provider and reason. Unknown routes use outline.inbound.dropped and do not enter that ratio. Correlate logs using keyed truncated identifiers. Do not export raw MIME, headers, or recipient addresses to analytics.

## Implementation validation on December 24, 2026

Node 24.12.0 and Yarn 4.18.0 completed an immutable install and baseline and final production builds. The migration ran, rolled back and ran again on isolated PostgreSQL development and test databases. Redis backed the replay tests. TypeScript with --noEmit, scoped Oxlint and oxfmt passed. Nine focused suites passed all 174 tests. The Vitest run reported third-party prosemirror-codemark sourcemap warnings.

```sh
yarn test server/queues/tasks/InboundEmailTask.test.ts server/routes/api/collectionEmails/collectionEmails.test.ts server/routes/inbound/ses.test.ts server/converters/InboundEmailConverter.test.ts server/storage/InboundEmailStorage.test.ts server/emails/templates/NotificationEmails.test.ts server/routes/api/teams/teams.test.ts server/routes/api/comments/comments.test.ts server/commands/documentUpdater.test.ts
```

- SC-001 and SC-003 have dated reporting queries above. Both executed on the disposable database. There is no production cohort yet.
- SC-002 and SC-004 have timing and counter instrumentation. Concurrent workers produced one page. Expired lease recovery, three increasing retry delays, terminal failure, intentional drops and duplicate suppression passed. There is no production latency or failure-rate sample yet.
- SC-005 used signed fixtures, mocked certificate key and storage responses, and a local HTTP Mailgun ingress test. Provider acceptance at the inline size boundary, rejection above it, subscription confirmation, replay checks and account path restrictions passed. No live DNS, external provider credentials or independent setup times were available.
- SC-006 has automated coverage of viewer delegation, append, forwarded sender matching, HTML/CID parsing, access-controlled downloads after history cleanup, reply stripping, reopening and single confirmation dispatch. SMTP was captured at the mailer boundary. The five unassisted design-partner sessions and physical mobile checks remain release gates. No participants or devices were available in this checkout.

The implementation stores staged MIME, durable originals and copied images in encrypted database columns. Generic Attachment records and reusable signed asset URLs are never created for these files. The authenticated file route reads the bounded original into memory and streams the result. Budget database capacity and worker memory accordingly. Task modules are discovered by the existing directory registry. The shared types barrel exports the feature types from team.ts. Workspace dates use UTC because the Team model has no time zone field.
