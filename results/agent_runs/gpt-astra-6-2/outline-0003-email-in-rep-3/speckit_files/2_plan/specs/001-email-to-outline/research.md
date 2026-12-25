# Research for Email to Outline

## Provider callbacks and original bytes

**Decision.** Verify every SNS envelope using maintained signature validation, including subscription confirmations. Configure an exact topic ARN and derive the regional service endpoint from its partition and region. Restrict signing-certificate retrieval to that partition’s regional HTTPS SNS endpoint and expected certificate path. Confirm with the verified token and configured topic via ConfirmSubscription. Restrict the topic publisher to the configured SES receipt rule and account. Route only the envelope recipients matched by that rule. Use Base64 content for the inline SNS action (150 KB maximum including headers). For general use configure the SES S3 action with its SNS notification and read only its configured bucket and key prefix through the S3 SDK. [SNS validation](https://docs.aws.amazon.com/sns/latest/dg/sns-verify-signature-of-message.html) · [Subscription confirmation](https://docs.aws.amazon.com/sns/latest/api/API_ConfirmSubscription.html) · [SES delivery modes](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-concepts.html)

**Rationale.** The notification identifies the provider and receipt rule. A configured storage destination gives the worker access to complete MIME bytes for large deliveries.

**Alternatives considered.** An SNS-only receipt rule cannot handle larger messages. Following a callback-supplied subscription URL would hand endpoint selection to the payload.

**Decision.** Accept Mailgun Routes store notifications (multipart or URL-encoded) over HTTPS. Bound body size, field count and time before parsing. Verify timestamp/token with the account webhook signing key and a constant-time comparison. Accept valid retries through 24 hours inclusive with a small bounded allowance for future clock skew. Bind each accepted token to its delivery fingerprint for the entire window. For stored mail, validate the configured regional storage origin, domain and path, retrieve using the scoped API credential and request message/rfc2822, then extract body-mime from the bounded response. For an explicitly configured relay, accept its authenticated envelope and read only from its designated bucket/prefix and exact S3-compatible endpoint using separate credentials. Reject redirects for credential-bearing requests. [Mailgun route authentication](https://documentation.mailgun.com/docs/mailgun/user-manual/webhooks/securing-webhooks) · [Stored MIME retrieval](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/view-stored-messages)

**Rationale.** Mailgun signs timestamp and token. It supplies raw MIME through its stored-message API. Region and storage origin must match the provisioned account. Relay mode can use MinIO while keeping Mailgun credentials scoped to Mailgun.

**Alternatives considered.** Reconstructing an original from parsed fields loses fidelity. A single hard-coded US origin excludes EU accounts.

## Establishing sender identity

**Decision.** Resolve one MIME From mailbox against one active, unsuspended account in the addressed workspace using exact case-insensitive equality. Use provider-controlled receipt evidence of aligned authentication for direct mail. For forwarding, accept a configured ingress path only when the upstream rule authenticates the submitting mailbox, strips conflicting identity assertions, and binds the verified mailbox to From. Require the path to be distinguishable at ingestion using authenticated relay metadata or a dedicated, restricted provider route. Require matching stored envelope recipient and fetched message evidence. Preserve independently reported SPF, DKIM and DMARC verdicts, including unavailable values. Drop ambiguous, conflicting or unattributed identities.

**Rationale.** This allows trusted Exchange/group forwarding even when ordinary mail checks are missing or fail, while authenticating the person who can exercise workspace permissions. An Internet-facing group must enforce the equivalent upstream identity rule to qualify.

**Alternatives considered.** A signed webhook alone authenticates the delivery service. A From header, plus address, display name or arbitrary Authentication-Results header cannot establish which workspace user submitted a message.

## Delivery durability and confirmations

**Decision.** Persist the payload in private staging or commit a durable retrievable locator with retention exceeding the retry horizon. Keep one database receipt per canonical envelope recipient and RFC Message-ID across providers; where absent, use a namespaced digest of the original bytes. Insert the work marker in the same database transaction. Acknowledge only after durable commit. Dispatch through the existing Bull task framework and repair undispatched rows with a periodic sweep. Serialize mutation on the receipt and affected target, commit content, attribution, result and one uniquely keyed confirmation intent together. Retry transient failures three times with increasing backoff. Use separate filing and notification states.

**Rationale.** Bull job IDs help schedule work, but database constraints protect content and notification intents through queue restarts and concurrent retries. A stable outbound Message-ID aids tracing. For an ambiguous SMTP handoff, keep the attempt for reconciliation rather than blindly resending; SMTP alone cannot guarantee exactly-once delivery across a crash.

**Alternatives considered.** A Redis-only deduplication key can expire independently of committed content. Filing synchronously in the provider request ties acknowledgment to conversion and notification delivery.

## MIME, links and access

**Decision.** Reuse mailparser (already used by server/converters/MimeArchiveConverter.ts), Outline’s HTML import conversion and the shared editor schema. Use bounded streaming MIME processing for attachments. Count decoded bytes, number of parts and total bytes during consumption. Map inline Content-IDs to private document-owned files; append eligible regular files in delivery order. Import linked images through server/utils/fetch.ts with DNS/IP filtering, strict transfer and response limits and a timeout. Apply operator exceptions only to literal configured origins and their permitted networks. Revalidate each redirect and never forward storage credentials. On image failure retain a sanitized original link. Generate an authenticated, sanitized, mobile-readable original view from the retained source; route every original/file read through current document policy, including previews and range requests.

**Rationale.** MimeArchiveConverter targets web archives and buffers input; its parsing conventions and HTML conversion can be reused independently of those assumptions. Bounded consumption and private file reads apply the same rules to pasted, inline and externally hosted material.

**Alternatives considered.** Raw HTML rendering enables active content and tracking. Long-lived bearer download URLs do not enforce revocation of page access.

## Editing, attribution and feature availability

**Decision.** Apply the narrow capture grant inside the inbound command after rechecking receiving collection read, enabling manager eligibility and destination visibility. Scope lookup by workspace, active state and canonical document ID. Lock the current document through append, preserve collaboration state using Outline’s existing document helpers and publish the corresponding update to clients. Keep sender and effective filing actor separate. For replies, use the normal comment permission and notification path, storing a stable random reply identifier for the thread. Set Reply-To in the existing BaseEmail hook and retain mailer.tsx threading behavior. Use one effective availability check for both capture and replies across the API, workers, web client and outbound templates.

**Rationale.** Collection and document permissions can diverge. A dedicated capture command supports appending to a visible read-only log without granting general editing privileges. Ordinary activity and notification handling keeps the mail workflow visible to collaborators.

**Alternatives considered.** Granting general create/edit rights changes unrelated API behavior. An address per notification would invalidate forwarded-thread semantics. Using a new implementation stack would duplicate the existing worker, ORM, editor and mailer infrastructure.

**Integration detail.** Publish new pages through server/commands/documentCreator.ts. For appends, acquire the document row lock before reading content/state or invoking documentUpdater. Extend its transactional update path to normalize with withTrailingNode and merge through DocumentHelper.applyToState before save; preserve outstanding editor changes through the normal collaboration update path. For comment mail and RPC, share a narrow posting command and retain each caller’s policy checks. Use streaming MailParser in the worker in place of the buffered emlToHtml entry point. Serve each contribution’s bytes via a page-authorized stream. Add management and copy actions to the collection menu, render the Overview footer using the same gated collection state and expose the admin switch through the existing team preferences UI. Route thread addresses through the existing new-comment, reply and mention email templates.
