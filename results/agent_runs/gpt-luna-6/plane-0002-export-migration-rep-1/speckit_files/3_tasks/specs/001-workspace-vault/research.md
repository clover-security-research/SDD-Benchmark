# Research: Workspace Vault

## Resolved Technical Context

No `NEEDS CLARIFICATION` items remain in the plan. Repository research and design choices are recorded below. The specification does not define an archive key handoff, archive wire format, scheduler ownership model, or how imports avoid partial outcomes; the decisions below resolve those implementation questions for planning.

## Decisions

### 1. Implement Vault in the existing Django API and web app

**Decision**: Add a Vault domain package, models, DRF route group, and Celery tasks to `apps/api/plane`; add the interface to the existing workspace settings web app.

**Rationale**: The API already runs Django 5.2/DRF 3.18 on Python 3.12, and existing long-running exports create a database row, enqueue a Celery task, then update the row with status and outcome. The web app already has an exports settings route and Plane API clients. This keeps authorization, migrations, object storage, and deployment in the systems that own them.

**Alternatives considered**: A new service would need to duplicate Plane identity, membership, storage, deployment, and migration concerns. Extending `ExporterHistory` would entangle full workspace archives and restore with its issue-only CSV/JSON/XLSX semantics and long-lived signed URL fields.

**Repository evidence**: `apps/api/plane/app/views/exporter/base.py`, `apps/api/plane/bgtasks/export_task.py`, `apps/api/plane/app/urls/exporter.py`, `apps/api/plane/db/models/exporter.py`; `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/page.tsx`; `apps/web/services/integrations/`.

### 2. Use separate Vault persistence and authenticated job endpoints

**Decision**: Add separate export/import job, backup policy, destination, and Vault audit models. Export and import APIs return job IDs and state; clients poll status and request content through an authenticated endpoint. Enforce workspace role checks against the relevant source or target workspace on each request.

**Rationale**: `ExporterHistory` is scoped to issue exports and currently gives access only to an initiating user. The Vault spec grants downloads to current workspace members and requires reauthorization after membership changes. Dedicated models allow the additional lifecycle, credential redaction, and retention data without changing existing behavior.

**Alternatives considered**: Reuse `ExporterHistory` with additional type values, or return presigned object URLs. The former carries incompatible assumptions; the latter exposes reusable bearer URLs and cannot re-check current membership on resumed range requests.

**Repository evidence**: Workspace authorization is implemented in `plane.app.permissions` and `plane.utils.permissions.workspace`; API views and URL groups are organized under `plane.app/views` and `plane.app/urls`.

### 3. Use a versioned encrypted portable archive with passphrase key wrapping

**Decision**: Use a single `.pvault` envelope with a versioned header, a canonical manifest, and an AES-256-GCM encrypted content stream. Generate a random per-archive data key; wrap it with a key derived from an admin-managed archive passphrase using a versioned PBKDF2-SHA256 configuration. Store the salt, KDF parameters, nonce, wrapped key, schema version, and plaintext content digest in the envelope. Never store the passphrase itself. Require the passphrase again for import on another instance. Use a separate operator recovery key envelope for recovery actions, with an immutable audit record.

**Rationale**: The spec requires encrypted archives, integrity checking, self-managed/cloud portability, and recovery when workspace-key access is unavailable, but does not define how another instance can decrypt an archive. Passphrase wrapping allows the archive and its unlock secret to travel separately without a source-instance dependency. `cryptography` is already a declared API dependency.

**Alternatives considered**: Encrypting only the S3 object with an instance key is simpler but prevents a different instance from importing the downloaded archive. Embedding a raw data key in the archive does not protect confidentiality. Requiring all deployments to share a global private key is incompatible with independent self-managed installations. Adding the passphrase requirement is a deliberate inferred product detail; it should be reflected in the import/export UI and end-user help during implementation.

**Security requirements**: Use authenticated encryption and fail closed on authentication or digest mismatch. Passphrases, derived keys, and recovery material must never enter job status, task arguments, logs, audit payloads, or webhook payloads. For scheduled backups, persist only encrypted key material under the instance-managed secret key; expose credential presence, never its value.

### 4. Keep archive content and transforms deterministic and declarative

**Decision**: Represent the manifest and records as versioned JSON metadata plus binary attachment entries with stable workspace-relative paths. Pin entity ordering and field allowlists. Store transform directives as declarative JSON operation IDs with validated parameters; resolve them only through a fixed registry and apply them in declared order.

**Rationale**: Cross-instance import needs a stable interchange boundary independent of Django model implementation details. The spec forbids arbitrary archive code and requires deterministic transformations. A registry is inspectable and testable, unlike executable helper modules embedded in an archive.

**Alternatives considered**: Pickle, Python module helpers, or direct Django fixture serialization. Those couple import to runtime internals and/or allow unsafe executable data. An undocumented ad hoc JSON export would lack a stable schema version and migration contract.

### 5. Stream export work and stage import effects before publish/apply

