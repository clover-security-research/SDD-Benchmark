# Research decisions

## Authorization and rollout

**Decision** — Require deployment enablement and realm enrollment, plus direct membership in an initially empty realm permission group controlled by owners. Use independent compliance authentication and a dedicated audit model.  
**Rationale** — Existing realm export authorization and notification paths serve portability. Compliance must give members access without elevating them and without broadcasting confidential operations. Reuse group storage and membership administration with a server-enforced owner-only policy. Use scoped secrets with one-time display, stored verifier and explicit revocation. Recheck role, active account and realm on every request. Keep active hold enforcement independent of rollout switches.  
**Alternatives considered** — Owner/admin privilege inheritance, general Zulip API keys for automation, and a per-user role bit. These fail delegation or credential isolation requirements.  
**Repository anchors** — `zerver/actions/user_groups.py`, `zerver/views/user_groups.py`, `zerver/decorator.py`, `zerver/views/realm_export.py`.

## Historical participation and preservation

**Decision** — Resolve participation at send time from sender and recipient data, message-time delivery rows and subscription history where authoritative. Persist prospective participation evidence where existing data cannot reconstruct it reliably. Union with preserved custodian-authored messages; retain the historical channel and recipient context needed for selection.  
**Rationale** — Current subscribers miss former participants. UserMessage rows can reflect later history access and may be missing for idle users. Distinguish absent membership from missing evidence. Backfill provable intervals only and fail an affected capture if required retained participation is ambiguous. Already purged content is outside prospective recovery. Archive/delete still removes messages from normal visibility. Pin or copy required metadata and blobs before destructive writes, with overlap-aware retention and stable tombstone identity references.  
**Alternatives considered** — Filtering by sender alone, current membership, or freezing all deletion for custodians. Each loses required scope or changes normal user behavior.  
**Repository anchors** — `zerver/lib/retention.py`, `zerver/actions/message_delete.py`, `zerver/actions/users.py`, `zerver/lib/soft_deactivation.py`, `zerver/lib/export.py`.

## Capture and restore

**Decision** — Use a transactionally consistent PostgreSQL capture with stable ID-range scans, materialized relational projections, and durable blob pins. Package in a separate worker phase from frozen rows and pinned blobs. Reuse logical realm structure and import remapping with a versioned compliance manifest.  
**Rationale** — Independent live queries can mix edits and deletions across chunks. Freezing a projection limits the database snapshot lifetime to capture and lets archive compression, checksumming and storage run independently. Track duration and disk use. Bound workers and fail visibly if configured capture limits are exceeded. Explicit allowlists and referential closure prevent secrets and unrelated evidence from entering the package.  
**Alternatives considered** — Raw database backup, `export_search` JSON/CSV, and organization export with a changed consent flag. These cannot provide the required scope, import fidelity and disclosure boundary together.  
**Repository anchors** — `zerver/lib/export.py`, `zerver/lib/import_realm.py`, `zerver/management/commands/export_search.py`, `docs/production/export-and-import.md`.

## Transfer, retries and hosted access

**Decision** — Use realm-approved immutable destination revisions and an isolated outbound delivery worker with deployment-controlled routing for public and customer-operated endpoints. Use durable attempts with stable delivery identities. Serve private encrypted bundles through a gated, auditable download path.  
**Rationale** — Destination approval, TLS verification and network-level enforcement must all apply at connection time. Block service infrastructure, disable redirects, use explicit S3 credentials and fixed approved endpoint, region and bucket. Bound timeouts and store only sanitized failure codes. Bind interactive grants to an operator and callback grants to a designated recipient credential. Recheck live bundle state on redemption, including deletion and expiry.  
**Alternatives considered** — Arbitrary operator-entered network targets, public export buckets, and direct presigned object URLs. These lack sufficient egress control, revocation or retrieval attribution.  
**Repository anchors** — `zerver/lib/upload/`, `zerver/worker/queue_processors.py`, `zerver/models/scheduled_jobs.py`, `docs/production/upload-backends.md`.

## Scheduling and operational defaults

**Decision** — Weekly UTC windows with a recorded first lower bound and one outstanding interval per schedule. Advance only after generation and delivery succeed. Use exponential delays with jitter for transient errors, a 24-hour default retry window, and a paused interval after terminal failure until an operator resumes it. Use five-minute download grants and configurable hosted retention defaulting to 30 days after publication. Leave early post-delivery cleanup opt-in and preserve callback redemption until the agreed download window ends.  
**Rationale** — Delivery and generation have distinct failure modes. Durable cursors and unique interval keys preserve coverage across downtime, retry, crashes and duplicate queue events. Use a realm-bound schedule principal linked to its configuring operator. Revalidate that operator and pause on loss of authority.  
**Alternatives considered** — Advance on queueing or snapshot completion, or recompute using the current time after failures. Both can skip undelivered intervals.
