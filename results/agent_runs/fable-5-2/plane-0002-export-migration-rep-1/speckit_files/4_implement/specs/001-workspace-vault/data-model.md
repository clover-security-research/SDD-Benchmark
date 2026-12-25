# Phase 1 Data Model: Workspace Export, Backup & Migration Service ("Vault")

**Feature**: `001-workspace-vault` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Two parts: (A) new database tables that run the service, and (B) the logical content of an archive.
All new models live in `apps/api/plane/db/models/vault.py`, are exported from
`plane/db/models/__init__.py`, and arrive in one migration generated with
`uv run python manage.py makemigrations db -n vault` (which also rewrites `migrations_lockfile.txt`).

Conventions: unless stated otherwise models extend `BaseModel` (UUID primary key, `created_at`,
`updated_at`, `created_by`, `updated_by`, `deleted_at`). "Never serialised" means the field appears in
no API response, webhook, notification, audit record or log line.

## A. Service tables

### A1. `VaultWorkspaceKey` — table `vault_workspace_keys`

The key that protects one workspace's archives (FR-053).

| Field | Type | Notes |
|---|---|---|
| `workspace` | OneToOne → `Workspace`, CASCADE | One key per workspace |
| `wrapped_key` | Binary | 256-bit key, AES-256-GCM-wrapped under the master key; associated data = workspace id. Never serialised |
| `master_key_id` | Char(32) | Fingerprint of the master key that wrapped it |
| `destroyed_at` | DateTime, null | Set (and `wrapped_key` blanked) when the workspace is deleted |

Rules: created lazily under `select_for_update` on first export; never returned by any API; a
destroyed key cannot be recreated for the same workspace row.

### A2. `VaultExportJob` — table `vault_export_jobs`

One run of an export (spec: *Export Job*).

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK → `Workspace`, CASCADE | Every lookup filters on it (FR-009) |
| `trigger` | Char: `manual` \| `scheduled` | |
| `schedule` | FK → `VaultBackupSchedule`, SET_NULL, null | Set for scheduled runs |
| `initiated_by` | FK → `User`, SET_NULL, null | Null for scheduled runs |
| `status` | Char: `queued` \| `running` \| `completed` \| `failed` | |
| `failure_code` | Char(64), blank | Closed set, e.g. `stalled`, `storage_error`, `initiator_not_admin`, `feature_disabled`, `internal_error` |
| `phase` | Char(32), blank | `snapshot`, `attachments`, `finalising` (progress display) |
| `progress` | JSON | Per-entity counts only |
| `started_at`, `completed_at`, `heartbeat_at` | DateTime, null | Heartbeat ≤ 60 s apart while running |
| `delivery_status` | Char: `not_applicable` \| `pending` \| `delivered` \| `failed` | |
| `delivery_attempts` | PositiveSmallInteger | ≤ `VAULT_DELIVERY_MAX_ATTEMPTS` |
| `delivery_failure_code` | Char(64), blank | Generic code only (FR-020, FR-025) |
| `delivered_at` | DateTime, null | |

Constraints and indexes:

- `UniqueConstraint(fields=["workspace"], condition=Q(trigger="manual", status__in=["queued","running"], deleted_at__isnull=True), name="vault_one_manual_export_in_flight")` (FR-005).
- Index `(workspace, -created_at)`; index `(status, heartbeat_at)` for the reaper.

State transitions:

```text
queued ──worker starts──▶ running ──archive verified──▶ completed
   │                         │
   └──stale / not authorised─┴──error / stalled / time limit──▶ failed
delivery (scheduled runs with a destination, after completed):
pending ──ok──▶ delivered        pending ──attempts exhausted──▶ failed
```

`completed` is written in the same database transaction that sets the archive to `available`.

### A3. `VaultArchive` — table `vault_archives`

