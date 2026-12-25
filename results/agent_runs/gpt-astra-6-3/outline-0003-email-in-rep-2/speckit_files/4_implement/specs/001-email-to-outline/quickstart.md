# Validation after implementation

Use an isolated development instance with a supported Node version, Yarn, PostgreSQL, Redis, private storage, test SMTP inbox, public HTTPS webhook and a verified inbound subdomain. Prepare a manager, creator, viewer, permitted commenter and unrelated account. Configure development database and secrets using .env.sample. Use separate test database credentials.

```sh
yarn install --immutable
yarn db:migrate
yarn dev:watch
```

Ensure worker and cron services run alongside web and collaboration. In a second shell after implementation run the focused suites and type check.

```sh
yarn test server/routes/api/collectionEmails/collectionEmails.test.ts
yarn test server/queues/tasks/ProcessEmailTask.test.ts
yarn test server/routes/email.test.ts
yarn tsc
```

## Provision the trusted gateway

Use a dedicated receiving subdomain. Configure SMTP for outbound mail and HTTPS for callbacks. All web, worker and cron processes need the same single-line JSON environment variable `EMAIL_INTAKE`. Leave it unset to disable intake. Use separate random secrets of at least 32 characters for the stable receipt digest and each sender issuer. Store them in the deployment secret manager. Keep the digest key stable across restarts, failover and rollback. On cloud deployments add the allowed workspace UUIDs in `cloudTeams`. The workspace switch defaults on for eligible teams.

The gateway must authenticate the sender before forwarding. Remove every inbound X-Outline-Identity field, including folded continuations. Require one verified From mailbox, emit a stable Message-ID, finalize the CRLF MIME bytes, and send one signed copy per delivered envelope recipient. Do not rewrite the signed bytes afterwards. For Exchange, restrict the connector to authenticated tenant submissions and validate Send As. For Google Groups, verify the original author's authenticated account before expansion and exclude automated digests. For a shared mailbox, require Send As authorization and match the shared mailbox to an active Outline account. A list address or passing mail check alone does not identify a person.

Use this Node example at the final trusted hop. The gateway supplies the verified mailbox and the SMTP envelope recipient with only its domain lowercased. The timestamp is a decimal string. Ordinary provider transit headers can be prepended afterwards.

```js
import { createHash, createHmac } from "node:crypto";

function attest(original, mailbox, recipient, key) {
  const issuer = "gateway";
  const timestamp = String(Math.floor(Date.now() / 1000));
  const digest = createHash("sha256").update(original).digest("hex");
  const fields = [issuer, timestamp, mailbox.toLowerCase(), recipient, digest];
  const mac = createHmac("sha256", key).update(JSON.stringify(fields)).digest("hex");
  return Buffer.concat([
    Buffer.from(`X-Outline-Identity: ${issuer} ${timestamp} ${mac}\r\n`),
    original,
  ]);
}
```

Prepare the DNS zones, verified provider account, credentials, gateway and running Outline installation before timing. Use one of the following JSON configurations, replacing all placeholders. Start the timer at configuration and stop when a second reader sees the published page. Record the actual elapsed time separately for each provider.

## Amazon SES

```json
{"provider":"ses","domain":"in.example.org","digestKey":"<stable-independent-digest-secret>","issuers":{"gateway":"<independent-gateway-signing-secret>"},"regions":[{"topic":"arn:aws:sns:us-east-1:123456789012:outline","bucket":"outline-inbound-east","prefix":"incoming/","accessKeyId":"<read-only-key-id>","secretAccessKey":"<read-only-regional-secret-access-key>"}]}
```

1. Minutes 0–3. Verify the receiving domain in each region. Route MX to the gateway and configure its next hop to the regional inbound SES endpoint, such as `inbound-smtp.us-east-1.amazonaws.com`. Restrict each topic to the receipt rule and each storage identity to GetObject in the listed prefix. Add a separate region entry for failover. Restart Outline services with the JSON above.
2. Minutes 3–6. Activate an SES receipt rule with base64 SNS action for messages up to 153,600 decoded bytes. For larger or mixed mail use the S3 action with topic notification and private storage. Subscribe `https://outline.example.org/hooks/email/ses` with the SNS envelope enabled. Check automatic confirmation. Confirm that SNS signing certificates and confirmation links belong to the configured region.
3. Minutes 6–10. In Settings → Features check Email to Outline. In a collection menu open Email to collection, choose Enable and copy the address. Send “Fwd: Launch notes” through the gateway from a reader, check Recent messages and open the published page as another reader. Compare the original download with the stored bytes. Replay the same Message-ID through the second region. Expect one page. Test the inline boundary and route the next byte through S3.

