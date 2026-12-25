# Research: Vault workspace export, backup and migration

### Consistent, bounded export (FR-001–003)

**Decision.** Give Vault a workspace-scoped job and a versioned entity registry with explicit fields, dependency edges, live-parent filters and reference rules. In one PostgreSQL repeatable-read snapshot, keyset-page rows in stable type/ID order to private attempt-scoped staging. After releasing the snapshot, stream immutable asset versions or verify captured checksums and fail if a source changed. Build the archive in bounded chunks. Track part numbers, lengths and digests against a sealed inventory. Complete multipart upload only after every part verifies, then use a fenced database transition to publish the object pointer and completion event. Reap abandoned uploads and objects after a crash.

**Rationale.** The issue-centric exporter in `apps/api/plane/bgtasks/export_task.py` builds a ZIP in memory. Its serializers omit workspace-level relationships. `apps/api/plane/db/models/asset.py` supplies FileAsset metadata and `apps/api/plane/settings/storage.py` configures private S3 storage and signed downloads. Reuse the latter configuration, including internal upload and external signing endpoints.

**Alternatives considered.** Independent live queries across Celery tasks can mix snapshots. A generic ORM dump can include authentication material and deleted descendants. A single in-memory ZIP scales with total attachment bytes.

### Archive trust and recovery (FR-002, FR-013, FR-015)

**Decision.** Use a maintained streaming envelope-encryption library in framed authenticated mode with a fresh data key per archive and independently authorized workspace and platform recovery recipients. Choose a source signing key held by the deployment's key authority. Sign the versioned manifest, including archive/source identifiers, the ordered entity inventory hash and each asset's path, digest and size. Verify against locally configured source trust. Keep key identifiers and wrapped keys in the envelope. Authorize and audit recovery with a reason before releasing plaintext to a worker. For migration, authenticate both installations and authorize transfer of that archive's data key wrapped for the target authority, bound to the source, archive and destination. Preserve the source signature, and log success or failure on both sides.

**Rationale.** The existing Fernet helper in `apps/api/plane/license/utils/encryption.py` is tied to Django's SECRET_KEY and handles short configuration values. Distinct authorities, archive-sized streaming and source authentication require a separate integration. Pin additional direct dependencies using `apps/api/pyproject.toml` and `uv.lock`.

**Alternatives considered.** Sharing an installation secret across deployments would grant authority over unrelated archives. A checksum calculated from untrusted bytes alone cannot identify a trusted source.
### Recurrence and retention

**Decision.** Register one UTC minute dispatcher and a cleanup task in `apps/api/plane/celery.py`. Index policy next-due time, lock due rows, insert the scheduled job with a unique (policy, scheduled UTC instant) constraint and advance the schedule atomically. A reconciler enqueues committed pending work after broker outages. Snapshot retention and destination version at creation. A scheduled run uses a separate job from any manual run. Deny access at logical expiry, invalidate outstanding links, delete the managed object with retry and release charged bytes once deletion succeeds. Customer copies remain under customer control.

**Rationale.** The deployed Celery Beat DatabaseScheduler already runs recurring workspace maintenance. A database occurrence identity survives duplicated beat ticks and worker redelivery.

**Alternatives considered.** One periodic task per customer makes schedule changes and job deduplication span two sources of truth. The existing exporter history purge has different retention and accounting semantics.

### Destination transport and secrets

**Decision.** Stream completed ciphertext to a unique job key through S3, GCS, S3-compatible and HTTPS adapters. Use boto3/botocore signing for S3 variants and GCS's interoperable XML API with customer HMAC credentials for GCS. Document those credential types in setup. Connect through the pinned transport in `apps/api/plane/utils/url_security.py`; sign the canonical destination hostname and preserve it for TLS/SNI. Include every actual request, including multipart retries, in this policy. Require HTTPS, reject URL userinfo, reject redirects on uploads, and revalidate each bounded GET redirect when restoring. On shared Cloud permit only globally routable addresses. On self-managed deployments authorize private bucket host/address pairs explicitly while always excluding loopback, link-local and metadata ranges. Never pass the general webhook host bypass to Vault. Bind delivery attempts to immutable encrypted credential versions, return only a reference and redact query strings, headers and provider response bodies. Show delivery failures separately and allow retry during managed retention.

**Rationale.** Plane already pins resolved addresses for webhooks. A hostname check followed by an independent SDK connection would lose that guarantee. GCS interoperability supports the existing bucket abstraction and avoids requiring a new SDK.

**Alternatives considered.** Default SDK transports, transparent redirects and callback credentials stored directly in job payloads make enforcing destination restrictions and limiting secret exposure difficult.

### Audit and release controls

