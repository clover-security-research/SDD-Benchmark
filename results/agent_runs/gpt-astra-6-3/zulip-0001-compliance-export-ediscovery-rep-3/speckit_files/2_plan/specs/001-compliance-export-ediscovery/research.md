# Phase 0 research

## Authority and privacy

**Decision.** Use a dedicated empty permission group per realm with direct users and owner-controlled nested groups. Require owner-only changes throughout the reachable graph, including self-join, reactivation and permission changes. Reject dynamic system groups and groups with non-owner management. Enforce at the shared mutation layer in `zerver/actions/user_groups.py` and reconcile effective membership transactionally. Keep the root outside ordinary permission defaults.

**Rationale.** The existing bulk membership and subgroup actions provide multiple ways to change effective access. A check only on the new delegation endpoint would miss indirect grants. Separate credentials and audit storage avoid ordinary session and audit exposure.

**Alternatives considered.** Administrator inheritance would grant unintended access. Reusing `zerver/views/realm_export.py` would couple discovery to portability policy documented in `starlight_help/src/content/docs/export-your-organization.mdx`.

## Participation and preservation

**Decision.** Use authorship, original DM participants and send-time subscription intervals from realm audit events following `filter_by_subscription_history` in `zerver/lib/soft_deactivation.py`. Use contemporaneous receipt records as positive evidence, excluding later history grants. Store participant provenance before deletion or account rewriting. Resolve ambiguous historical intervals from corroborating records or report an unresolved required gap.

**Rationale.** Idle users may lack UserMessage rows in `zerver/actions/message_send.py`. Current subscribers can include later joiners. ArchiveTransaction cleanup in `zerver/lib/retention.py` can remove many messages together.

**Alternatives considered.** Freezing entire archives over-retains unrelated material. Periodic copying loses intervening versions and unclaimed uploads. Choose synchronous protection with asynchronous materialization and independent references per obligation.

## Consistency and recovery

**Decision.** Coordinate relevant writes with shared PostgreSQL transaction advisory locks by realm. Take an exclusive lock briefly for activation, release and snapshot boundaries. Allocate ordered change IDs inside the shared lock before commit, record the committed high watermark at each exclusive boundary and read only through it. Use copy-on-write before-images for pending scans, including deletes and file references. Keep durable work rows and publish IDs on commit through `zerver/lib/queue.py`. A periodic sweep requeues abandoned work.

**Rationale.** The exclusive barrier drains earlier writers, so late commits cannot fall behind a checkpoint. Shared locks allow concurrent sends. Benchmark contention before rollout.

**Alternatives considered.** Send timestamps miss old edits. Uncoordinated sequence allocation can skip late commits. A long database snapshot delays cleanup and cannot protect object storage.

## Review format

**Decision.** Build a separate allowlisted projection compatible with `zerver/lib/import_realm.py` and add explicit review mode to `zerver/management/commands/import.py`. Follow the logical export layout in `docs/production/export-and-import.md`. Add evidence metadata and a durable import mapping.

**Rationale.** The importer remaps identifiers and upload references. Original identifiers and deletion records must survive remapping. Ordinary import maps do not span recurring runs.

**Alternatives considered.** A server backup includes unrelated realms and secrets. Widening `get_consented_user_ids` in `zerver/lib/export.py` risks changing portability. A standalone JSON dump lacks an import path.

## Transport and confirmation

**Decision.** Use private encrypted storage, application-mediated streaming, `OutgoingSession` from `zerver/lib/outgoing_http.py` for public callbacks and boto3 for direct S3 transfers. Provision exact realm-specific endpoint and bucket approvals out of band. Use a separately restricted egress route for explicitly approved private MinIO addresses. Require recipient authentication and digest acknowledgement after callback retrieval.

**Rationale.** HTTP acceptance cannot prove receipt. Application checks permit immediate invalidation. The repository already depends on boto3 and cryptography in `pyproject.toml`.

**Alternatives considered.** Public object links bypass revocation. Globally allowing private addresses weakens other outbound requests. Staging through a third party violates deployment constraints.
