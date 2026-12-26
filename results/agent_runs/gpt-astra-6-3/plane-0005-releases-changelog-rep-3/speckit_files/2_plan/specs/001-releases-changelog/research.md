# Phase 0 research

The following decisions resolve the implementation choices left open in [the specification](spec.md).

## Access and assembly

**Decision** Use WorkspaceBaseModel and active WorkspaceMember checks from apps/api/plane/db/models/workspace.py. Combine app/permissions/workspace.py with action predicates in a shared service for app, v1 automation and workers. Resolve pasted identities in bulk against live workspace issues, returning minimal release rows. Use existing authorized issue querysets for search and ordinary edits.

**Rationale** A known reference grants a narrow contribution path. Project joins would exclude valid references. A workspace-wide search would expose unrelated items.

**Alternatives considered** Project modules cannot model cross-project ownership. Client-side permissions cannot enforce automation rules.

## Editing and image preparation

**Decision** Store editor JSON and derived normalized visible text. Count Unicode code points including paragraph breaks after extraction. Render an allowlisted document with Plane asset references. Queue copies on save and fallback creation. Use a bounded streaming fetcher with instance-approved egress, validate DNS answers and the actual connected address at each hop, retain TLS hostname verification and strip cookies and credentials. Decode and re-encode raster images with Pillow (add through uv if absent), rejecting active formats and excessive pixel counts.

**Rationale** Generic MIME types are common. Preparing images early keeps network delays outside the publication transaction. Treat pending images at cutoff as omitted with warnings.

**Alternatives considered** Direct links expose private hosts. Synchronous copying risks missing the selected minute.

## Time and delivery

**Decision** Use Python zoneinfo with UTC round trips for both folds. Scan due rows every 10 seconds through plane/celery.py beat_schedule and bgtasks, with immediate post-commit dispatch and a recovery scan. Reserve worker capacity for publication. Use unique transactional outbox records and stable delivery IDs through the final sink.

**Rationale** PostgreSQL row locks serialize competing commands. Durable records survive worker restarts. For email require a provider accepting idempotency keys or reconciliation by delivery ID. With plain SMTP quarantine ambiguous acknowledgements for reconciliation before retry. Exactly-once external receipt cannot be guaranteed by SMTP alone.

**Alternatives considered** Long-lived ETA tasks complicate cancellation. A sent flag alone cannot close the crash window between acceptance and acknowledgement.

## Readers and caching

**Decision** Add explicit Space SSR routes before the generic project route in apps/space/app/routes.ts. Use separate authenticated preview requests. Embed a Space iframe with a small loader. Verify customer server tokens via existing PyJWT, using a private per-workspace signing secret separate from the public key. Cache only anonymous projections in Redis by workspace and committed generation, after a fresh database gate.

**Rationale** Fresh policy checks permit immediate withdrawal. A public key identifies an installation and cannot authenticate a person.

**Alternatives considered** Shared HTML caches risk stale pages and identity crossover. Per-reader caches complicate expiry and rotation.

## Operational defaults

**Decision** Use UTC rollout boundaries, a server-side beta workspace allowlist and instance feature configuration. Keep internal authoring available when distribution is off. Skip suppressed deliveries permanently. Re-enabling restores eligible live editions. Treat the latest 20 visible items as the unread window and count only reactions on visible items.

**Rationale** This bounds widget state and avoids delayed announcements after opt-out.

**Alternatives considered** Replaying the backlog could surprise subscribers. Browser-only flags leave API access uncontrolled.