**Decision.** Commit publication and an outbox event with a stable event ID together. Extend `apps/api/plane/db/models/webhook.py` and the webhook settings UI with explicit opt-in to Vault audit events. Reuse signing and retry conventions in `apps/api/plane/bgtasks/webhook_task.py` for active subscriptions belonging to the publishing workspace. Expose job metadata and object key only. Keep separate durable Vault access and recovery audit rows, with a redacted request path and only approved non-sensitive query context. Exclude raw URLs, credentials and response bodies from logs. Resolve `FEATURE_VAULT` on the server, default off, using the instance configuration pattern in `apps/api/plane/license/api/views/instance.py` plus workspace cohort entitlement. Advertise effective capabilities to web settings. Check inside worker claims as well as HTTP handlers. Keep cleanup and audit delivery operational during a rollout pause.

**Rationale.** Existing webhook filters cover project resources and the existing log schema can persist full requests and responses. Explicit subscription, minimized payload and durable audit records cover Vault-specific delivery and evidence requirements.

**Alternatives considered.** Publishing to all configured webhooks discloses archive metadata to unrelated integrations. A UI-only feature toggle cannot enforce staged availability.
## Live data and references

**Decision.** Maintain a versioned registry of portable entity types, typed fields, owning ancestors, relations and embedded references. Project both records and edges from the same live snapshot. Include issue relations, page joins and nested content, comments, memberships, roles, grants and uploaded file metadata/bytes. Validate the registry against a fixture covering each supported type and its deleted ancestors.

**Rationale.** In `apps/api/plane/db/models/`, `page.py` uses project/page join rows and `asset.py` includes both foreign keys and polymorphic entity identifiers. Checking only the child's deletion timestamp misses descendants of a deleted parent. The registry lets clone remap IDs in joins and structured rich text as well as ordinary foreign keys.

**Alternatives considered.** Generic Django serialization would include instance-specific fields, bypass ownership semantics and miss object bytes.

## Restore publication and idempotence

**Decision.** Bind the target exclusively from the authenticated request. Use the workspace slug as clone's unique identifier. Allocate all clone mappings before resolving edges. In migrate mode map the source workspace to the designated target while keeping workspace-local record UUIDs. Preflight primary keys against all rows, including soft-deleted rows, and check target natural keys. Stage verified assets privately, reserve normalized target-relative paths and use create-only writes with a durable journal. Under target authorization and concurrency controls, publish metadata, relationships, invitation intents and success in one database transaction. Retry/cleanup uses the job's mappings, object ownership markers and commit record.

**Rationale.** PostgreSQL and object storage have separate transaction boundaries. Plane's file access must require committed metadata; private pre-commit bytes and journal-driven cleanup keep a failed import invisible and preserve existing objects.

**Alternatives considered.** Upserts overwrite target data. Creating workspace rows or sending invites during validation exposes partial restores.

## Target grants and identity resolution

**Decision.** Integrate the specification's Grants authority for creation, target administration, role definition and per-grant delegation. Require it wherever custom grants are involved. Recheck current authority under the final transaction. Use `User.is_email_verified` or a trusted issuer and subject binding from the auth provider. Require all available identifiers to agree. Persist an identity-bound invitation for an unknown user, including pending grant and deferred reference information. Acceptance requires authenticated identity proof and fresh grant checks. Deliver notifications from committed intents only.

**Rationale.** `apps/api/plane/db/models/user.py` defines `Account(provider, provider_account_id)`; a provider label alone cannot identify a particular self-hosted issuer. Export only identity references. `workspace.py` supplies active membership and invite uniqueness, slug uniqueness and integer roles. The checkout's base role fields cannot represent the full assumed Grants integration. An unavailable capability returns an explicit unsupported outcome before publication.

**Alternatives considered.** Matching by display name, bare subject or unverified email can misassign data and grants. Copying a source role number cannot establish delegation authority in the target.

## Transform execution

**Decision.** Implement a typed, versioned interpreter on staged record values, with explicit operation signatures, ordered application, allowlisted schema fields and helper names. Validate argument and result types, helper dependency DAG, read/write scope and resource budgets before target writes. Limit lookup to current-record JSON keys, formatting to literal text and named scalar substitutions, and numeric ordering to finite values with stable ties. Persist a job timestamp and generated ID assignments across retries.

**Rationale.** Manifests need portable deterministic semantics and repeatable application of time and ID helpers. Registry and reference validation after transformation catches dangling references and identity collisions.

**Alternatives considered.** Runtime language evaluation, arbitrary Django lookups and general-purpose template access expand manifest capabilities beyond the supported operations.

## Envelope implementation and link expiry

**Decision.** Select the AWS Encryption SDK for Python with committing, framed encryption and explicitly configured wrapping key providers. Use workspace and recovery recipients for each data key and a detached source signature over the manifest. Implement static, explicitly provisioned wrapping/signing authorities for self-managed installations through the same key-provider interface. Enforce a bounded number of encrypted data keys and trusted key IDs on read. Use an application-signed, session-checked redemption URL so a ten-minute link can be revoked immediately at archive expiry. Stream the privately acquired object with range support.

**Rationale.** The envelope must support incremental processing and multiple independent recipients. A redemption endpoint lets Plane check current membership and retention even when a member follows a previously issued URL on another device.

**Alternatives considered.** A reusable direct object-store URL can remain valid after membership changes. Buffering the entire plaintext to call a single-message encryption API breaks the large-workspace memory bound.
