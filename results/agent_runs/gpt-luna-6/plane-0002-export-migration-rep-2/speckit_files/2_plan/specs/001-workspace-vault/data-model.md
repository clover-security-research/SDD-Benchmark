# Workspace Vault Data Model

This model distinguishes Vault control records stored in PostgreSQL from workspace records serialized into an archive. Existing Plane domain records retain their current models and constraints; this feature adds Vault control models and a versioned archive representation.

## Persisted Vault records

### ExportJob

One manually requested export or one scheduled backup run.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | UUID primary key | Job identity |
| `workspace` | FK to `Workspace`, required | Data scope |
| `requested_by` | nullable FK to `User` | Actor; null for service-triggered schedules |
| `schedule` | nullable FK to `BackupSchedule` | Set only for scheduled runs |
| `source` | enum: `manual`, `scheduled` | Distinguishes manual concurrency from scheduled jobs |
| `status` | enum: `queued`, `processing`, `completed`, `failed` | Durable worker state |
| `progress` | JSON, allowlisted counters/phase | Bounded status reporting |
| `object_key` | nullable string | Private platform object key; never a public URL |
| `archive_size` | nullable integer | Completed encrypted object size |
| `archive_sha256` | nullable string | Ciphertext integrity reference |
| `schema_version` | nullable string/integer | Archive format version |
| `error_code`, `error_detail` | nullable strings | Stable, safe failure report |
| `scheduled_for` | nullable timestamp | Dispatcher idempotency key component |
| `expires_at` | nullable timestamp | Retention expiry |
| audit fields | inherited from `BaseModel` | Creation/update actor and timestamps |

**Relationships and constraints**: belongs to one workspace; optionally belongs to one schedule; one active manual job per workspace is enforced with a database constraint or transaction lock on `(workspace, source=manual, status in queued/processing)`. Scheduled job enqueue is idempotent on `(schedule, scheduled_for)`. A destination delivery result may be stored as a child delivery row or structured per-destination result attached to this job.

**Validation**: only `completed` jobs with an object key and verified archive metadata are downloadable; active manual uniqueness excludes scheduled runs; failure records never expose provider credentials or internal exception text.

### BackupSchedule

Recurring configuration that produces scheduled `ExportJob` records.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | UUID primary key | Schedule identity |
| `workspace` | FK to `Workspace`, required | Schedule owner/scope |
| `enabled` | boolean | Whether dispatcher may enqueue runs |
| `cron_expression` | validated recurring expression | Recurrence definition |
| `timezone` | valid IANA timezone, default `UTC` | Interprets recurrence |
| `retention_days` | positive integer, default `30` | Expiry for generated archives |
| `destination` | nullable FK to `BackupDestination` | Optional customer-controlled delivery |
| `next_run_at` | timestamp | Indexed dispatcher due-time cursor |
| `last_run_at` | nullable timestamp | Operational visibility |
| audit fields | inherited from `BaseModel` | Change tracking |

**Relationships and constraints**: belongs to one workspace, optional destination must belong to the same workspace. An indexed `(enabled, next_run_at)` supports the periodic dispatcher. Validate recurrence before saving and apply configured minimum/maximum retention bounds.

**State transitions**: enabled schedules remain enabled across individual run outcomes; admins may enable/disable or update them. A due schedule is claimed atomically, a job is enqueued once for its `scheduled_for`, then `next_run_at` advances.

### BackupDestination

Customer-owned delivery configuration. Read serializers omit credential material; create/update accepts credentials as write-only values.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | UUID primary key | Destination identity |
| `workspace` | FK to `Workspace`, required | Tenant scope |
| `name` | non-empty string | Admin display name |
| `provider` | enum: `s3`, `gcs`, `https` | Selects adapter |
| `configuration` | JSON without raw secrets | Bucket, region, endpoint, object path or HTTPS URL |
| `encrypted_credentials` | authenticated ciphertext, nullable | Write-only encrypted secret/config fields |
| `is_active` | boolean | Disable without deleting schedule history |
| `last_validated_at` | nullable timestamp | Most recent successful connectivity check |
| `last_error_code` | nullable string | Safe connection status |
| audit fields | inherited from `BaseModel` | Change tracking |

**Validation**: HTTPS provider URLs require `https`; S3-compatible custom endpoints and HTTPS targets reject unsafe IPs and are rechecked/pinned at use. GCS bucket names and required service-account/workload credentials are provider-validated. Secrets are encrypted before persistence, omitted from output, and decrypted only inside workers.

### ImportJob

Asynchronous archive validation and restoration into a target workspace.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | UUID primary key | Import identity |
| `target_workspace` | FK to `Workspace`, nullable for a not-yet-created clone target | Restore target |
| `requested_by` | FK to `User` | Actor and clone workspace owner/admin |
| `mode` | enum: `clone`, `migration` | Identifier and target behavior |
| `source_kind` | enum: `upload`, `https_url` | How archive bytes arrive |
| `source_url` | nullable HTTPS URL | Remote source; credentials in URLs rejected |
| `staging_object_key` | nullable string | Private uploaded/fetched archive location |
| `status` | enum: `queued`, `processing`, `completed`, `failed` | Durable worker state |
| `progress` | JSON, allowlisted counters/phase | Validation/restore progress |
| `target_workspace_id` | nullable UUID | Clone target after creation |
| `id_mapping` | private JSON or staging reference | Source-to-target UUID mapping for clone mode |
| `error_code`, `error_detail` | nullable strings | Safe actionable failure result |
| `started_at`, `finished_at` | nullable timestamps | Lifecycle visibility |
| audit fields | inherited from `BaseModel` | Creation/update actor and timestamps |