## Mailgun

```json
{"provider":"mailgun","domain":"in.example.org","digestKey":"<stable-independent-digest-secret>","issuers":{"gateway":"<independent-gateway-signing-secret>"},"signingKey":"<mailgun-http-webhook-signing-key>","stores":[{"prefix":"https://storage-us-east4.api.mailgun.net/v3/domains/in.example.org/messages/","apiKey":"<regional-read-key>"}]}
```

1. Minutes 0–3. Configure the gateway MX and its onward route to the receiving region’s Mailgun MX hosts. Use the exact regional storage URL prefix issued for this domain. Add a store entry per additional US or EU endpoint, with its own API key. Restart services.
2. Minutes 3–6. Configure a catch-all domain route with store and notify to `https://outline.example.org/hooks/email/mailgun`. Submit URL-encoded timestamp, token, signature, recipient and message-url. The storage service must return JSON with body-mime and authenticated recipient or recipients. A verified gateway assertion bound to the stored sender and recipient is also accepted. Use the HTTP signing key only for webhook HMAC. Storage reads use HTTPS Basic authentication as api with the regional key.
3. Minutes 6–10. Check the Features switch. Enable intake in the collection menu. Send “Re: Launch notes” with a file as an eligible viewer. Check the published page, sender credit, confirmation and original. Retry the identical webhook at 24 hours and one second later. Only the first is eligible. Reuse of a token for a different payload must fail.
4. For a private MinIO-backed relay, use a store such as `{"relayPrefix":"https://storage.example.org/messages/","prefix":"https://relay.example.org/outline/","privateIPs":["10.1.2.3"],"apiKey":"<relay-only-key>"}`. The relay maps the suffix to its scoped bucket key and returns the same authenticated JSON. Keep MinIO credentials on the relay. Use a separate `images` array of HTTPS prefix and privateIPs grants for internal images. Never send storage credentials to image hosts. Public images use standard HTTPS. No redirects are followed.

The default limits are `maxBytes=26214400`, `maxParts=100` and `maxDepth=12`. The workspace upload limit applies to individual files. Staging and permanent bytes reside in private PostgreSQL bytea columns. Include them in storage sizing and encrypted backups. Staging is cleared with the terminal outcome. Failed transactions leave no detached uploads. Permanent objects follow the document through soft deletion and revision retention until permanent removal.

## Acceptance checks

Use [contracts](contracts/intake.md) and [state transitions](data-model.md) as expected results.

- Enable twice, copy as viewer on mobile and desktop, verify management denied. Forward a prefixed subject, table, list, link, inline and remote images and PDF. Remove remote source. Check one published page, durable copies, attribution, one confirmation and live activity. Repeat with viewer, blank subject, attachment-only mail, oversized file and unavailable image. Revoke page access and retry saved original, thumbnail and file URLs. Expect zero bytes disclosed.
- Pause workers, enqueue mail, rotate or disable, resume and verify Address turned off. Remove owner creation rights and compare delegated failure with direct success. Disable workspace intake and verify discovery, processing and new reply headers stop.
- Without a collection address, reply to a forwarded mention as a different authorized commenter. Verify root token consistency, stripped text, reopening and ordinary subscriber notifications. Repeat after revocation and with empty, automated and invalid replies. Expect no mutation.
- Append via both slug and short ID across collections as viewer while editing live. Reload and decode persisted Yjs state. Verify both dated sections, editor changes, trailing paragraph, files, prior paragraph confirmations and unchanged sharing. Compare private, foreign, archived, deleted and missing targets for identical fallback.
- Exercise approved forwarding with failed checks, missing or multiple From, suspended users, invalid provider proof and unapproved destinations. Assert no unauthorized retrieval or content. Race duplicate deliveries, simulate queue outage, exhaust three retries and interrupt confirmation. Verify one contribution at most, terminal reasons and no duplicate confirmation. Advance clock 30 days and verify manager logs expire while authorized originals remain.
- Inspect metrics for median receipt-to-visible under 30 seconds and fewer than 1% failed distinct valid deliveries, excluding intentional drops from failure counts. Require zero duplicates or disclosures. Observe five partner participants attempting capture, append or reply. At least four must finish unaided and correctly explain placement and attribution.

