# Research: Email to Outline

## Provider ingress and sender identity

**Decision:** Configure one SES or Mailgun adapter per instance. SES accepts signed SNS notifications scoped to an approved topic and receipt rule, with inline MIME or an approved S3 object. Mailgun accepts authenticated raw-MIME forwarding or store notifications and retrieves stored MIME with account-scoped credentials. Use provider envelope recipients for routing and record separately the From mailbox, provider receipt identity, and available verdicts.

**Rationale:** Provider authentication proves ingress provenance. Mailbox entitlement additionally requires trusted evidence binding the exact From mailbox to the authenticated submission. Accept verified provider/relay assertions or aligned domain authentication only for explicitly trusted sending domains whose administrators enforce per-mailbox Send As authorization. For shared mailboxes, the trusted submission system must verify Send As entitlement. A normal forward uses the outer From and preserves the forwarded message as content. Automatic relays that preserve From must attest the original authorized mailbox, destination and message identity/content. Treat missing or ambiguous proof as a drop. SPF/DKIM/DMARC diagnostics may fail when independent entitlement succeeds.

**Alternatives considered:** Trust all authenticated webhooks, trust raw Authentication-Results, or universally require DMARC pass. These either lack mailbox-level authorization or reject supported forwarding. Use authenticated provider metadata or headers with explicitly verified insertion provenance. Mailgun form HMAC authenticates timestamp/token, so require authenticated transport provenance (verified provider client certificate where available or a configured trusted relay with body-bound attestation) for form payloads. Raw MIME fields and stored fetches both need bounded ingress. [SES receipt metadata](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-notifications-contents.html) · [SNS signatures](https://docs.aws.amazon.com/sns/latest/dg/sns-verify-signature-of-message.html) · [Mailgun webhook verification](https://documentation.mailgun.com/docs/mailgun/user-manual/webhooks/securing-webhooks) · [Mailgun stored MIME](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/storing-and-retrieving-messages)

## Content conversion and private assets

**Decision:** Reuse HTML import conversion and the document schema. Parse bounded MIME with a streaming parser, preferring HTML to plain text. Stage immutable raw MIME, CID images, permitted external images and eligible files in private Outline storage. Bind imported objects to their page in the mutation transaction and serve them through document authorization. Use original-message links per delivery.

**Rationale:** Existing converter behavior preserves familiar formatting. Bounded streams, per-message budgets and workspace upload limits constrain resource use. Validate each remote hop and resolved destination, pin the validated connection, allow private image origins only by explicit operator configuration, and keep storage credentials scoped to their configured origin. Convert copy failures to readable fallback with a recorded omission.

**Alternatives considered:** Link to source images, expose storage URLs, or use a generic importer that later patches the page. Those approaches leave expiring links, broaden access, or allow an incomplete page to become visible.

## Durable processing and collaboration

**Decision:** Use PostgreSQL receipt and outbox state as the durable source of truth and existing Bull workers as execution triggers. Reconcile due rows from cron. Stage files outside SQL locks, then recheck permissions and route state in a short transaction. Lock the destination row during append, update the latest persisted Yjs state with existing document helpers, and verify active collaboration clients merge the append. Commit effect, linkage, event and confirmation job together.

**Rationale:** Queue or worker interruption cannot lose a receipt or repeat a completed mutation. Workspace and address state share a serialization boundary with revocation. Membership and authorization inputs require a consistent concurrent-write protocol so stale authorization cannot commit.

**Alternatives considered:** Webhook-time document writes, Redis-only dedupe, and a detached read/replace append. These cannot satisfy durable acknowledgment or concurrent append requirements.

## Outbound confirmation recovery

**Decision:** Persist one confirmation intent per successful collection delivery. Retry definitive pre-acceptance failures separately and recheck read access immediately before sending. Use a stable idempotency key for transports offering idempotent submission. For SMTP or any transport with an ambiguous acceptance boundary, record the uncertain result as a final confirmation failure and expose it to managers. A crash after crossing the submission boundary also requires reconciliation or terminal uncertainty.

**Rationale:** SMTP does not provide exactly-once delivery. A stable Message-ID assists tracing but does not prevent a recipient from receiving duplicates. Retrying known failures while treating uncertainty as terminal preserves the single-confirmation requirement.

**Alternatives considered:** Blindly retry on any error, or mandate a new outbound provider for all installations.

## Address and retention decisions

**Decision:** Bind a collection address to its issuance snapshot and preserve revoked routing tombstones. Use a versioned HMAC-derived thread alias over canonical workspace and root-comment IDs, with a durable opaque lookup ID and a dedicated deployment secret. Keep a compact delivery-effect key beyond the 30-day manager log. Use workspace receipt time zone with UTC fallback and a provider-scoped stable fallback ID when RFC Message-ID is absent.

**Rationale:** Address aliases consistently resolve to the same target and revocation remains effective even during retries. Expiring presentation metadata must not resurrect effects or remove originals. A keyed digest keeps the retained dedupe key free of raw addresses and Message-IDs.

**Alternatives considered:** Replace tokens in place, reuse a notification-recipient address as identity, or delete the dedupe key with the delivery history.

## Repository integration

**Decision:** Reuse Koa, Sequelize, Redis/Bull, the editor, and React/MobX. Mount dedicated, bounded ingress before generic API request processing. Add a server-only cloud TeamFlag for cohorts and an independently editable TeamPreference. Use existing comment creation events and mail threading, and add a strict transport result for confirmation.

**Rationale:** The generic API parsers use different limits and authentication. BaseTask defaults to five attempts, CronTask supports hourly/daily schedules, and the mailer can return without sending when unconfigured. Set four total processing attempts explicitly, enqueue promptly after commit, and reconcile pending work on worker startup and a short periodic recovery loop. Use CronTask for cleanup. The current private attachment redirect is workspace-scoped and returns a signed storage URL. Page-bound assets therefore need a scope enforced by both new and existing access paths.

**Alternatives considered:** Reuse the magic-link email plugin, rely on default queue retry behavior, or extend the existing attachment redirect without changing its storage response.