The stored object an export produced (spec: *Archive*).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | The archive id written in the file header |
| `job` | OneToOne → `VaultExportJob`, CASCADE | |
| `workspace` | FK → `Workspace`, CASCADE | Source workspace; used for entitlement (FR-031) |
| `state` | Char: `assembling` \| `available` \| `purged` | Only `available` may be downloaded, delivered or imported (FR-006) |
| `storage_key` | Text | `vault/<workspace_id>/<archive_id>.pvault`, generated server-side. Never serialised (FR-012) |
| `multipart_upload_id` | Char, blank | For aborting an unfinished upload. Never serialised |
| `size_bytes` | BigInteger | |
| `ciphertext_sha256` | Char(64) | Computed while streaming |
| `format_version`, `schema_version` | PositiveSmallInteger | |
| `entity_counts` | JSON | |
| `recovery_wrap` | Binary, null | DEK sealed to the recovery public key. Never serialised |
| `recovery_key_id` | Char(64), blank | Which recovery key sealed it |
| `transfer_secret_issued_at` | DateTime, null | Enforces "shown once" (FR-054) |
| `transfer_secret_issued_by` | FK → `User`, SET_NULL, null | |
| `expires_at` | DateTime | Manual: completion + 7 days; scheduled: completion + retention (FR-015, FR-017) |
| `purged_at` | DateTime, null | |

Transitions: `assembling → available → purged`; `assembling → purged` when the job fails (multipart
aborted). Purge deletes the object, clears `recovery_wrap`, keeps the row for history.

### A4. `VaultBackupSchedule` — table `vault_backup_schedules`

| Field | Type | Validation |
|---|---|---|
| `workspace` | OneToOne → `Workspace`, CASCADE | One schedule per workspace |
| `interval_hours` | PositiveInteger | 1 – 720 (FR-016: never more often than hourly) |
| `retention_days` | PositiveSmallInteger | 1 – 365, default 30 (FR-017) |
| `is_enabled` | Boolean | False = paused |
| `next_run_at` | DateTime, null, indexed | Set by the server only |
| `last_run_at` | DateTime, null | |
| `consecutive_failures` | PositiveSmallInteger | Reset on success |

Removing a schedule soft-deletes it and its destination; existing backups keep their `expires_at`.

### A5. `VaultBackupDestination` — table `vault_backup_destinations`

| Field | Type | Validation |
|---|---|---|
| `schedule` | OneToOne → `VaultBackupSchedule`, CASCADE | One destination per schedule (FR-018) |
| `workspace` | FK → `Workspace`, CASCADE | Denormalised for scoping |
| `kind` | Char: `s3` \| `https` | |
| `endpoint_url` | URL(1024), blank | `https` only; no userinfo, query or fragment for `s3`; required for `https`; blank for AWS S3 |
| `bucket` | Char(63), blank | S3 naming rules (`^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$`) |
| `region` | Char(32), blank | `^[a-z0-9-]{1,32}$` |
| `key_prefix` | Char(255), blank | `^[A-Za-z0-9._/-]*$`, no `..`, no leading `/` |
| `auth_header_name` | Char(64), blank | `https` kind; `Authorization` or `X-…` token name; hop-by-hop and framing headers refused |
| `credentials_encrypted` | Binary | AES-256-GCM under a master-derived key; associated data = destination id + workspace id. Write-only; never serialised (FR-019) |
| `credentials_hint` | Char(8), blank | Last 4 characters of the access key id, for display |
| `status` | Char: `active` \| `suspended` | Suspended after 5 consecutive failed runs |
| `last_checked_at`, `last_check_code` | DateTime / Char(64) | Result of "test destination" (generic code) |

The outbound policy ([research § 9](./research.md)) is evaluated when the destination is saved and
again on every connection.

### A6. `VaultImportJob` — table `vault_import_jobs`

One clone or migrate (spec: *Import Job*).

| Field | Type | Notes |
|---|---|---|
| `mode` | Char: `clone` \| `migrate` | |
| `initiated_by` | FK → `User`, CASCADE | |
| `target_workspace` | FK → `Workspace`, CASCADE, null | Migrate: set at creation. Clone: set when the job commits |
| `target_slug`, `target_name` | Char | Clone only; slug validated with the existing `slug_validator` |
| `source_kind` | Char: `export` \| `upload` \| `url` | |
| `source_archive` | FK → `VaultArchive`, SET_NULL, null | `export` source |
| `source_upload` | FK → `VaultUpload`, SET_NULL, null | `upload` and `url` sources |
| `source_host` | Char(255), blank | Hostname of a `url` source for the audit trail; the full URL is not stored |
| `acknowledged_deleted_data_warning` | Boolean | Must be true to start |
| `status` | Char: `queued` \| `fetching` \| `verifying` \| `validating` \| `writing` \| `completed` \| `failed` \| `rejected` | `rejected` = the archive or request was refused before any write |
| `failure_code` | Char(64), blank | Closed set (see contract) |
| `summary` | JSON | Records per entity, members added, invitations sent, roles, dropped references, seat shortfall |
| `conflicts` | JSON | ≤ 100 entries `{entity, id, kind}` |
| `started_at`, `completed_at`, `heartbeat_at` | DateTime, null | |