**Decision**: Query records in bounded batches and stream the encrypted archive and attachment data into temporary object storage. Use a database snapshot for the export read phase and explicit live-record filters. Mark an export complete only after the object is finalized and manifest counts/digest agree. For imports, validate the full manifest, integrity, transforms, and target conflicts before database writes; stage attachments first and perform record writes in a transaction, with cleanup for staged objects after failure.

**Rationale**: The SC-001 target (100,000 issues in under 20 minutes) excludes unbounded in-memory serialization. Pre-validation and transaction boundaries prevent a failed job from appearing successful or exposing a partial restore. Object-store writes cannot share a PostgreSQL transaction, so staging and compensating cleanup are required.

**Alternatives considered**: Building the archive in an `io.BytesIO` buffer or applying rows as they are parsed can exhaust worker memory and leave partial restore state. Copying attachments after commit can expose restored records with missing files.

**Tradeoff to monitor**: A repeatable-read export can hold a database snapshot for a long task. Measure duration and vacuum impact at the 100,000-issue target; split the implementation into a manifest snapshot plus stable keyset batches only if the required consistency can be preserved.

### 6. Use a persisted due-time scanner for recurring backups

**Decision**: Store schedule/timezone/next-run state in the backup policy. A periodic Celery beat task claims due policies using row locks, advances the next-run time idempotently, creates a backup job, and dispatches it. Use separate cleanup jobs for retention expiry.

**Rationale**: Existing schedules in `plane/celery.py` are fixed global periodic tasks. Per-workspace configurable schedules and policy changes require persisted per-policy due state; a beat scanner uses existing worker infrastructure and handles many workspaces without registering dynamic beat entries.

**Alternatives considered**: One static beat entry per workspace does not scale and complicates lifecycle management. Celery ETA tasks alone lose schedule ownership and recovery state when configuration changes or messages are lost.

### 7. Reuse the repository's pinned outbound URL client

**Decision**: Use `plane.utils.url_security.pinned_fetch_following_redirects` for import URL retrieval and outbound HTTPS delivery, with strict HTTPS-only policy for customer destinations, bounded response/transfer sizes, timeouts, and redirect limits. Validate the resolved destination again on every redirect and actual connection.

**Rationale**: The helper validates and pins a resolved address to avoid DNS rebinding and manually validates redirects. This directly supports the spec's requirement to block private, loopback, link-local, metadata, and changing-address targets before contact.

**Alternatives considered**: `requests.get(..., allow_redirects=True)` and save-time-only DNS validation are vulnerable to re-resolution and redirect bypass. A second security implementation would risk inconsistent URL policy.

**Repository evidence**: `apps/api/plane/utils/url_security.py`, `apps/api/plane/utils/ip_address.py`, and existing URL security unit tests.

### 8. Reuse webhook transport but define a Vault payload allowlist

**Decision**: Add Vault completion/outcome events to the existing webhook dispatch path. Send only event type, workspace/job identifiers, timestamps, and success/failure outcome code; do not send archive URLs, passphrases, destination credentials, or exception text that may contain secrets.

**Rationale**: The repository already has retrying webhook delivery and bounded logs. Explicit allowlisting satisfies the spec while preventing Vault-specific secret leakage through generic error serialization.

**Alternatives considered**: A new webhook subsystem duplicates delivery and retry behavior. Forwarding full job/destination model serialization risks exposing secrets.

**Repository evidence**: `apps/api/plane/bgtasks/webhook_task.py`.

### 9. Add a distinct Vault settings experience and localization

**Decision**: Keep existing `/settings/exports` for issue table exports and add a Vault-specific workspace settings route, service, types, and components. Use typed Plane API service conventions and SWR polling/revalidation for job status. Add source English strings and synchronize every locale.

**Rationale**: The existing export experience covers only project issue exports. Combining it with full archive, scheduled policy, and import controls would blur permissions and lifecycle states. The settings route, workspace permissions hooks, and page layouts are reusable.

**Alternatives considered**: Replacing the existing page would be a breaking semantic change; putting restore/import in the project issue exporter would misrepresent target-workspace authorization.

**Repository evidence**: `apps/web/components/exporter/`, `apps/web/services/integrations/integration.service.ts`, `apps/web/components/settings/workspace/sidebar/`, `packages/types/src/settings.ts`, and `packages/i18n/src/locales/`.

## External Contract and Operational Notes

- Proposed route and payload shapes are in [contracts/api.md](contracts/api.md).
- Persistent models and lifecycle rules are in [data-model.md](data-model.md).
- The web settings route needs explicit UI for passphrase entry and clear guidance to keep it separate from the archive. Passphrases must never be recoverable from Vault status.
- Destination credential encryption depends on a stable instance-managed encryption key and an operational rotation plan. If the repository's existing `SECRET_KEY`-derived Fernet helper is reused, do not silently accept its error-to-empty-string behavior for Vault secrets; Vault encryption/decryption must fail closed.
- Add generated Django migrations with the repository's `makemigrations` wrapper/workflow and commit `apps/api/migrations_lockfile.txt` changes with them.
- Update all locale JSON files with the English source keys and run `pnpm --filter=@plane/i18n sync:check --ci` during implementation verification.
