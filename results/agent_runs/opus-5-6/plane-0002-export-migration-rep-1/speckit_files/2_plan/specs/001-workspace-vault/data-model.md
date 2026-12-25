# Data Model: Workspace Vault

**Plan**: [plan.md](./plan.md) | **Decisions**: [research.md](./research.md)

New models are in `apps/api/plane/db/models/vault.py`. Those marked **B** extend `BaseModel`; the others use a plain model, so `hard_delete` does not touch them. "Encrypted" means encrypted by the key provider and bound to the row's ID.

## Entities

### VaultWorkspaceSettings (B)

| Field | Notes |
|---|---|
| `workspace` | One to one, cascade |
| `recovery_enabled` | Default true |
| `recovery_changed_by`, `recovery_changed_at` | Who acknowledged the change |

### VaultWorkspaceKey

| Field | Notes |
|---|---|
| `id` | Named in the archive's workspace slot |
| `workspace` | Cascade: permanent deletion removes every copy |
| `version`, `is_active` | Unique (`workspace`, `version`); one active key per workspace |
| `provider_key_id`, `wrapped_key` | Encrypted key |
| `recovery_wrapped_key`, `recovery_key_id` | Empty when recovery is off |

A key version is kept for as long as its workspace exists, because customer-held archives may still need it.

### VaultExportJob (B)

| Field | Notes |
|---|---|
| `workspace` | Cascade |
| `trigger` | `manual`, `scheduled` |
| `status` | `queued`, `running`, `completed`, `failed`, `skipped` |
| `initiated_by` | Null for scheduled runs, or if the user is removed |
| `schedule`, `scheduled_for` | Unique together when set |
| `run_token`, `heartbeat_at`, `progress` | Crash recovery |
| `started_at`, `completed_at`, `reason` | `reason` is a readable, safe message |
| `counts`, `warnings` | JSON |
| `transfer_key` | Encrypted; erased when a manual job ends |

**Constraints**: at most one row per workspace with `trigger=manual` and status `queued` or `running`; the same for `scheduled`.

```text
queued ─claim─▶ running ─publish─▶ completed
   └──────────────┴─────error or lost worker─────▶ failed
skipped (created only when a scheduled run is already in progress)
```

Every change out of `running` requires the matching `run_token`.

### VaultArchive (B)

| Field | Notes |
|---|---|
| `job` | One to one |
| `workspace`, `workspace_key` | |
| `stored_object` | ID in the ledger; never exposed |
| `format_version`, `size_bytes`, `content_sha256`, `is_transferable` | |
| `expires_at` | Manual: 7 days. Scheduled: the schedule's retention |
| `purged_at` | Set once removal is confirmed |

Usable only while not purged, not expired, and the workspace is not deleted.

### VaultStoredObject

Ledger of everything written to the Vault bucket. No foreign keys.

| Field | Notes |
|---|---|
| `key`, `purpose` | `archive`, `upload`, `import_source`; restored attachments are tracked with their own bucket |
| `bucket`, `multipart_upload_id` | |
| `workspace_id`, `owner_id` | Plain UUIDs |
| `state` | `writing`, `live`, `deleting`, `deleted` |
| `delete_after` | Set when the row is created, and extended on success |

A row is created before the object. The sweep removes objects past `delete_after`, and those whose owner no longer exists. A restored attachment's row is removed in the same transaction that creates its `FileAsset`, which hands ownership to the application.

### VaultDestination (B)

| Field | Notes |
|---|---|
| `workspace`, `name`, `type` | `s3`, `gcs`, `s3_compatible`, `https` |
| `endpoint_url`, `bucket`, `region`, `prefix` | Validated by type |
| `credentials`, `signing_secret` | Encrypted, write-only |
| `confirmed_by`, `confirmed_at` | |
| `paused_at`, `pause_reason` | Set when `confirmed_by` is no longer an active admin |

Admin rights of `confirmed_by` are checked at every delivery, and every 5 minutes so that admins are told promptly.

### VaultSchedule (B)

| Field | Notes |
|---|---|
| `workspace`, `destination` | Destination is optional, set null |
| `frequency`, `minute`, `hour`, `weekday`, `day_of_month` | |
| `retention_days` | 1 to 365, default 30, enforced by a check constraint |
| `is_active`, `next_run_at`, `last_run_at` | Indexed on active and next run |
| `transfer_key` | Encrypted, when transferable |

Times follow the workspace's timezone; `next_run_at` is recalculated when it changes. A time skipped by a clock change runs at the next valid minute, and a repeated time runs once. A new retention period applies to later backups.

### VaultDelivery (B)

`job`, `destination` (set null), `destination_name`, `status` (`pending`, `delivering`, `delivered`, `failed`, `paused`), `attempts` (at most 4), `next_attempt_at`, `delivered_at`, `error_code`, and the run token and heartbeat used by jobs. Unique per job and destination.

### VaultImportJob (B)

| Field | Notes |
|---|---|
| `request_workspace` | Workspace in the path |
| `target_workspace` | Null for a clone until it commits |
| `target_slug`, `target_name`, `mode` | `clone`, `migrate` |
| `source_type`, `source_ref` | `url`, `upload`, `export`. A URL is stored encrypted, since it may contain a token, and erased after fetching |
| `transfer_key` | Encrypted; erased when the job ends |
| `source_object_etag` | Ties verification to writing |
| `source_workspace_id`, `source_proven` | From the key record and origin MAC only |
| `status`, `run_token`, `heartbeat_at`, `reason_code` | |
| `review`, `review_version`, `choices`, `report` | JSON |
| `id_namespace` | Random, for new identifiers |
| `initiated_by`, `confirmed_at` | |