**Relationships and constraints**: target must be administered by `requested_by` at initiation; migration target is required and fixed. Clone creates a new workspace and assigns `requested_by` admin membership. Staging key is private and deleted according to job cleanup policy.

**Validation**: validate archive encryption, schema version, integrity digests, entity references, supported declarative transform operations, and required assets before any model writes. Migration IDs must not resolve to rows in a different workspace. A failed restore is never represented as completed.

**State transitions**: `queued -> processing -> completed|failed`. Retriable infrastructure failures may return to `queued` with retry metadata, without duplicating target records or outbound deliveries.

### VaultAuditEvent

Append-only security and operations record for export access and import outcomes.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | UUID primary key | Event identity |
| `workspace` | FK to `Workspace` | Tenant scope |
| `actor` | nullable FK to `User` | User or system actor |
| `export_job` | nullable FK to `ExportJob` | Related export |
| `import_job` | nullable FK to `ImportJob` | Related restore |
| `event_type` | enum: export requested/started/completed/failed, status viewed, download link issued, import requested/started/completed/failed | Event action |
| `occurred_at` | timestamp, indexed | Ordering and retention |
| `metadata` | JSON allowlist | Request correlation and safe summaries; never signed URLs, archive contents, or secrets |

**Validation**: events are insert-only from application paths; event queries are workspace scoped and do not return secret or archive payload data. Record access events after successful authorization, including denied import attempts where a workspace/actor can be identified.

### VaultWorkspaceKey

Versioned key metadata supporting workspace and platform recovery routes.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | UUID primary key | Key record identity |
| `workspace` | FK to `Workspace`, required | Workspace key scope |
| `key_version` | positive integer | Rotation/version tracking |
| `wrapped_workspace_key` | authenticated ciphertext | Wrapped random workspace data key |
| `recovery_key_id` | string | Identifier for platform recovery-key version |
| `is_active` | boolean | New exports use the active key |
| `created_at` | timestamp | Key lifecycle metadata |

Raw key bytes are never persisted. Each random archive data key is wrapped twice: once using the workspace data key and once using the configured platform recovery key. Both wraps and their key identifiers/versions are stored in the archive manifest. The workspace key itself is stored only in wrapped form in this model. Recovery key material is supplied through protected runtime secrets, not model fields or repository files.

## Archive domain entities

These are portable record shapes, not new Django rows. All data entries are versioned and workspace-scoped.

### WorkspaceArchive / Manifest

Contains format/schema version, source workspace stable identity and display metadata, creation time, supported entity list and counts, archive digest declarations, encryption algorithm/key identifiers, transform-set version, and asset index. The manifest is declarative and cannot name importable Python code or arbitrary commands.

### Workspace content records

Archive record files cover workspace metadata and supported live content: projects and project configuration; issues and their state, assignee, label, module, cycle, relation, subscriber and comment links; pages and page content/version references as supported; workspace/project memberships and grants; labels, states, cycles, modules, custom role definitions/grants; and other supported dependencies needed to preserve foreign-key relationships.

Records carry their source UUID and typed references. Clone restore rewrites UUID references using `id_mapping`; migration restore keeps source IDs. Export querysets use the normal soft-delete-filtering managers and separately omit deleted/unuploaded assets. Restore creates active records and does not import deletion timestamps.

### Membership, role, and invitation records

Members carry normalized matching identifiers (email and supported external identity), workspace/project role grants, active status, and relevant access metadata. Imported identities matching a target-platform account join the target with supported grants. Unmatched identities become pending workspace invitations. Unknown or unsupported grants must yield a compatibility error or an explicit supported permission mapping; never elevate a user by coercion.

### Asset

An asset entry has a stable archive asset reference, original filename/content type/size, digest, source `FileAsset` metadata and relationship references, plus a separate byte entry. Restore validates bytes and digest, writes bytes to platform storage, then creates a target `FileAsset` with remapped workspace/project/content FKs and active uploaded state. An unavailable or mismatched required asset fails validation and identifies its record reference.

## Integrity and reference rules

- The manifest declares an allowlisted schema version and each payload entry's byte length and SHA-256 digest.
- The archive's authenticated encryption tag is verified before parsing content; each declared entry digest and the manifest's canonical digest are checked before restore writes.
- Vault archives use 30-day default retention; a schedule's supported `retention_days` value overrides the default for runs created by that schedule.
- Foreign keys must resolve to a record in the archive, an explicitly supported platform identity, or an allowed nullable/external reference. Unsupported transform directives stop import.
- Entity serializers define an explicit field allowlist. Credentials, signed URLs, transient runtime state, and soft-deleted rows are not serialized.
- A report may include counts and missing-asset record references, but never sensitive payload data or credentials.
