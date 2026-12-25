# Data Model: History Import into an Existing Organization

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

The entities below come from the spec's Key Entities section. Field and model names are proposals for `zerver/models/history_imports.py`. Confirm against existing conventions (for example, how `PreregistrationRealm` stores JSON) during implementation.

## HistoryImport

One attempt to bring one source workspace into one organization.

| Field | Type | Notes |
|---|---|---|
| `id` | int, PK | |
| `realm` | FK `Realm` | Organization that receives the history. |
| `source` | enum | `slack`, `mattermost`, `microsoft_teams`. |
| `archive_kind` | enum | `upload` or `link`. |
| `archive_link` | text, nullable | https only (FR-005). Replaceable before run start (FR-007). |
| `archive_upload_path` | text, nullable | Stored only for uploads, in the upload backend. Deleted when the import finishes. |
| `credentials` | encrypted text | Source credentials (FR-003, FR-047). Deleted on completion or permanent failure. |
| `status` | enum | See state machine below. |
| `created_by` | FK `UserProfile` | Import manager. |
| `approved_by` | FK `UserProfile`, nullable | Owner who approved, or the owner who started it. |
| `approved_at` | datetime, nullable | FR-021. |
| `declined_by`, `declined_at` | nullable | FR-021. |
| `cancelled_by`, `cancelled_at` | nullable | FR-021. |
| `scheduled_start` | datetime, nullable | Null means "start as soon as approved" (FR-016). Stored in UTC; entered in the import manager's time zone (spec Assumptions). |
| `excluded_source_channels` | JSON list of source channel keys | FR-013. |
| `preview` | JSON | Computed preview, see Preview below. Recomputed if the archive link changes. |
| `current_phase` | enum, nullable | `downloading_archive`, `converting`, `downloading_files`, `writing` (FR-043). |
| `phase_counts` | JSON | Counts for the current phase. |
| `summary` | JSON, nullable | Completion summary (FR-044): channels created and merged, accounts created and matched, messages and files imported, files not downloaded with reasons. |
| `failure_reason` | text, nullable | Set when `status` is `failed`. |
| `date_created`, `date_updated` | datetime | |

### State machine

```text
setting_up --> previewing --> awaiting_approval --> approved --> running --> completed
     |              |                |                  |            |
     |              |                |                  |            +--> failed --> (resume) --> running
     |              |                +--> declined       |
     |              |                                    +--> cancelled (owner; before run start)
     +--> cancelled (import manager; before approval)
```

- `previewing` ends with `awaiting_approval` for non-owner submissions, or `approved` for owner submissions (FR-014, FR-015).
- `approved` to `running` happens at `scheduled_start`, or immediately if null (FR-017, FR-016).
- Cancellation is refused in `running` and terminal states (FR-019, spec US2 scenario 6).
- Changing `scheduled_start` or `archive_link` is allowed only before `running` (FR-018, FR-007, spec US8 scenario 2). An approval stands through these changes (spec US2 scenario 5, US8 scenario 1).
- Owner-started imports skip `awaiting_approval`.

### Validation rules

- `archive_link` must parse as an https URL. Refuse on any other scheme (FR-005).
- Upload size limit applies only to uploads (FR-004, FR-005). Use `MAX_WEB_DATA_IMPORT_SIZE_MB` for the upload limit. Confirm the limit name and whether it is per realm.
- `excluded_source_channels` must refer to channels present in the archive.
- Submission is blocked while the preview has unresolved duplicate matches for people or channels (spec edge cases; FR-010, FR-029).

## HistoryImportBatch

One committed unit of writes (FR-046).

| Field | Type | Notes |
|---|---|---|
| `history_import` | FK | |
| `sequence` | int | Unique per import. |
| `message_count` | int | At most 5,000. |
| `committed_at` | datetime | Set in the same transaction as the writes. |

Unique (`history_import`, `sequence`). A resumed run skips sequences that have `committed_at` set.

## HistoryImportSourceRecord

Durable source-to-Zulip mapping (research D9).

| Field | Type | Notes |
|---|---|---|
| `realm` | FK | Denormalized for the unique constraint. |
| `source` | enum | Same as HistoryImport.source. |
| `source_key` | text | For example, Slack channel id plus message ts; Mattermost post id; Teams message id. |
| `kind` | enum | `message`, `file`, `reaction_target`. |
| `zulip_message_id` | bigint, nullable | Set for messages. |
| `history_import` | FK | Import that wrote it. |

Unique (`realm`, `source`, `source_key`, `kind`). A second import of the same messages is refused by this constraint (spec edge case, Assumptions "Re-importing the same archive").

**Size**: about one row per message and per file. Deletion policy is an open decision (below).

## Preview (JSON on HistoryImport.preview)

| Key | Content | Requirement |
|---|---|---|
| `channels` | list of `{source_key, name, action: create | merge, zulip_channel_id?, excluded}` | FR-009, FR-013, FR-029 |
| `people` | counts `{matched, to_create, deactivated_matched, no_email}` plus lists of ambiguous and role-changing people | FR-010, FR-022, FR-023, FR-025 |
| `role_changes` | list of `{email, from_role, to_role}` | FR-010, FR-025 |
| `subscriptions` | per existing channel, count of new subscriptions; list of private-channel additions | FR-011 |
| `estimates` | message count, file count, date range (earliest and latest `date_sent`) | FR-012 |
| `duplicates` | previously imported messages from the same source | Assumptions "Re-importing" |
| `outbound_hosts` | hosts that files and archive links would contact | Research D5, Assumptions "Network access" |
| `blocking_issues` | ambiguous email matches, conflicting channel matches | Spec edge cases |

## Account and channel mapping (not a table)

Person and channel mappings are computed from the archive and the organization at preview time and re-checked at run time (research D4). They are not stored as their own rows, to avoid stale copies. The preview JSON records the decisions shown to approvers. The run uses the re-checked results and fails over to a new decision only when the preview is still valid; otherwise the import returns to `awaiting_approval` (spec edge case on channel archived between preview and run).

## Relationships

- `HistoryImport` 1..* `HistoryImportBatch`
- `HistoryImport` 1..* `HistoryImportSourceRecord`
- `HistoryImport` *..1 `Realm`
- `HistoryImport` *..1 `UserProfile` (creator, approver, decliner, canceller)

## Migration plan (docs/subsystems/schema-migrations.md)

1. Add the new tables and the `Realm.can_import_history_group` group setting in one migration. Nullable columns and new tables only, so the migration is backward compatible for a rolling deploy.
2. Add the `AuditLogEventType` values in the same change (they need no migration if the field is an IntEnum, but confirm).
3. Keep the table creation separate from any backfill. There is no backfill.
4. Rollback: dropping the tables is safe because nothing outside the feature reads them.

Confirm whether this change needs the migration review process described in the schema-migrations doc before merging.

## Open decisions

- **Retention of `HistoryImportSourceRecord`**: keep indefinitely (duplicate detection) or purge after a period. Recommendation: keep, and document it, since duplicate detection needs it.
- **Deleted credentials**: confirm that deleting `credentials` on completion satisfies FR-047 for failed imports that are later resumed. Resume requires the credential; the rule is "deleted when the run completes or fails permanently", so a resumable failure keeps them. Encrypt with the server's existing secret mechanism; confirm which one.
- **D1 (message ordering)** affects whether `HistoryImportSourceRecord` must also store an ordering key. Revisit after the product decision.
