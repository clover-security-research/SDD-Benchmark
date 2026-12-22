# Research · Compliance Export & eDiscovery API

## Delegation and credentials

**Decision.** Use a deployment rollout gate with a Cloud realm allowlist and an empty owner-managed compliance group. Use existing realm-backed permission checks with a dedicated owner-only direct membership operation. Accept existing user authentication and a compliance-only Bearer credential on job routes. Store token digests and recheck issuer activity, realm, rollout, and current compliance membership on every request.

**Rationale.** Realm group permissions in `zerver/models/realms.py` and owner-sensitive settings in `zerver/views/realm.py` provide the local model. Dedicated token resolution keeps ordinary API keys and active sessions independent. Explicit membership mutation avoids inherited group-management rights.

**Alternatives considered.** Owner bypass, ordinary named groups with delegated managers, and registering scoped credentials as normal API keys would widen authority.

## Holds and evidence capture

**Decision.** Retain archived evidence per message and retain immutable attachment references. Capture a minimal historical custodian identity before account scrubbing. Resolve participation from channel subscriptions plus subscription audit transitions and posts, and derive direct conversation membership from recipient and sender relationships. Use a single worker-time PostgreSQL repeatable-read view for selection, cursor-batched serialization to an encrypted immutable snapshot, and durable attachment pins through packaging. Commit a capture once and reuse it on every subsequent attempt.

**Rationale.** `zerver/lib/retention.py` already archives ordinary deletions and expiry. Shared archive transactions can contain both held and unheld rows, so eligibility belongs to the evidence, with a fast path for wholly unprotected transactions. The local subscription audit event types provide historical membership beyond current subscriptions. Snapshot isolation covers transactional edits, reactions and archive moves. Storage deletion must coordinate with capture since object bytes are outside MVCC.

**Alternatives considered.** Keeping held messages in live tables changes user-visible behavior. Pinning full archive transactions keeps unrelated content. Cutoff timestamps alone cannot freeze mutable rows. A realm-wide write pause is unsuitable for active organizations.

## Bundle and import

**Decision.** Use native import-compatible data files with a versioned compliance manifest, explicit reference closure, and strict upload validation. Scope selection is compliance-specific. Include only safe configuration necessary for review, with defaults for unrelated settings and no active credentials or integration configuration. Require byte verification and fail publication on unresolved references or missing required files.

**Rationale.** `zerver/lib/export.py` provides native table writers and migration metadata, and `zerver/lib/import_realm.py` already remaps IDs, including edit history and uploads. The documented `export_search` command produces JSON or CSV and omits deleted messages and earlier versions. [Zulip export and import documentation](https://github.com/zulip/zulip/blob/main/docs/production/export-and-import.md#compliance-exports)

**Alternatives considered.** Filtering a full portability archive after collection increases the risk of leaking unrelated data, and a separate reader would miss the clean-instance import requirement.

## Work, storage, and delivery

**Decision.** Use PostgreSQL work state and existing Zulip queue workers, with periodic recovery of due and abandoned work. Separate evidence generation from delivery and use a private encrypted staging backend with server-mediated retrieval. Use deployment-approved HTTPS destination endpoints, encrypted secret storage, explicit timeouts, bounded retry backoff, stable delivery identifiers, and cursor advancement only on durable delivery success.

**Rationale.** Queue messages can be retried. PostgreSQL state provides a durable claim and recovery boundary. Server mediation supports current authorization checks, deletion and expiry, and attributable access. Explicit private endpoint approval meets on-premises delivery needs without giving operators general server-side network access.

**Alternatives considered.** Raw object URLs bypass authorization and access recording. An in-memory scheduler loses retry state. Advancing on bundle creation loses evidence windows after destination failures.

## Audit and rollout

**Decision.** Extend the existing realm audit trail with dedicated event types and immutable attribution and scope. Export these records through the compliance surface and explicitly exclude their payloads from general portability and ordinary client events. Release to three configured Cloud partners before enabling opt-in self-hosted availability in 15.0.

**Rationale.** `zerver/models/realm_audit_logs.py` uses user references that can cascade or be scrubbed. Denormalized attribution and job identifiers preserve the record through account or bundle removal. Distinct audit events make reconciliation possible without recording routine status reads.

**Alternatives considered.** Logs tied to bundle lifetimes cannot support the required audit. An installation-wide boolean alone cannot stage a multi-tenant pilot.