The transfer secret is passed to the task as an argument-encrypted value (wrapped under the master
key with the job id as associated data, held in Redis with a short TTL) and never stored on the row.

Visibility: migrate jobs through the target workspace (admins only); clone jobs through
`/api/vault/clones/` by `initiated_by` only.

### A7. `VaultUpload` — table `vault_uploads`

A staged archive awaiting import (uploaded by an admin or fetched from a URL).

| Field | Type | Notes |
|---|---|---|
| `owner` | FK → `User`, CASCADE | |
| `workspace` | FK → `Workspace`, CASCADE, null | Null for clone uploads |
| `storage_key` | Text | `vault/uploads/<id>`, server-generated. Never serialised |
| `size_bytes` | BigInteger, null | From object metadata after upload |
| `status` | Char: `pending` \| `ready` \| `consumed` \| `expired` | |
| `expires_at` | DateTime | Creation + 24 h; swept hourly |

### A8. `VaultAuditLog` — table `vault_audit_logs`

Append-only (spec: *Audit Record*, FR-013). Extends `models.Model` directly — no soft delete, no
update path, no delete endpoint.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | |
| `workspace` | FK → `Workspace`, CASCADE | Indexed with `created_at` |
| `actor` | FK → `User`, SET_NULL, null | Null for system or operator actions |
| `actor_label` | Char(255), blank | Operator name for recovery actions |
| `action` | Char | `export_started`, `download_link_issued`, `transfer_secret_issued`, `schedule_created`, `schedule_updated`, `schedule_deleted`, `destination_saved`, `destination_removed`, `import_started`, `import_completed`, `import_rejected`, `recovery_key_used`, `recovery_key_rotated` |
| `target_type`, `target_id` | Char / UUID | Job, schedule or archive id |
| `metadata` | JSON | Filtered by a per-action key allow-list; never URLs, keys, storage locations or credentials |
| `ip_address` | GenericIPAddress, null | |
| `created_at` | DateTime | |

### A9. Changes to existing models

- `Webhook.vault = BooleanField(default=False)` — opt-in for the "export completed" event.
- No change to `ExporterHistory`, `Importer`, `Workspace`, `WorkspaceMember` or `FileAsset`.

### A10. Relationships

```text
Workspace 1─1 VaultWorkspaceKey
Workspace 1─* VaultExportJob 1─1 VaultArchive
Workspace 1─1 VaultBackupSchedule 1─1 VaultBackupDestination
VaultBackupSchedule 1─* VaultExportJob (trigger = scheduled)
Workspace 1─* VaultImportJob (migrate)      User 1─* VaultImportJob (clone, before the workspace exists)
VaultImportJob *─1 VaultArchive | VaultUpload
Workspace 1─* VaultAuditLog
```

Workspace deletion: soft delete stops dispatch (dispatcher and tasks filter on a live workspace); the
hourly purge deletes every stored object of a soft-deleted workspace and destroys its key; the later
hard delete cascades the rows.

## B. Archive content model

Format details are in [contracts/archive-format.md](./contracts/archive-format.md). Every entity is
declared once in `plane/utils/vault/entities.py` with: model, explicit field allow-list, foreign keys
(and which entity each points to), parent chain for liveness, natural-key uniqueness to pre-check on
migrate, HTML fields to sanitise, and transformable fields.

### B1. Entities exported (schema version 1)

