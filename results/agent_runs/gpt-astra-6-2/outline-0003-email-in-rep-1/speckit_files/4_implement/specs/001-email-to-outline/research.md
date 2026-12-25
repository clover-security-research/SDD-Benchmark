# Phase 0 research — Email to Outline

## SES receipt rules and regional failover

**Decision.** Support both SES receipt formats. Decode the SNS action’s base64 content for messages up to 150 KB including headers. For general-purpose intake, configure an SES S3 receipt action with an SNS notification and read the exact object via the existing AWS SDK v3 S3 client. Run the same configuration per receiving region. Configure each permitted tuple of partition, account, region, topic ARN, certificate origin, bucket, prefix and service endpoints explicitly. Check the signed envelope with a maintained SNS verifier, enforce the topic restriction and validate its receipt action before accepting a notification. Confirm an authorized subscription with the verified token and topic through the configured SNS client. Use least-privilege topic publication and object access policies.

**Rationale.** S3 supports larger messages and preserves the source bytes. Base64 preserves the source encoding. An SES SNS action alone cannot deliver large messages. Per-region configuration allows failover and approved local services without inferring trusted destinations from inbound URLs. [SES receipt actions](https://docs.aws.amazon.com/ses/latest/APIReference/API_SNSAction.html) · [SNS verification](https://docs.aws.amazon.com/en_en/sns/latest/dg/sns-verify-signature-of-message-verify-message-signature.html) · [ConfirmSubscription](https://docs.aws.amazon.com/sns/latest/api/API_ConfirmSubscription.html)

**Alternatives considered.** An instance-wide AWS hostname suffix is too broad to identify an authorized topic. Following a callback-supplied subscription URL is unnecessary. The storage walkthrough can use S3 for all message sizes and does not depend on a size-based SES rule condition.

## Mailgun stored messages and approved relays

**Decision.** Configure one receiving domain and one active provider. For Mailgun, verify the webhook using the domain’s configured webhook signing key, timestamp and token with constant-time comparison. Allow a 24-hour past window and limited future clock skew. Atomically bind a replay token to the original accepted request and result for at least the full window. Resolve the account/domain, approved regional origin and storage key before fetching through the configured Messages API with the configured API credential. Request message/rfc2822 and extract body-mime. Derive the recipient from authoritative provider envelope metadata, including Bcc or plus addressing. For a configured relay, require an authenticated manifest binding the storage reference, envelope recipient, identity evidence and message bytes or digest. Configure MinIO via its own endpoint, bucket, prefix and credentials.

**Rationale.** The Mailgun webhook signature authenticates timestamp and token. The storage URL and other form fields need independent binding to the selected account and authoritative stored event. Parsing form fields as the original would discard MIME structure. [Mailgun stored-message fields](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/storing-and-retrieving-messages) · [Raw message retrieval](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/view-stored-messages)

**Alternatives considered.** Arbitrary presigned URLs and shared credentials across Mailgun, S3 and image downloads expand credential scope. Use separate clients, exact allowed origins, bounded reads and disabled redirects for credentialed requests.

## Establishing a sender

**Decision.** Require exactly one parsed From mailbox and provider- or relay-established evidence for that mailbox. A provider receipt carrying an unverified From header proves receipt only. Accept verified origin identity where the trusted receiving service can bind it to From, or configure a trusted authenticated forwarding service that attests the originating mailbox and strips untrusted copies of its assertion. An ordinary authenticated mobile user forwarding a notice contributes as the forwarding user. Match the resulting mailbox with case-insensitive literal equality against active users scoped to the target workspace. Apply current policy under the processing transaction. Persist available SPF, DKIM and DMARC results separately as diagnostics.

**Rationale.** A missing or failed check is common after forwarding. A trusted independent assertion can still establish the mailbox. A verified webhook, shared reply address, envelope sender match or quoted author alone cannot establish control of another person’s account.

**Alternatives considered.** Requiring all three mail checks to pass breaks legitimate forwarding. Trusting arbitrary Authentication-Results or X-Forwarded headers lets external content influence attribution. When identity evidence is insufficient, record the reason and send no receipt.

## Import and protected assets

**Decision.** Stream original bytes to private storage before conversion. Use the existing mailparser dependency’s streaming parser and repository HTML import rules. Resolve CID images into position. Download linked images with a bounded unauthenticated client based on server/utils/fetch.ts, applying network policy to every resolved address and redirect. Scope self-hosted internal exceptions to operator-configured image origins and allowed networks. Limit byte counts while reading each asset and the whole message, cap part counts and drain started operations on failure. Persist deterministic part identities so crash recovery reuses staged blobs. Serve each original, file, image and preview through a destination-document policy check on every read. Disable direct public or reusable storage URLs and shared caching for these assets.

**Rationale.** Originals remain intact while converted text can be sanitized and omit unavailable or oversized parts. Source collection permissions and uploader ownership are insufficient for a contribution to a different page.

**Alternatives considered.** Rebuilding .eml from HTML and text loses headers and MIME structure. Lifetime-limited signed URLs can still work after access is revoked.

## Durable processing and receipts

**Decision.** Persist inline bytes or an authorized durable storage reference and an inbox record before acknowledging. Copy expiring Mailgun content before expiry, retaining it across worker retries. Use a unique delivery identity comprising the addressed destination including suffix and parsed Message-ID, falling back to a stable provider message/storage identity. A unique provider ingress identity handles early retries before Message-ID extraction. Enqueue from an after-commit callback and periodically dispatch pending database rows. Serialize each destination mutation in a transaction, including its delivery disposition, contribution, attachment bindings, activity and unique receipt intent. Workers claim persistent state and retry transient errors three times with increasing delays. Keep failure of downstream receipt dispatch separate from the committed document outcome.

**Rationale.** Bull scheduling and database transactions have different failure boundaries. Database uniqueness and recoverable dispatch protect against redelivery, concurrent workers and a crash between commit and enqueue. Existing server/queues/tasks/EmailTask.ts calls the template’s send method. For receipts, use a stable outgoing Message-ID and a unique persisted dispatch key. On an ambiguous transport acknowledgement, reconcile with the transport before resending. Bare SMTP cannot guarantee exactly-once mailbox delivery after a disconnect. Require idempotent submission or a relay that can resolve the dispatch key for deployments promising that guarantee.

**Alternatives considered.** Bull job IDs alone cannot atomically protect document writes. Unconditional retries after an ambiguous SMTP handoff can mail a second receipt.

## Repository integration and test seams

**Decision.** Reuse server/commands/documentCreator.ts and the collaboration-state path in server/models/helpers/DocumentHelper.tsx for published content. Keep policy exceptions for append and filing limited to the email command. Use existing comment notifications and template headers for replies. Expose capability-checked collection controls via app/menus/CollectionMenu.tsx and the existing Overview and Settings surfaces. Use collocated Vitest cases with provider fixtures and separate database transactions for concurrency and access-revocation tests.

**Rationale.** The normal command and event paths already feed revision, activity, real-time clients and notifications. Extending the existing paths preserves the behavior of interactive clients.

**Alternatives considered.** Adding a separate ingestion service duplicates policy, document conversion and event logic. Granting general edit rights to an eligible reader would extend the limited email contribution permission to unrelated operations.

## Date on appended sections

**Decision.** Format the provider receipt instant in the workspace’s configured IANA time zone, defaulting to UTC for a team without one. Persist that date with the contribution so a retry across midnight produces the same heading.

**Rationale.** The current User model carries a time zone but Team has no corresponding field. An optional team preference with a UTC default gives all contributors the same workspace calendar day without a backfill.

**Alternatives considered.** Using the worker’s local date makes regional failover visible in document content. Using the sender’s zone gives readers inconsistent dates within the same log.