## Rollout and recovery

- January 18, 2027. Limit cloudTeams to the approved design partners. Enable the receiving gateway for capture and reply traffic only. Check the workspace switch, address lifecycle and sender attribution with the partner manager.
- February 12. Permit page suffixes at the gateway and introduce managers to Recent messages. The workspace switch controls all intake together. Use a staged release if diagnostics must be unavailable before this milestone.
- March 12. Freeze changes and review replay, access, latency and adoption evidence. April 6 is the target for general availability, subject to acceptance.
- For a planned rollback, pause upstream forwarding while preserving provider queues. Leave workers, cron, configuration and SMTP running until received deliveries and pending confirmations drain. For emergency suspension disable the workspace switch immediately. Reconcile uncertain confirmations with SMTP records before any manual resend. Keep the schema, receipt key and authorized download handler deployed. Do not reverse the migration on a populated instance. Resume with the same issuer keys, domain and receipt digest key.

Use the hourly cron registry for recovery and expiry. A lease lasts five minutes. Transient errors retry after one, five and fifteen minutes. An abandoned SMTP send becomes uncertain after fifteen minutes at the next sweep. A 30-day read cutoff applies even before physical cleanup. Use the provider and status tags on outline.intake.outcome, rank dropped reasons by count and correlate log entries by keyed request and message IDs. Never put subjects, raw mail or signed URLs into metric tags.

## Measurement and rehearsal record

- SC-001. On day 60 after general availability, divide distinct active cloud teams with at least one active collection generation and enabled intake by all active cloud teams in the same reporting window. Deduplicate teams, exclude suspended and deleted teams and use the established cloud activity definition. Target at least 25%.
- SC-002. Check the median of outline.intake.visible_ms, measured through the content commit. Compare provider timestamps and visibility in a second reader session to include webhook transit and live delivery. Target under 30 seconds. Local PostgreSQL fixtures establish successful publication. They cannot establish production latency.
- SC-003. On day 90, use durable comments.create events for notification-enabled workspaces joined to comments with a parent. Divide distinct reply IDs with data.source equal to email by all distinct reply IDs in the same window. Exclude root comments. Target at least 15%. Retain aggregate counts beyond diagnostic expiry.
- SC-004. Divide failed by all terminal outcomes in outline.intake.valid_terminal, grouping by provider and reporting intentional drops separately. The local test injected four processing failures and verified a terminal failure with staging cleared. An operational sample is still required for the under-1% target.
- SC-005. Local fixtures exercised a signed SNS subscription and stored Mailgun retries with mocked network responses. Both fresh-account walkthroughs, regional failover, actual DNS transit and the under-ten-minute operator timings remain external acceptance checks.
- SC-006. Five unaided partner sessions remain outstanding. Record task, completion, expected destination and interpretation of sender versus actor. Require at least four successful sessions.
- SC-007. Local integration tests raced receipt and worker calls, checked one filing, decoded the persisted collaborative append, reopened the thread, compared originals byte for byte, checked range access before and after revocation, raced confirmation claims, reconciled an abandoned send and purged diagnostics without losing the original. No duplicate content or unauthorized bytes were observed in these fixtures. Repeat using live providers, an SMTP inbox and two browser sessions on desktop and mobile before rollout.

## Local validation on December 24, 2026

The migration ran against a disposable PostgreSQL database with Redis on loopback. The three feature files passed nine tests. The first-editor check held the initialization transaction open, observed the append waiting in PostgreSQL and decoded the saved Yjs state after commit. The focused run including comments, revisions, collaboration and base email covered 82 tests. A separate 687-test regression run passed for collection, team and document APIs, collection policies, subscriber notifications and WebSockets. Those processor suites exercise the common delivery paths. Live subscriber and browser observations remain part of the external rehearsal.

Yarn type checking, changed-file type-aware Oxlint, formatting, server compilation and Vite production build passed. The provider tests use generated signing keys and mocked certificate, storage and confirmation responses. No external provider, partner or production KPI results are claimed.
