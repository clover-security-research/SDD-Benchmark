# Data Model: Vault

**Plan**: [plan.md](./plan.md) | **Reasoning**: [research.md](./research.md)

New models live in `apps/api/plane/db/models/vault.py`. They use UUID primary keys, `TimeAuditModel` and `UserAuditModel`, but **not** the soft-delete base (research D12). Unless noted, `workspace` is a cascading foreign key and user references are `SET_NULL`.

## New models

### VaultWorkspaceKey

| Field | Notes |
|---|---|
| workspace, version | Unique together |
| wrapped_key | Workspace key wrapped by the key provider |
| provider, provider_key_id | Which provider key wrapped it |
| status | `active`, `retired`. One active per workspace (partial unique) |

Retired versions remain for decryption. All rows are deleted when the workspace is purged.

### VaultSigningKey

Instance-wide. `public_key`, `wrapped_private_key`, `provider`, `provider_key_id`, `status` (one active). Public keys are never deleted, so older archives stay verifiable.

### VaultExportJob

| Field | Notes |
|---|---|
| workspace, initiated_by | |
| trigger | `manual`, `scheduled` |
| schedule, scheduled_for | Set only for scheduled runs. `schedule` is `SET_NULL` |
| status | See below |
| phase, progress_percent | `records`, `attachments`, `verifying` |
| size_bytes, record_counts, warnings | Warnings name missing attachments |
| failure_code | From a fixed list; internal detail goes to the server log only |
| attempt, attempt_token, last_progress_at | Research D4. Token never serialized |
| started_at, finished_at | |

Constraints:

- Unique `workspace` where `trigger='manual'` and status in (`queued`, `running`).
- Unique `schedule` where status in (`queued`, `running`).
- Unique (`schedule`, `scheduled_for`).

```text
queued ──► running ──► completed ──► expired
   │          │
   └──────────┴──► failed            skipped (scheduled runs only, terminal)
```

A scheduled run that fails through a crash is retried once, on the same row with `attempt` 2. `completed` is set only after read-back verification.

### VaultArchive

| Field | Notes |
|---|---|
| export_job | One to one |
| workspace | |
| object_key | Never serialized |
| format_version, size_bytes, body_digest | |
| wrapped_archive_key, workspace_key | Cleared on deletion |
| signing_key | |
| expires_at | Manual: 7 days. Scheduled: schedule retention |
| status | `available`, `deleting`, `deleted` |
| storage_deleted_at, deleted_reason | `expired`, `admin` |

Download requires `available` **and** `expires_at > now`, so access ends on time even if the sweep is late. Changing a schedule's retention affects future archives only.

### VaultTransferKey

`workspace`, `scope` (`archive`, `schedule`, `recovery`), `archive` or `schedule` (exactly one, by check constraint; recovery keys use `archive`), `public_key`, `issued_by`, `issued_at`, `revoked_at`. The secret is never stored. Revoking stops future sealing; it cannot recall archives already sealed, and the interface says so.

### VaultBackupSchedule

| Field | Notes |
|---|---|
| workspace, name | |
| frequency | `hourly`, `daily`, `weekly`, `monthly` |
| minute, hour, weekday, day_of_month | Validated against frequency; day 1–28 |
| timezone | IANA name, required |
| retention_days | 1–365, default 30 |
| is_active, next_run_at, last_run_at | `next_run_at` indexed |
| destination | Optional, same workspace |

At most 5 per workspace, counted while holding a lock on the workspace row.

### VaultDestination

| Field | Notes |
|---|---|
| workspace, name | |
| type | `s3`, `gcs`, `s3_compatible`, `https` |
| address | Region, bucket, prefix or endpoint. Addresses containing user info or a query string are refused |
| credentials_encrypted | Write-only. API returns `has_credentials` |
| confirmed_by, confirmed_at | |
| status | `active`, `needs_confirmation`, `failing` |
| last_tested_at, last_test_code | |

Changing any part of the address requires new credentials in the same request. Every create or change is tested before saving and notifies all workspace admins. Deleting a destination deletes the row.

### VaultDelivery and VaultDeliveryAttempt

- **Delivery**: `archive`, `destination`, `status` (`pending`, `sending`, `delivered`, `failed`, `held`), `attempt_count` (first try plus up to 5 retries), `next_attempt_at`, `attempt_token`. `held` means the destination awaits confirmation.
- **Attempt**: `delivery`, `number`, `started_at`, `finished_at`, `outcome_code`. No remote response text.

