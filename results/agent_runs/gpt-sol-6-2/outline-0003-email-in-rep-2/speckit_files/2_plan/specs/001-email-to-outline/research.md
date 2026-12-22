# Research for Email to Outline

## Provider intake and mailbox identity

**Decision.** Use one configured provider per deployment and two bounded Koa adapters. For SES, verify the signed SNS envelope and configured topic, account, region and partition before processing notifications or confirming subscriptions. Confirm with the configured SNS client using the signed token. Use signed inline MIME or a configured S3 receipt action and allowlisted bucket and prefix. For Mailgun, support authenticated raw MIME routes and stored-message notifications, with a configured signing key, inbound domain and regional retrieval client. Require an integration-specific route credential or equivalent authenticated ingress binding in addition to account-wide webhook validation. Keep provider keys separate from outbound SMTP credentials.

**Rationale.** Provider authentication establishes the intake channel. Establish mailbox authority separately with an authenticated submission identity or an explicitly approved relay assertion binding the outer mailbox, envelope destination and message after verifying send-as authority. Strip or disregard assertions from untrusted hops. For Exchange transport and Google Groups, document the approved assertion path and reject arbitrary forwards without mailbox proof. Match exactly, case-insensitively, to one active workspace account and evaluate current permission. Record SPF, DKIM and DMARC independently. Treat domain alignment alone as diagnostic because it does not prove local-part authority.

**Alternatives considered.** From matching, blanket domain allowlists and unconditional rejection on a failed verdict each fail either impersonation resistance or the forwarding requirement.

- [SNS signature verification](https://docs.aws.amazon.com/sns/latest/dg/sns-verify-signature-of-message.html)
- [Mailgun route delivery](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/receive-http)
- [Mailgun webhook verification](https://documentation.mailgun.com/docs/mailgun/user-manual/webhooks/securing-webhooks)
- [Mailgun stored messages](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/storing-and-retrieving-messages)

- [SES SNS receipt action](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-action-sns.html)
- [SES S3 receipt action](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-action-s3.html)

## Durable acceptance and replay

**Decision.** Persist an inbox row and durable direct MIME object or validated stored-message reference before acknowledgement. Dispatch after commit and reconcile pending rows periodically. Use one initial attempt plus three delayed retries for transient failures. Bind provider replay identities to one authenticated submission and canonical message identities to each resolved destination. Commit effects and terminal delivery state together. Keep minimal keyed deduplication tombstones beyond delivery-log pruning for as long as accepted message identities remain replayable.

**Rationale.** Queue publication and object storage cannot share a PostgreSQL transaction. Recover staged objects with orphan cleanup and make the database the authority for whether a content operation happened. Use a transactional confirmation outbox keyed by delivery. Reserve one send attempt durably before handing off to SMTP. An ambiguous send result is recorded for operators without resending. Retry only when the transport definitively rejected the handoff. SMTP cannot guarantee both eventual delivery and at-most-once delivery after an ambiguous handoff.

**Alternatives considered.** Redis-only deduplication expires independently of content commits. Synchronous webhook processing ties provider response time to parsing, collaboration and delivery.

## Content conversion and private storage

**Decision.** Use the existing mailparser dependency in streaming mode and reuse HTML-import conversion. Stage private objects, resolve CID references in place, collect supported attachments into file blocks and govern every object request by the current owning document policy. Use configured byte, MIME part, nesting and fetch limits, with workspace upload limits for individual imported files. Start with a 30 MiB raw MIME cap, 100 parts and 10 seconds per remote fetch, with a separate aggregate linked-image cap bounded by the raw MIME cap. Permit public HTTP(S) images through the existing safe-fetch approach and require explicit per-origin trust for private images. Revalidate DNS, IP and destination at each hop. Keep credentials bound to their configured service and block redirects for credentialed requests unless the configured client can enforce the same destination scope.

**Rationale.** The HTML importer preserves familiar structure. Durable document-bound storage avoids reliance on remote URLs and permits current authorization at access time.

**Alternatives considered.** Storing remote image links leaves content vulnerable to expiry or tracking. Reusing uploader-owned attachment access alone would give the wrong permissions after a page move or access change.

## Content writes, routing and notifications

**Decision.** Use normal creation and comment behavior with explicit inbound authorization in server commands. Resolve an append by the workspace-scoped URL ID, comparing the full slug's final ID segment. Serialize document updates under the document row lock, preserve the collaboration state and create provenance per receipt. For replies, use a compact, versioned authenticated encoding of the root comment ID, bound to the configured domain and route purpose. Compare the destination against the root's current workspace and page. Keep verification keys through planned rotation for previously sent mail. Select plain MIME text or safe HTML text for replies and strip supported reply quoting and signatures with fixtures from major clients.

**Rationale.** A signed route survives forwarding while the actual credited author still comes from verified mailbox identity. The append operation is narrowly scoped and supports readers across collections. The signed reply local part must fit the 64-octet SMTP limit.

**Alternatives considered.** Notification-recipient tokens break forwarding. Granting general document editing to email senders confers unrelated capabilities. Generic HTML concatenation risks losing live edits.
