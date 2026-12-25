# Phase 0 decisions

## Authorization and identity

**Decision** — Add a default-off workspace entitlement and a server-side Grants interface for settings administration, delegation and role assignment. Supply a local implementation backed by active WorkspaceMember admin role 20 and explicit supported permission definitions. Require authoritative external Grants decisions for enterprise permissions beyond the local catalog. Deny unavailable or stale decisions. Use User.is_email_verified and trusted Account(provider, provider_account_id) bindings.

**Rationale** — In apps/api/plane/app/permissions/workspace.py, WorkSpaceAdminPermission also admits ordinary members. The checkout has numeric roles and no complete custom Grants service. WorkspaceOwnerPermission provides the narrower admin precedent.

**Alternatives considered** — UI checks, unverified email and importing source privileges as operator authority all fail to establish current rights.

## Consistency and background work

**Decision** — Use PostgreSQL constraints, repeatable-read export inventories, private staging and Celery workers. Beat scans indexed UTC due times each minute. Pin a maintained five-field cron parser through uv for next-occurrence calculation. Use standard cron day-of-month/day-of-week OR semantics when both are restricted.

**Rationale** — plane/celery.py already registers periodic tasks. Persisting occurrences and a dispatch outbox survives retries and broker outages. Stage ordered database rows before network transfer to bound snapshot lifetime.

**Alternatives considered** — A process mutex misses other workers. Reusing ExporterHistory would couple backups to the eight-day cleanup in plane/bgtasks/exporter_expired_task.py. Preserve that creation-based cutoff for manual copies only.

## Portable protection

**Decision** — Use pinned cryptography primitives with managed key wrapping and detached source signatures. Provision trusted issuer keys and approved cross-instance unwrap access out of band. Require separate platform recovery approval. Use private multipart storage via plane/settings/storage.py and boto3.

**Rationale** — Members need a stable GET capability while recovery and issuer trust have independent authorization. A short-lived encrypted database cache permits atomic reuse across devices.

**Alternatives considered** — Django SECRET_KEY cannot provide independent workspace recovery. A digest alone cannot establish origin. A single in-memory encrypted buffer scales with archive size.

## Transfer and restore

**Decision** — Share a restricted HTTPS transport across remote input, signed S3 requests, GCS and receivers. Use botocore signing and GCS XML API HMAC credentials for a bounded initial credential format. Stage normalized rows and mappings in PostgreSQL with indexed joins.

**Rationale** — Provider clients with independent redirects or DNS lookups cannot guarantee the checked peer. Durable mappings support cycles and large imports.

**Alternatives considered** — Direct extraction to live storage complicates rollback. General template engines and dynamic Python helpers exceed the specified data-only language. Per-row ORM writes during validation expose partial results.