### VaultImportJob

| Field | Notes |
|---|---|
| mode | `clone`, `migrate` |
| target_workspace | Null for Clone until written |
| target_slug, target_name | Clone only |
| initiated_by | |
| source_kind | `archive`, `upload`, `url` |
| source_archive | Must belong to a workspace the caller administers |
| source_url_encrypted, source_url_masked | Full address deleted when the job ends; masked form is scheme and host only |
| transfer_key_encrypted | Deleted when the job ends |
| opened_by | `source_admin`, `transfer_key` |
| archive_digest | Research D7 |
| conflict_policy | `keep` (default), `replace` |
| restore_deleted | Default false |
| status, progress_percent, failure_code, attempt_token, last_progress_at | As for exports |
| summary, summary_version, report | Preview and final result |
| confirmed_at, confirm_expires_at | |

Constraint: unique `target_workspace` where status in (`queued`, `validating`, `confirmed`, `writing`). A waiting preview does not block others; its plan is recomputed when writing. A job waiting for its upload is `uploading` and does not count either.

```text
uploading ─► queued ─► validating ─► awaiting_confirmation ─► confirmed ─► writing ─► completed
                                          ▲      │                            │
                                          └──────┼────── plan changed ────────┘
                                                 └─► cancelled / expired
Any active state ─► failed.  Any state before writing ─► cancelled.
```

Limits, counted from this table under an advisory lock: `url` sources 5 per user and 5 per target per hour; Clone 10 per user per hour. For a Clone from an address, both user limits apply.

### VaultUploadPart

`import_job`, `number`, `object_key`, `size_bytes`, `etag`. Unique (`import_job`, `number`). A job accepts parts only while `uploading`.

### VaultMemberProposal

`import_job`, `source_user_id`, `name`, `email`, `external_provider`, `external_issuer`, `external_id`, `archived_role`, `proposed_role`, `was_reduced`, `project_roles`, `state` (`already_member`, `can_invite`, `can_claim`, `invalid_email`), `decision` (`none`, `invite`, `claim`), `admin_role_confirmed`, `invite`.

- Roles must be 5, 15 or 20. Anything else is reduced to 5 and reported.
- `proposed_role` never exceeds the importing admin's role. Admin invitations need `admin_role_confirmed` for each person.
- `can_claim` applies only to unmatched members of the target. The state never indicates that an account exists elsewhere on the instance.

### VaultImportedIdentity

`workspace`, `import_job`, `placeholder_user`, `name`, `email`, `external_*`, `project_roles`, `linked_user`, `linked_at`. Unique (`workspace`, `placeholder_user`).

### VaultImportedRecord

`workspace`, `import_job`, `model`, `record_id`. Written for projects, work items, comments, pages, cycles, modules and attachments. Marks them as imported (FR-058) and supports since-deleted detection. Unique (`workspace`, `model`, `record_id`).

### VaultStorageObject

Ledger of every stored object: `object_key` (unique), `workspace_id` (nullable **plain UUID, no foreign key**; null for a Clone not yet written), `purpose` (`archive`, `upload_part`, `fetched`, `staged_attachment`), `job_id`, `state` (`pending`, `in_use`, `to_delete`), `delete_after`, `multipart_upload_id`. After a successful import, staged attachments leave the ledger and belong to their `FileAsset`.

### VaultRecoveryRequest and VaultRecoveryApproval

- **Request**: `workspace`, `archive`, `requested_by`, `reason`, `customer_confirmed_by`, `customer_confirmed_at`, `transfer_key`, `status` (`awaiting_customer`, `awaiting_approval`, `approved`, `completed`, `rejected`, `expired`), `expires_at` (72 hours).
- **Approval**: `request`, `approver` (instance admin). Unique together; two needed.

### VaultAuditEvent

No foreign keys. `workspace_id`, `workspace_slug`, `actor_id`, `actor_label`, `auth_method` (`session`, `token`, `system`, `anonymous`), `action`, `object_type`, `object_id`, `outcome` (`success`, `refused`, `failed`), `reason_code`, `ip_address`, `user_agent`, `repeat_count`, `occurred_at`. Index (`workspace_id`, `occurred_at`). The model refuses updates and deletes; only the retention task removes rows, and only the unauthenticated-refusal counter (research D13) is ever increased.

