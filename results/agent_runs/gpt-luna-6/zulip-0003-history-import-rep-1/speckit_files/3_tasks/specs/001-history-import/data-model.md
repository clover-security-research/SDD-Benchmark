# Data Model: History Import into an Existing Organization

This design adds durable workflow metadata while reusing existing Zulip models for organizations, users, channels, recipients, messages, subscriptions, reactions, and attachments. Source-specific people, channels, and messages are parsed from the archive; they are not copied into parallel permanent domain tables.

## HistoryImport

One row represents one requested source archive and its merge into one existing organization.

| Field | Type / relationship | Purpose and validation |
|---|---|---|
| `realm` | Foreign key to `Realm` | Required. Target organization. All reads and writes are scoped to this realm. |
| `manager` | Foreign key to `UserProfile` | Required at creation; retain the manager identity for audit even if the user is later deactivated. |
| `source` | Enum: `slack`, `mattermost`, `microsoft_teams` | Required. Selects archive parser, source identity rules, role mapping, and thread conversion. |
| `status` | Enum | Required lifecycle state; transitions are listed below. |
| `archive_kind` | Enum: `upload`, `https_url` | Required. Selects upload-size enforcement or safe remote retrieval. |
| `archive_reference` | Private upload identifier or encrypted URL | Never serialize signed URLs to the web client. Uploads must use the existing configured import-size limit; URL retrieval has separate bounded streaming rules. |
| `archive_sha256` | Nullable fixed-length digest | Set during successful preparation. A refreshed URL must yield the same digest to retain preview, approval, and schedule. |
| `source_credentials_ciphertext` | Nullable binary/text ciphertext | Authenticated AES-GCM ciphertext with per-value nonce and encryption-format version. Never store plaintext in database, logs, API responses, or queue payloads. Mattermost archive imports may leave this empty. |
| `source_credentials_nonce` / `encryption_version` | Nullable binary / small integer | Decryption metadata. Clear ciphertext and nonce after the import no longer needs the source credential or URL. |
| `preview` | JSON object | Restricted to authorized managers and owners. Includes created/merged channel counts and mapping, matched/new people, message/file estimates, date range, and conflict information. Does not contain credentials or signed URLs. |
| `excluded_source_channel_ids` | JSON array of source IDs | Identifies excluded source channels. Validate IDs against the prepared preview and apply exclusions to their messages and membership changes. |
| `scheduled_start` | Nullable timestamp with time zone | Required for an approved import awaiting execution. Immediate start stores the current time. Must be a future time or immediate choice at submission; edits only before execution. |
| `submitted_at`, `approved_at`, `started_at`, `completed_at` | Nullable timestamps with time zone | Lifecycle audit timestamps. |
| `approved_by`, `declined_by`, `cancelled_by` | Nullable foreign keys to `UserProfile` | Records the actor for approval, decline, or cancellation. Approval and decline are owner-only for non-owner-started imports. |
| `current_phase` | Enum: `archive_retrieval`, `conversion`, `file_retrieval`, `message_writing` | Current user-visible work phase. Null before processing. |
| `progress_counts` | JSON object | Counts and totals where known for each phase; update in bounded batches. Exclude secrets and raw content. |
| `checkpoint` | JSON object | Last atomically committed source batch/cursor and any stable source-to-destination mapping needed to resume safely. Validate checkpoint against the archive digest and selected source. |
| `completion_summary` | JSON object | Channels created/merged, accounts created/matched, messages/files imported, unavailable files, and partial work on failure. |
| `failure_code` / `failure_message` | Nullable enum / safe text | User-safe failure detail; raw exception messages and credential-bearing URLs remain in redacted server logs only. |
| `created_at`, `updated_at` | Timestamps | Audit and list ordering. |

Indexes should support realm history listing, due approved imports (`status`, `scheduled_start`), and active work lookup. A database constraint or row-locking transition helper must prevent two workers from claiming the same import. Retention of completed import summaries should follow the existing operational policy for organization audit data; credentials and source URLs must not be retained as history.

## Lifecycle and transitions

```text
DRAFT → PREPARING → PREVIEW_READY → PENDING_APPROVAL → SCHEDULED → RUNNING → COMPLETED
                                └──── owner-started import ────────┘
PREVIEW_READY / PENDING_APPROVAL → CANCELLED
PENDING_APPROVAL → DECLINED
SCHEDULED → CANCELLED (owner only, before start)
PREPARING / RUNNING → FAILED
```

- The manager may edit the scheduled start time or refresh the archive URL before `RUNNING`; owners may edit any import before it starts.
- A refreshed URL keeps the existing workflow state only if the retrieved archive digest matches `archive_sha256`; a mismatch requires a new preparation and approval.
- A manager may cancel their own import before approval. Owners may approve or decline a pending import and cancel an approved, not-yet-started import.
- An owner-started import bypasses separate approval. It follows the same scheduled/immediate start path.
- Each committed import batch updates its checkpoint in the same transaction as inserted/changed destination rows. A worker redelivery resumes after that checkpoint.
- Terminal states are `COMPLETED`, `FAILED`, `DECLINED`, and `CANCELLED`. Remove credential and signed-link ciphertext in the terminal transition. A failed import reports committed partial work; this feature does not roll it back.

## Supporting domain entities

### Source person

Parsed from the selected source archive. Carries source ID, email, supported name/avatar/time zone, source role, active/deleted state, and source membership data. Normalize email case-insensitively and match only against real email addresses in the target realm. At apply time, re-check mapped accounts so an account deactivated in Zulip after preview is not reactivated. New users are created without a password and without sending invitations. Existing profile/settings are preserved; role changes only raise to the higher mapped role.

Source role mapping is specified in FR-015. Preserve the normalized source-person-to-`UserProfile` mapping in the checkpoint so all messages and memberships for one source identity resolve consistently.

### Source channel

Parsed from the selected source archive with source ID, display name, description, privacy, members, and history. Match target `Stream` records by case-insensitive name. A match keeps Zulip channel settings; a new channel receives the source-supported name, description, and privacy. Apply exclusion before channel creation, membership changes, message insertion, or channel-specific attachment handling. If source channels collide case-insensitively and cannot be represented unambiguously, flag the collision in preview and require the manager to exclude all but one.

### Imported conversation

Represents one source channel, one-to-one direct conversation, or group direct conversation. Channel conversations resolve to matched/created Zulip streams and recipients. Direct conversations resolve to the set of mapped Zulip users and reuse the existing Zulip direct-message recipient/group where present; otherwise create the corresponding conversation using existing recipient/group helpers.

### Imported message and attachment

Each message retains mapped author, original source timestamp, converted body, target conversation, source-specific topic/thread mapping, supported reactions, and supported pinned/starred state. Create messages through bulk historical insertion, not normal send actions. Create read user-message rows without mention flags so imports create no unread or Mentions state. Store imported file copies through current upload-storage helpers, attributed to the mapped sender. If a file remains unavailable after retries, leave its source link in the message and record it in the summary while continuing other work.

## Realm permission setting

Add a `history_imports_group` foreign key on `Realm`, integrated with `Realm.REALM_PERMISSION_GROUP_SETTINGS`. Its default is the Administrators system group; NOBODY is an allowed value. Owners remain authorized regardless of group membership. Follow the normal realm setting path for validation, audit records, client events, and permission-setting UI. The server-level `HISTORY_IMPORTS_ENABLED` rollout switch is separate from this organization permission.
