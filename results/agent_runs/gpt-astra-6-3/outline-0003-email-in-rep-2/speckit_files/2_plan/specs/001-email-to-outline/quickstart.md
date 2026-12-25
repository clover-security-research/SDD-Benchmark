# Validation after implementation

Use an isolated development instance with a supported Node version, Yarn, PostgreSQL, Redis, private storage, test SMTP inbox, public HTTPS webhook and a verified inbound subdomain. Prepare a manager, creator, viewer, permitted commenter and unrelated account. Configure development database and secrets using .env.sample. Use separate test database credentials.

```sh
yarn install --immutable
yarn db:migrate
yarn dev:watch
```

Ensure worker and cron services run alongside web and collaboration. In a second shell after implementation run the proposed focused suites and type check.

```sh
yarn test server/routes/api/collectionEmails/collectionEmails.test.ts
yarn test server/queues/tasks/ProcessEmailTask.test.ts
yarn test server/routes/email.test.ts
yarn tsc
```

Run each walkthrough on a fresh instance. Time configuration through first visible page, targeting under ten minutes with prerequisites ready. Configuration names below are proposed.

## Amazon SES

1. Set EMAIL_INBOUND_PROVIDER=ses and EMAIL_INBOUND_DOMAIN to the receiving domain. Configure regional SNS topic ARNs, private S3 bucket/prefix mappings and a service role limited to required reads. Configure the trusted sender assertion issuer and verification key.
2. Route domain MX to SES receiving endpoints. Activate receipt rules for the domain. Use SNS raw message delivery via the SES SNS action with base64 encoding for small test mail, then test an S3 action with SNS notification for larger mail. Use storage for mixed sizes unless upstream routing separates sizes. Keep the SNS HTTP envelope enabled.
3. Subscribe HTTPS /hooks/email/ses in each approved region. Confirm automatic subscription and send the capture fixture below. Compare decoded originals byte for byte at and below 150 KB and above via storage. Switch to secondary routing and redeliver the same Message-ID. Expect one filing.

## Mailgun

1. Set EMAIL_INBOUND_PROVIDER=mailgun and EMAIL_INBOUND_DOMAIN. Configure the webhook signing key, regional API credentials and approved storage origins separately. Configure trusted sender verification as above.
2. Point MX at the configured receiving region. Create a recipient route for the domain using store with notification to HTTPS /hooks/email/mailgun. Send the capture fixture and compare stored raw MIME with the original download.
3. Repeat with the other regional endpoint and an explicitly mapped private relay using MinIO credentials scoped to its bucket. Replay authenticated deliveries at 24 hours and just beyond. Only the former is eligible for deduplication and processing.

## Acceptance checks

Use [contracts](contracts/intake.md) and [state transitions](data-model.md) as expected results.

- Enable twice, copy as viewer on mobile and desktop, verify management denied. Forward a prefixed subject, table, list, link, inline and remote images and PDF. Remove remote source. Check one published page, durable copies, attribution, one confirmation and live activity. Repeat with viewer, blank subject, attachment-only mail, oversized file and unavailable image. Revoke page access and retry saved original, thumbnail and file URLs. Expect zero bytes disclosed.
- Pause workers, enqueue mail, rotate or disable, resume and verify Address turned off. Remove owner creation rights and compare delegated failure with direct success. Disable workspace intake and verify discovery, processing and new reply headers stop.
- Without a collection address, reply to a forwarded mention as a different authorized commenter. Verify root token consistency, stripped text, reopening and ordinary subscriber notifications. Repeat after revocation and with empty, automated and invalid replies. Expect no mutation.
- Append via both slug and short ID across collections as viewer while editing live. Reload and decode persisted Yjs state. Verify both dated sections, editor changes, trailing paragraph, files, prior paragraph confirmations and unchanged sharing. Compare private, foreign, archived, deleted and missing targets for identical fallback.
- Exercise approved forwarding with failed checks, missing or multiple From, suspended users, invalid provider proof and unapproved destinations. Assert no unauthorized retrieval or content. Race duplicate deliveries, simulate queue outage, exhaust three retries and interrupt confirmation. Verify one contribution at most, terminal reasons and no duplicate confirmation. Advance clock 30 days and verify manager logs expire while authorized originals remain.
- Inspect metrics for median receipt-to-visible under 30 seconds and fewer than 1% failed distinct valid deliveries, excluding intentional drops from failure counts. Require zero duplicates or disclosures. Observe five partner participants attempting capture, append or reply. At least four must finish unaided and correctly explain placement and attribution.