**Constraint**: one job in a non-final status per target slug.

```text
queued ▶ fetching ▶ verifying ▶ analyzing ▶ awaiting_review ─confirm▶ importing ▶ completed
any state before commit ▶ failed or cancelled
awaiting_review ─24 hours▶ cancelled
```

### VaultPendingPerson and VaultPendingReference

| Model | Fields |
|---|---|
| Person (B) | `workspace`, `import_job`, `invite` (set null), `email`, `display_name`, `claimed_by`, `claimed_at` |
| Reference | `person`, `action` (`set_field`, `create_row`), `entity`, `object_id`, `field`, `payload` |

When an invitation is accepted, a task applies that person's references in one transaction, checks that each record still belongs to the workspace, and clears `imported_author_name`. An unmatched author without an email has a name only and cannot be claimed.

### VaultRecoveryRequest

`archive_id`, `workspace_id`, `reason`, `requested_by`, `decided_by`, `status` (`pending`, `approved`, `rejected`, `completed`, `expired`), `approved_until`, `completed_at`. A check constraint requires `decided_by` to differ from `requested_by`.

### VaultAuditEvent

`id`, `created_at`, `workspace_id`, `workspace_slug`, `actor_id`, `actor_email`, `actor_type` (`user`, `system`, `operator`), `action`, `outcome` (`succeeded`, `failed`, `refused`), `job_id`, `ip_address`, `forwarded_for`, `user_agent`, `details`.

Append-only: no foreign keys, `save()` refuses updates, and a trigger rejects updates, and deletes within 365 days. `details` accepts only listed keys per action, so secrets cannot be passed in by mistake.

Actions: `export.*`, `archive.downloaded`, `archive.deleted`, `archive.expired`, `schedule.*`, `destination.*`, `delivery.*`, `import.*`, `people.*`, `recovery.*`, `settings.changed`, `access.refused`.

## Changes to existing models

| Model | Change |
|---|---|
| `Webhook` | `export`, boolean, default false |
| `Issue`, `IssueComment`, `Page` | `imported_author_name`, nullable, read-only in every serializer |
| `BotTypeEnum` | `VAULT_IMPORT`, the stand-in owner, one per workspace, with no login and no email delivery |

## Archive contents

The registry in `plane/vault/registry.py` is the source of truth. Records are written in this order, so references point backwards except within trees.

| Group | Models |
|---|---|
| People | Active `WorkspaceMember` and `ProjectMember`; other authors as a display name only |
| Workspace | `Workspace` (name, timezone, logo), `Label`, `IssueType` |
| Projects | `Project`, `State` including triage, `Estimate`, `EstimatePoint`, `ProjectIssueType` |
| Work items | `Issue` including archived and draft, `IssueAssignee`, `IssueLabel`, `IssueLink`, `IssueRelation`, `IssueSubscriber`, `IssueMention`, `IssueReaction`, `IssueVote`, `IssueComment`, `CommentReaction` |
| Planning | `Cycle`, `CycleIssue`, `Module`, `ModuleMember`, `ModuleLink`, `ModuleIssue`, `IssueView` |
| Intake | `Intake`, `IntakeIssue` without `source_email` and `extra` |
| Drafts | `DraftIssue` and its assignee, label, module and cycle links |
| Pages | `Page` including private, `PageLabel`, `ProjectPage` |
| Files | `FileAsset` for the content above, except user avatars and covers |

**Excluded**

| Reason | Models |
|---|---|
| Secrets or access | `APIToken`, `Account`, `SocialLoginConnection`, `Session`, `Device`, `DeviceSession`, `Webhook`, `ProjectWebhook`, invitations, integration and importer models, `DeployBoard`, `ProjectDeployBoard`, `ProjectPublicMember` |
| Personal | `User`, `Profile`, `Sticky`, `UserFavorite`, `UserRecentVisit`, notifications, themes, user properties, home and sidebar preferences, `WorkspaceUserLink` |
| History that can hold deleted text | `IssueActivity`, `IssueVersion`, `IssueDescriptionVersion`, `PageVersion`, `DescriptionVersion` |
| Rebuilt on import | `Description`, `IssueSequence`, `ProjectIdentifier`, `PageLog` |
| Obsolete or operational | `IssueBlocker`, `IssueAttachment`, `AnalyticView`, `Team`, logs, `ExporterHistory`, all Vault models |

Within included models, `description_binary`, `description_json` and any URL to platform storage are not exported. JSON fields export only the keys the registry lists.

## Import validation

1. Field types, lengths, choices and nullability follow the model definition.
2. HTML passes `validate_html_content`; embedded references are rewritten.
3. References resolve within the archive or to a kept target record; otherwise an optional one is cleared and a required one skips the record. Both are reported.
4. Relations across projects, cycles in trees, and duplicate unique values are rejected or skipped, with a report entry.
5. Workspace and project ownership come from the import job and the resolved project, never from the record.
6. Attachments must match their recorded size and SHA-256, and pass `ATTACHMENT_MIME_TYPES` and `FILE_SIZE_LIMIT`. Others are skipped and reported.

## Migrations

One per delivery phase, each generated with `makemigrations`, in the `db` app after `0125`: jobs, archives, keys, ledger and audit with its trigger; webhook option; schedules, destinations and deliveries; imports, people and author names; recovery requests.
