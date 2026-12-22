# Scheduled Backups research

## Destination and network isolation

**Decision** — Use a dedicated AWS SDK v3 client per destination, separate from the installation’s FileStorage singleton. Configure explicit scoped credentials or an operator-approved self-hosted credential chain. Store explicit pairs with the repository’s encrypted-at-rest model conventions and expose only mode, key hint and credential version/change time. Presets supply endpoint and addressing defaults, including virtual-host addressing where selected.

**Rationale** — Runtime requests must follow customer configuration without inheriting the installation’s object-store credentials or default endpoint. Validate the final host including any virtual-host bucket prefix. Apply policy at configuration and at connection time, resolve and pin a vetted address per connection while preserving Host and TLS verification, disable implicit redirects and endpoint discovery, and reapply policy on reconnect. Cloud private access must resolve and route via an operator-approved connection bound to the workspace. Self-hosted private HTTP needs an explicit endpoint allowance. For server credentials, require an operator-allowlisted destination tuple before resolving or sending credentials. Use per-operation abort deadlines, an isolated random probe key, and best-effort cleanup after ambiguous writes. Probe read-back compares a random payload.

**Alternatives considered** — Sharing global FileStorage would mix credentials and configuration. URL-only validation cannot constrain the eventual network connection.

## Scheduling and concurrency

**Decision** — Use a periodic CronTask with a persisted next occurrence and PostgreSQL claim transactions. Store UTC instants, derive daily/weekly occurrences from the workspace’s IANA zone, and define hourly as one run per local clock-hour label with repeat labels deduplicated. Use local occurrence keys and a partial unique active-run index. Dispatch durable pending runs through the existing queue, using run ID as job identity and periodic reconciliation for missed dispatches.

**Rationale** — DB state survives process restarts and prevents two workers claiming the same schedule. Keep scheduled occurrences distinct from manual requests and record paused or active-conflict occurrences as skipped. Maintain a bounded cursor scan and replay paused occurrences within history retention after downtime, while skipping feature-disabled windows via a persisted eligibility boundary. A dispatch delay triggers at most the most recent eligible unpaused occurrence. Poll and reconcile using an indexed cursor. Queue retries retain the active slot, and stale attempts need lease expiry plus fencing before publishing outcomes.

**Alternatives considered** — Per-schedule Redis timers complicate restart, DST, feature toggles and atomic claims. A Redis lock alone cannot persist run history or resolve an ambiguous upload.

## Archive, retention and authority

**Decision** — Extract a reusable payload writer from ExportJSONTask, whose current writer emits version 1. Add explicit v2 support and preserve manual v1 import compatibility. Stream attachment bytes with AttachmentHelper and use a bounded transient spool to finalize and verify ZIPs. Use a versioned canonical manifest with HMAC-SHA-256, a key ID and a workspace-derived key from an operator-managed keyring retained across rotations. Store complete archive scope and destination configuration revision in a durable catalog separate from 90-day run history. Use an immutable schedule UUID segment within the schedule folder and a UTC timestamp filename assigned once per run.

**Rationale** — Catalog scope is fixed per run and authorized against current access. Storage prefixes, live schedules and raw listings cannot establish ownership. Persist object intents before transfer, recover ambiguous success by checking object metadata and digest, and retain immutable location details across destination edits. Use version IDs or conditional deletes where supported and verify ownership before any prune. Skip unavailable historical storage revisions with a retryable cleanup warning. Keep bucket configuration and credentials versioned while needed for catalog access, invalidate revoked versions, and audit rotation independently. Retention walks the schedule’s successful archives oldest first, even across revisions. Deleting a schedule preserves its archive catalog. Workspace deletion removes authorization and local metadata without deleting customer objects.

**Alternatives considered** — A bucket listing would expose unrelated objects and cannot reliably represent historical scope. An expiring FileOperation row would couple archive discovery to run history.

## Restore and rollout

**Decision** — Reuse v2 import parsing and remapping for restore as new. Add a separate identity-preserving command for in-place restore. Verify the entire immutable, bounded ZIP before applying content. Require signed uploads to match the workspace. For unsigned in-place restores, require every source collection ID to resolve and the requester to have source Manage authority. For unsigned restore as new, allow genuinely external collections with no local source and enforce source permissions for any existing local collections.

**Rationale** — Existing ID remapping suits creation but cannot preserve URLs. Preflight all global identity collisions, current permissions and parent mappings. Stage attachments before the content transaction and clean orphaned staging on failure. Recheck permissions and identity ownership in the apply transaction and use existing document revision, state and event paths. Cloud beta and GA eligibility come from deployment entitlement configuration. Keep rollout dates as release milestones, with workspace settings and per-request/job eligibility checks.

**Alternatives considered** — Editing documents during ZIP extraction would permit partial restores on integrity failure. Client-only rollout gates leave API and background operations exposed.
