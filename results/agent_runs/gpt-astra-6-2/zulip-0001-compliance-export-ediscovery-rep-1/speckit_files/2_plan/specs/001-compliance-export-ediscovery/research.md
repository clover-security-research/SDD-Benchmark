# Research decisions

## Evidence selection and preservation

**Decision.** Use one realm-scoped selector for holds, jobs and schedules. For channel messages select by sender. For personal DMs select by sender or personal recipient, including self-DMs. For group DMs use the conversation’s participant set. Store participant identities while available. Filter explicit channels before joining supporting records and deduplicate by original message ID.

**Rationale.** Group DM membership comes from subscriptions in `zerver/models/recipients.py`. Account removal in `zerver/actions/users.py` can destroy those relationships. In `zerver/lib/retention.py` archive cleanup deletes ArchiveTransaction rows and later removes unclaimed attachment bytes. Capture available archived records as well as live records. A released hold restores eligibility for the normal purge cycle.

**Alternatives considered.** Channel subscribers would add unrelated posts. Pinning an entire ArchiveTransaction would retain unrelated messages. A shared immutable evidence store with separate claims lets overlapping matters release independently.

## Snapshot consistency

**Decision.** Fence scope registration, relevant writes and purge operations with the same PostgreSQL realm transaction lock. Allocate revisions under that lock. Register an acceptance pin in the job transaction. Backfill as of that revision using bounded keyset scans, saving preimages on first mutation or purge while a scan is pending. Apply the same protocol to participant, attachment and configuration dependencies. For schedules, capture changes from activation onward, including deletion preimages, until acknowledged.

**Rationale.** Collectors can merge immutable versions and still-current rows under short transactions. Writers recheck active scopes inside the fence. Job retries use durable pins after process loss. Baseline reads must take the fence when choosing the version and committing the page checkpoint. Storage reclamation must check claims under the same coordination.

**Alternatives considered.** A timestamp predicate misses edits to older records. A database snapshot held open for an entire export ties correctness to a connection and cannot protect object-store bytes. Benchmark the lock on busy realms and bulk operations before rollout.

## Native review bundle

**Decision.** Build a scoped producer of native tables, using the file writers and migration metadata in `zerver/lib/export.py` and the input contract in `zerver/lib/import_realm.py`. Allowlist fields and generate neutral defaults for required sensitive configuration. Validate the dependency graph and every file before publishing.

**Rationale.** The native importer remaps IDs, upload paths and edit history. A separate producer can include private evidence without altering the consent semantics of the portability pipeline. Map preserved deletions to review-visible message rows and describe deletion/provenance separately.

**Alternatives considered.** Filtering a completed realm dump stages excessive private data. Passing custodians as consenting users to the portability exporter conflates two different selection rules and still collects realm-wide settings.

## Delivery, authorization and lifetime

**Decision.** Use feature-specific Django actions, database-backed work claims and the existing high-latency queue. Keep collection, destination handoff and local availability as separate facts. Authorize every request and delivery attempt against current group membership. Protect bundles and destination secrets with deployment-managed encryption keys and an established library or managed encrypted storage. Require encrypted local staging, private object access and verified encrypted-at-rest configuration for both supported storage backends.

**Rationale.** The queue in `zerver/worker/deferred_work_high_latency.py` already handles long-running realm exports. A retry can resume from durable state. The application mediates downloads to check revocation and record retrieval. Endpoints must pass the deployment's outbound policy at connection time.

**Alternatives considered.** Reusing normal API keys or sessions grants unrelated privileges. Handing out raw object-store URLs prevents immediate job-level revocation and accountable retrieval. A delivery timestamp alone cannot distinguish acknowledgement from a later download.
