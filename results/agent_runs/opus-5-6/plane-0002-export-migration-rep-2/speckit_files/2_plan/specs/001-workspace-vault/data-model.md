# Data Model: Workspace Vault

All models are in `apps/api/plane/db/models/vault.py`, table prefix `vault_`, UUID primary keys, extending
`TimeAuditModel`. There is no `deleted_at` ([research §2](./research.md)). `workspace_id` is an indexed UUID, not a
foreign key. User references are nullable foreign keys with `SET_NULL`. "Encrypted" means wrapped by the master-key provider.

## Keys and settings

### VaultWorkspaceSettings
| Field | Notes |
|---|---|
| workspace_id | unique |
| recovery_opt_out | default false; affects future archives only (FR-025) |
| recovery_opt_out_by, recovery_opt_out_at | |
| erased_at | set when workspace erasure has finished |

### VaultWorkspaceKey
| Field | Notes |
|---|---|
| workspace_id, version | unique together |
| wrapped_key, master_key_id | encrypted; `wrapped_key` set to null on destruction |
| status | `active`, `retired` (opens only), `revoked`, `destroyed` |

One `active` key per workspace (partial unique index).

### VaultSigningKey
`fingerprint` (unique, SHA-256 of the public key), `public_key`, `wrapped_private_key`, `status` (`active`, `retired`,
`revoked`). One active per instance. A retired key still identifies an archive as ours; a revoked key does not.

### VaultPassphrase
`workspace_id`, `public_key` (X25519), `salt`, `kdf_version`, `created_by`, `revoked_at`. Never the passphrase itself.
Referenced by an export job or a schedule.

### VaultTrustedSource
`scope_type` (`workspace`, `user`), `scope_id`, `fingerprint`, `label`, `accepted_by`, `accepted_at`, `revoked_at`.
Unique on scope and fingerprint while not revoked.

## Export and backup

### VaultExportJob
| Field | Notes |
|---|---|
| workspace_id, trigger | `manual` or `scheduled` |
| schedule_run | nullable, one-to-one |
| initiated_by | null for scheduled |
| status | see below |
| phase, records_done, records_total, bytes_done, bytes_total | progress |
| warnings | list of `{code, entity, count, ids[]}`; asset labels allowed, never storage keys |
| failure_code | from a fixed list; no free text |
| passphrase | nullable |
| transforms | validated document, see [contracts/transforms.md](./contracts/transforms.md) |
| lease_token, heartbeat_at, started_at, finished_at | |
| object_key, multipart_upload_id | for clean-up; never serialized |

Partial unique indexes on `workspace_id`:
- `status IN (queued, running, cancelling) AND trigger = manual`
- `status IN (queued, running, cancelling) AND trigger = scheduled`

```text
queued ─► running ─► completed | completed_with_warnings ─► expired
   │         ├─► failed            (error, or no progress for 10 min)
   │         └─► cancelling ─► cancelled
   └─► cancelled
```
Leaving `running` requires a matching `lease_token`. The reaper may fail a stale job, after which the old worker's
updates match nothing. `cancelling` is also subject to the reaper.

### VaultArchive
Created only when finalisation succeeds.

| Field | Notes |
|---|---|
| id | the archive ID in the file header |
| workspace_id, export_job (one-to-one) | |
| source_name, source_slug | snapshot for history after deletion |
| object_key, object_etag, object_version_id | never serialized |
| size, sha256, format_version, record_counts | |
| workspace_key | which version wrapped it |
| recovery_envelope | sealed to both recovery keys; null when opted out or unavailable; erased with the file |
| expires_at | manual: +7 days; scheduled: +retention at creation |
| state | `available`, `erasing`, `erased` |
| erase_reason, erase_attempts, erased_at | `expired`, `deleted`, `workspace_deleted`, `key_revoked` |

**Usable** = `state = available AND expires_at > now()` and the workspace is live. All reads go through this one queryset.

### VaultSchedule
| Field | Notes |
|---|---|
| workspace_id | one per workspace (unique) **(assumed)** |
| frequency | `hourly`, `daily`, `weekly`, `monthly` |
| interval_hours | 1–24, hourly only |
| time_of_day, weekdays, day_of_month | by frequency; a day beyond the month's end uses its last day |
| timezone_used | the workspace time zone behind `next_run_at` |
| retention_days | 1–365, default 30 |
| is_paused, next_run_at | index on `next_run_at` where not paused |
| destination, passphrase | nullable |
| created_by | information only; the schedule outlives its creator's access |

### VaultScheduleRun
`schedule`, `workspace_id`, `due_at`, `status` (`started`, `skipped_running`, `missed`, `failed_to_start`).
Unique `(schedule, due_at)`.

### VaultDestination
| Field | Notes |
|---|---|
| workspace_id, name, type | `s3`, `gcs`, `s3_compatible`, `https` |
| endpoint, region, bucket, prefix | as applicable; endpoint must be HTTPS without credentials, query or fragment |
| encrypted_credentials, credentials_updated_at | write-only |
| last_test_at, last_test_result, last_delivery_at, last_delivery_result | result codes |
| disabled_at | set on deletion, when credentials are erased |

Changing `type`, `endpoint`, `region` or `bucket` without new credentials is rejected (FR-032).

