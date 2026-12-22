# Research — Git Sync

## Provider adapters and destination policy

- **Decision.** Implement GitHub App installation access and GitLab token access behind a shared provider interface. Personal authorization uses separate GitHub and GitLab OAuth settings from instance configuration. Keep user authorization, installation authentication and inbound webhook verification separate. Reuse Plane's OAuth patterns under `apps/api/plane/authentication/provider/oauth`.
- **Rationale.** Provider adapters own event normalization, repository listing, branch and draft operations, CI lookups, and summary comment operations. A shared transport centralizes verified HTTPS with connection-scoped CA trust, deployment egress policy, bounded timeouts and response sizes, and destination checks on pagination and redirects. Use the configured HTTPS origin, including its port and provider base path, and verify the resolved destination at connection time. Cloud uses approved provider origins. Self-managed deployments can authorize private Git destinations within their configured network boundary.
- **Alternatives considered.** A generic webhook cannot perform authenticated repository operations. Process-wide trust settings would affect unrelated connections. Independent HTTP clients would duplicate destination and redaction rules.

## Persistence, retries and event ordering

- **Decision.** Use PostgreSQL for authenticated receipts, scoped processing records, and durable side-effect intents. Use Celery for asynchronous processing and Beat for recovery and retention. Use Redis for a shared per-connection rate limit, with a 50-call-per-second ceiling and provider retry guidance. Reconcile externally visible writes after uncertain outcomes before retrying them.
- **Rationale.** Post-commit scheduling keeps provider calls out of ingress. A periodic sweep recovers committed receipts if queue publication fails. Resource snapshots preserve terminal state using provider event time and authoritative refresh where orders are ambiguous. Replay uses the original event identity and current authorization, with workspace/project-scoped execution.
- **Alternatives considered.** Queue-only receipts leave a recovery gap. Timestamp-only deduplication loses distinct deliveries and cannot enforce per-item side-effect uniqueness.

## Cross-project references and attribution

- **Decision.** Resolve identifiers case-insensitively within each workspace with an active repository link. Allow references to never-linked projects in that workspace and store explicit unlink suppression. For automation, use the target project's configured mapping, or a compatible workspace default if available. Missing mappings yield no change. Credit an exact provider account match, then a unique trusted email match, then the workspace bot.
- **Rationale.** The target project owns its workflow. Apply transitions through Plane's issue state and activity lifecycle so cycle reports and notifications observe the same mutation. Lock the work item when rechecking completion and recording the effect. Attribute a merge to the merger and a default-branch push to the authenticated provider actor.
- **Alternatives considered.** Using the source project's state ID can target an invalid state. Matching a commit author email alone makes attribution depend on unverified input.

## Review summary audience

- **Decision.** Use a single stable publishing context and a provider comment ID per review. Publish details only where current sharing policy establishes that the review audience may see them. Require explicit audience approval for public or fork reviews. With multiple eligible workspace publishers, withhold details until a single authorized context is established. On shareability loss, schedule removal of previously published details and log any failure requiring repair.
- **Rationale.** Repository access and Plane item access have separate authorization models. Durable comment identity, a provider-side ownership marker and a five-second coalescing window support recovery and prevent duplicate comments across concurrent refreshes.
- **Alternatives considered.** Aggregating all workspace references into one comment risks disclosure. Disabling summaries for all forks would also exclude explicitly shareable items.

## Legacy migration and rollout

- **Decision.** Use an idempotent workspace import when an admin first opens settings. Preserve provenance with mappings to legacy primary keys, retain associations with their original semantics, and flag bindings that require reauthorization. Use existing instance configuration for provider settings and introduce a workspace eligibility check for Cloud. Keep the legacy UI read-only through self-managed 1.16 and schedule storage retirement for 1.17.
- **Rationale.** Legacy models under `apps/api/plane/db/models/integration` distinguish workspace integration configuration, project repository bindings, and issue and comment associations. Access and identity may be incomplete, so importing historical records must succeed independently of validating credentials.
- **Alternatives considered.** Requiring successful provider calls during migration could block access to history. A global migration at deploy time would bypass the specified first-open trigger.

## Diagnostics and metrics

- **Decision.** Store encrypted replay inputs separately from allowlisted display diagnostics. Project views filter by persisted link scope. Purge both after 30 days. Emit aggregate metrics on persisted workflow outcomes using Plane's analytics/logging infrastructure.
- **Rationale.** Replay needs durable event data. Admin diagnostics and reporting only need bounded projections. Count distinct connections, links and PRs, record referenced-PR percentage, weekly applied transitions, event-to-panel latency, and successful summary edits per PR.
- **Alternatives considered.** Retaining raw provider bodies in the visible log would expose credentials and sensitive content. Reconstructing replay from display diagnostics would discard required event fields.