Actions: `export.start|complete|fail`, `archive.link_issued|delete|expire`, `schedule.create|update|delete|skip`, `destination.create|update|confirm|delete|test`, `delivery.succeed|fail`, `transfer_key.issue|revoke`, `import.submit|validate|confirm|complete|fail|cancel`, `recovery.request|confirm|approve|reject|complete`, `key.rotate`, `workspace.purge`, `access.refused`.

A Clone or cross-workspace import from a Vault-held archive is recorded for both the source and the target workspace.

## Changes to existing models

| Model | Change |
|---|---|
| `Webhook` | Add `vault_export` (default false) |
| `WorkspaceMemberInvite` | Add `requires_verified_email` (default false) |
| `BotTypeEnum` | Add `VAULT_IMPORTED` |

Both fields have defaults, so the migration only adds columns and tables. Migrations are in the `db` app and update `migrations_lockfile.txt`.

## Archive content

### Exported models

Containment parents (▸) are those whose deletion removes the record. References to other deleted records are cleared and counted as warnings.

| Group | Models |
|---|---|
| Workspace | `Workspace` (name, time zone, logo, colour, organization size), people |
| Projects | `Project`, `ProjectMember` (role only) ▸ project, `ProjectIdentifier`, last work-item number |
| Configuration | `State`, `Label`, `Estimate`, `EstimatePoint` ▸ estimate, `IssueType`, `ProjectIssueType`, `Intake`; each ▸ project where it has one |
| Work items | `Issue` ▸ project, parent chain; `IssueAssignee`, `IssueLabel`, `IssueRelation` ▸ both sides, `IssueBlocker` ▸ both sides, `IssueLink`, `IssueMention`, `IssueSubscriber`, `IssueReaction`, `IssueVote`, `IssueActivity`, `IssueVersion`, `IssueDescriptionVersion`; each ▸ issue |
| Comments | `IssueComment` ▸ issue, parent chain; `CommentReaction`, `Description`, `DescriptionVersion` ▸ the comment |
| Intake, drafts | `IntakeIssue` ▸ intake, issue; `DraftIssue` and its assignee, label, module and cycle links |
| Planning | `Cycle`, `CycleIssue`, `Module`, `ModuleIssue`, `ModuleMember`, `ModuleLink`, `IssueView`, `AnalyticView` |
| Pages | `Page` ▸ parent chain; `ProjectPage`, `PageLabel`, `PageLog`, `PageVersion`; each ▸ page |
| Files | `FileAsset` ▸ whichever entity owns it, with its file |

Each person has a record key, name, email, external sign-in reference and role. Nothing else about them is exported.

Not exported although present on these models: `description_binary` and JSON document forms (rebuilt from HTML), `IssueView.query` and `AnalyticView.query` (recomputed), `FileAsset.asset` and `storage_metadata` (internal locations).

### Excluded models

| Reason | Models |
|---|---|
| Secrets or platform data | `APIToken`, `Account`, `Session`, `SocialLoginConnection`, `Device`, `DeviceSession`, `Webhook`, `ProjectWebhook`, integration models, `Importer`, `User` beyond the fields above, invitations, all Vault models |
| Logs and notifications | `APIActivityLog`, `WebhookLog`, `EmailNotificationLog`, `Notification` |
| Would publish content | `DeployBoard`, `ProjectDeployBoard`, `ProjectPublicMember` |
| Personal state, not workspace content | `Sticky`, `UserFavorite`, `UserRecentVisit`, `Profile`, `UserNotificationPreference`, `WorkspaceTheme`, workspace, project, cycle and module user properties, home and navigation preferences, `WorkspaceUserLink` |
| Derived or legacy | `IssueSequence` (rebuilt), `ExporterHistory`, deprecated dashboard models |

The interface tells admins before an export that personal items such as stickies and favourites are not included. The completeness test in research D6 keeps both tables honest.

## Import validation order

1. Size limit → signature → container version → format version.
2. Structural pass: whitelisted names, regular files, no duplicates, running totals against limits, then the manifest and its match with the files present.
3. Adjustments and helpers validated in full.
4. Record pass: adjustments applied; known fields only; types, lengths, choices; sanitization; deletion marker set → skipped and reported.
5. References resolve within the archive or, for Migrate, within the target.
6. Identifier ownership (Migrate), natural-key clashes, attachment limits.
7. People and roles.

Default limits: 50 GB archive and 200 GB expanded (both adjustable by the operator), 100:1 expansion per record file, 1,000,000 files, 20,000,000 records, 16 MB per record, 50 adjustments, 20 helpers.