Order is dependency order (a row's references always point to an earlier file or the same file).

| # | Entity file | Source model | Parents that must be live |
|---|---|---|---|
| 1 | `roles` | built-in role catalogue (see research § 14) | — |
| 2 | `members` | `WorkspaceMember` + `User`/`Account` identity reference | workspace |
| 3 | `people` | identity references of non-members referenced by content | — |
| 4 | `projects` | `Project` | workspace |
| 5 | `project_members` | `ProjectMember` | project, member |
| 6 | `states` | `State` (all groups, including triage) | project |
| 7 | `labels` | `Label` | project (when project-scoped) |
| 8 | `estimates`, `estimate_points` | `Estimate`, `EstimatePoint` | project |
| 9 | `issue_types`, `project_issue_types` | `IssueType`, `ProjectIssueType` | project |
| 10 | `cycles` | `Cycle` | project |
| 11 | `modules`, `module_members`, `module_links` | `Module`, `ModuleMember`, `ModuleLink` | project, module |
| 12 | `issues` | `Issue` (including archived, draft and triage work items) | project, parent issue |
| 13 | `issue_assignees`, `issue_labels`, `issue_links`, `issue_relations`, `cycle_issues`, `module_issues`, `issue_sequences` | corresponding models | issue (both ends for relations), label/cycle/module |
| 14 | `intakes`, `intake_issues` | `Intake`, `IntakeIssue` | project, issue |
| 15 | `comments` | `IssueComment` | issue, project |
| 16 | `issue_reactions`, `comment_reactions` | `IssueReaction`, `CommentReaction` | issue / comment |
| 17 | `pages`, `project_pages`, `page_labels` | `Page`, `ProjectPage`, `PageLabel` | page, parent page, project |
| 18 | `views` | `IssueView` | project (when project-scoped) |
| 19 | `attachments` | `FileAsset` (`is_deleted=False`, `is_uploaded=True`) | owning issue / comment / page / project |

Universal filter for every row: `deleted_at IS NULL` on the row and on every parent in its chain
(FR-003). People are referenced by an opaque `person_ref` that is local to the archive.

### B2. Never exported

Passwords and hashes, sessions, API tokens, webhooks and their secrets, integration and OAuth
credentials (`Account` tokens), backup destinations and credentials, Vault keys, Vault jobs and audit
logs (FR-004); and, by scope decision: activity history, notifications, subscribers, mentions, votes,
per-user properties/preferences/favourites/recent visits/stickies, drafts (`DraftIssue*`), deploy
boards and public members, version history (`IssueVersion`, `IssueDescriptionVersion`,
`PageVersion`, `PageLog`), analytics, `description_binary`.

A unit test fails if any exported field name matches a secret pattern (`password`, `token`, `secret`,
`key` outside an approved list) or if a model gains a field that is on neither the allow-list nor an
explicit exclusion list.

### B3. Member and role records

```text
member:  { person_ref, email, sso: [{provider, subject}], display_name, role, is_active }
person:  { person_ref, email, sso: [...], display_name }           # referenced non-members
role:    { key, name, builtin: true|false, permissions: [string] } # builtin keys: admin, member, guest
```

No other user attribute is exported. Import resolution (FR-037 – FR-039): verified match → direct
membership at `min(archived, importer)`; otherwise an invitation at the same capped role; existing
members in a migrate target are untouched.

### B4. Protected fields (FR-050)

No transform may target, on any entity: `id`, `workspace`, `project`, any foreign key, `person_ref`,
`role`, `permissions`, `created_by`, `updated_by`, `created_at`, `updated_at`, `deleted_at`,
`archived_at`, `owned_by`, `actor`, `is_active`, attachment `label`, `sha256`, `size`,
`asset`/storage fields, `external_id`, `external_source`, `sequence_id`. Transformable fields are an
explicit allow-list per entity (for example `issues`: `name`, `priority`, `sort_order`,
`description_html`, `start_date`, `target_date`, `state_group`; `states`: `name`, `color`, `group`,
`sequence`; `projects`: `name`, `description`, `identifier`), and the transformed record is
re-validated against the entity schema.

### B5. Validation rules applied to every imported row

1. Only allow-listed fields; unknown field → reject.
2. Types, lengths and choices match the model field.
3. `id` is a UUID, unique within its file.
4. References resolve inside the archive or are nulled/dropped (FR-034).
5. A deletion marker skips the row and its dependants (FR-036).
6. HTML fields are sanitised; asset references inside HTML are remapped or removed.
7. `workspace` is always the target; `project` is always the mapped in-archive project.