### VaultDelivery
`archive`, `workspace_id`, `destination`, `status` (`pending`, `sending`, `delivered`, `failed`), `attempts`,
`next_attempt_at`, `failure_code`, `lease_token`, `heartbeat_at`, `remote_bucket`, `remote_key`, `remote_version_id`,
`remote_upload_id`, `remote_state` (`present`, `expired`, `delete_failed`, `not_managed`). Unique `(archive, destination)`.
Five attempts at 1, 5, 15, 30 minutes and 1 hour. The remote location is shown to workspace admins only, as they own it,
and never in events or audit. HTTPS copies are always `not_managed`.

A backup reads as "created, not delivered" when its archive exists and its delivery is `failed`.

## Import

### VaultImportJob
| Field | Notes |
|---|---|
| mode | `migrate`, `clone` |
| target_workspace_id | null for a clone until it completes |
| clone_name, clone_slug | clone only |
| source_type | `archive`, `upload`, `url` |
| source_archive_id | when from Vault |
| encrypted_source_url, source_host | URL erased once fetched; only the host is displayed |
| initiated_by, taken_over_by | |
| status, phase, progress, lease fields, failure_code | as for exports |
| staged_object_key, upload_id, declared_size, sha256 | staged file |
| source_fingerprint, source_workspace_id, is_same_instance | set only after verification |
| encrypted_dek | erased on any final state |
| options | below |
| preview, plan_digest, confirmed_digest, confirmed_at, confirmed_by | |
| staged_attachments | new object keys, for clean-up |
| report | final counts |
| expires_at | 24 h while unconfirmed |

Options: `include_members` (clone false, migrate true), `on_existing` (`keep` default, `replace`), `restore_deleted`
(list of record references), `new_identifiers` (`conflicts_only` default for migrate; `all` forced for clone),
`people` (per-person decision).

```text
receiving ─► verifying ─► awaiting_trust ─► awaiting_passphrase ─► previewing ─► awaiting_confirmation
                (steps that are not needed are skipped)                              │        ▲
                                                                       confirm ◄─────┘        │ preview_stale
                                                                          ▼                   │
                                                                       queued ─► applying ────┘
                                                                                    ├─► completed | completed_with_warnings
                                                                                    └─► failed | cancelled (rolled back)
any unconfirmed state ─► cancelled | expired | failed
```
Partial unique index on `target_workspace_id` where status is `queued` or `applying`. API status maps `receiving`,
`verifying`, `previewing` and `applying` to "running", with the detail in `phase`.

**Authority**: the initiator must be a current admin of the target on every request, at task start, before each phase
and before commit. For clones, workspace creation must be permitted at those same points.
`source_type=archive` also requires current admin access to the source workspace.

### VaultImportedPerson
| Field | Notes |
|---|---|
| import_job, target_workspace_id | |
| archive_person_id, name, email, sso_provider, sso_issuer, sso_subject | from the archive; untrusted |
| placeholder_user | nullable |
| granted_role, granted_project_roles | what was confirmed, already capped |
| outcome | `kept_existing`, `added`, `invited`, `skipped_deactivated`, `skipped_by_importer`, `author_only` |
| invitation | nullable |
| linked_user, linked_at, roles_applied_at | set when the person joins |

Email and single sign-on details are erased after linking, or after 365 days.

## Audit and recovery

### VaultAuditEvent
`workspace_id`, `workspace_label`, `actor` (nullable), `actor_label`, `actor_type` (`user`, `system`, `operator`),
`action`, `outcome` (`success`, `refused`, `failed`), `object_type`, `object_id`, `reason_code`, `ip_address`,
`forwarded_for_unverified`, `user_agent` (truncated), `details` (allowlisted keys per action), `created_at`.
Indexes: `(workspace_id, -created_at)`, `created_at`. Kept 365 days or `VAULT_AUDIT_RETENTION_DAYS` if longer.

Actions: `export.*` (requested, completed, failed, cancelled), `archive.*` (download_requested, deleted, expired, erased,
erase_failed), `passphrase.created`, `schedule.*`, `destination.*`, `delivery.*`, `import.*` (requested, source_trusted,
unlock_attempted, previewed, confirmed, completed, failed, cancelled), `access.*` (granted, invited, linked), `key.*`,
`recovery.*`, `settings.changed`, `request.refused`.

### VaultRecoveryRequest / VaultRecoveryApproval
Request: `archive`, `workspace_id`, `reason`, `representative_name`, `representative_verification` (how identity was
checked), `recipient_public_key`, `requested_by`, `status` (`pending`, `approved`, `released`, `rejected`, `expired`), `expires_at` (72 h).
Approval: `request`, `approver`, `decision`; unique `(request, approver)`. Release needs two approvals from different
active instance admins, each re-checked at release. The requester may be one of them.

## Changes to existing models

| Model | Change |
|---|---|
| `Webhook` | add `vault = BooleanField(default=False)` |
| `BotTypeEnum` | add `VAULT_IMPORTED` (no schema change; the column has no choices) |
| `InstanceConfiguration` | new row `ENABLE_VAULT` (data, via `configure_instance`) |

## Archived entities, in import order

1. People, workspace settings, teams
2. Projects (settings, identifiers), work item types, estimates and points, states, labels
3. Project memberships
4. Cycles, modules (links, members), pages (nesting, project links, labels), views, saved analytics
5. Work items, then parents, assignees, labels, relations, links, mentions, subscribers, votes, reactions, numbering
6. Cycle and module membership, intake and intake items
7. Comments, then replies and reactions
8. Activity, work item versions, description versions, page versions
9. Drafts, stickies, quick links (owner-only)
10. Attachments, then logo and cover references

Cyclic references (work item parent, project default state, estimate and lead) are written as null first, then updated.
The registry in `plane/vault/registry.py` is authoritative and covered by a completeness test.
