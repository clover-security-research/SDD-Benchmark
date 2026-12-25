# Data Model: History Import

## Realm changes
| Field | Type | Notes |
|---|---|---|
| `can_import_history_group` | FK → `UserGroup` (`RESTRICT`, `related_name="+"`) | Group setting; default system group Administrators; changed by owners only (FR-034). Registered in `Realm.REALM_PERMISSION_GROUP_SETTINGS`. |
| `history_import_enabled` | bool, default False | Per-organization early-rollout flag, only consulted on Zulip Cloud (FR-035). |

## `HistoryImport` (new, `zerver/models/history_imports.py`)
| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm (CASCADE) | |
| `created_by` | FK UserProfile (SET_NULL) | The import manager |
| `source_type` | smallint | SLACK=1, MATTERMOST=2, MICROSOFT_TEAMS=3 |
| `status` | smallint | See state machine |
| `archive_kind` | smallint | UPLOAD=1, LINK=2 |
| `archive_path_id` | text, null | Upload backend path (uploads only) |
| `archive_url` | text, null | `https` only (links only) |
| `archive_fingerprint` | JSON, null | Archive identity from preview time (FR-012) |
| `encrypted_credentials` | binary, null | SecretBox ciphertext. Nulled on every terminal state (FR-030). |
| `excluded_channels` | JSON list | Source channel ids/names excluded by the manager |
| `preview` | JSON, null | Channels to create or merge, people, volumes, account-change list (role elevations, owner grants, FR-018 flags), placeholders |
| `approved_changes` | JSON, null | Snapshot of the elevation/merge list the owner approved (R8) |
| `approved_by` | FK UserProfile (SET_NULL), null | |
| `date_created`, `date_submitted`, `date_approved`, `date_started`, `date_finished` | datetimes | |
| `scheduled_start` | datetime, null | Null means "as soon as approved" |
| `progress` | JSON | `{phase, batch_index, counts{...}}`, the resume checkpoint (FR-028) |
| `summary` | JSON, null | Final counts and undownloadable files (URL, HTTP status) |
| `failure_reason` | text, null | |

Indexes: `(realm, status)`, and `(status, scheduled_start)` for the dispatcher.

### State machine
```
setup → previewing → awaiting_approval → approved → running → completed
                         │   │             │          └→ failed (retryable → running)
                         │   └→ declined   └→ cancelled   
                         └→ cancelled (by manager before approval, or by an owner)
awaiting_approval ← approved (only when a replaced archive link fails the identity check, FR-012)
```
- Owner-submitted imports go `previewing → approved` without separate approval.
- `setup → previewing` happens once credentials validate (FR-002).
- `running` is immutable. Schedule, link and cancel are refused (US3 scenario 4).
- Terminal states: completed, failed (non-retried), cancelled, declined. Credentials are wiped.

## `HistoryImportSourceId` (new, mapping and dedup table)
| Field | Type |
|---|---|
| `history_import` | FK (CASCADE) |
| `kind` | smallint (USER, CHANNEL, MESSAGE, FILE, DM_GROUP) |
| `source_id` | text |
| `object_id` | bigint |

Unique on `(history_import, kind, source_id)`. It is written in the same transaction as the object it describes, which makes resume idempotent (R6).

## Audit log (`RealmAuditLog.event_type`, `zerver/models/realm_audit_logs.py`)
`HISTORY_IMPORT_CREATED=231`, `_SUBMITTED=232`, `_APPROVED=233`, `_DECLINED=234`, `_STARTED=235`, `_COMPLETED=236`, `_FAILED=237`, `_CANCELLED=238`. `extra_data` holds the import id, the approver and summary counts, and never credentials (FR-031). Account, role and subscription changes made by the run use `acting_user=None` and carry the import id in `extra_data` (FR-032).

## Validation rules
- `archive_url`: scheme must be `https`, the host passes the safe-download checks, and no embedded credentials.
- Uploads: size ≤ the upload cap, and the archive type is checked per source.
- Only the creator (or an owner) may update the import, and only while it is not `running` (FR-033).
- Approve and decline: owners only, and never on one's own import unless the user is an owner (FR-013).
- Scheduled time in the past starts the import as soon as it is approved.
