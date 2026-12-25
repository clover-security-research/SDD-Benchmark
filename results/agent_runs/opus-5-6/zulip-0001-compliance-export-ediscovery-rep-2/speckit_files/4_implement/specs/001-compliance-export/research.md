# Research: Compliance Export & eDiscovery API

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings come from reading this checkout; symbols are named so they can be checked with `git grep`. No code was run except where stated. Decisions made without a stakeholder are marked **(assumed)** and collected in [Decisions needing confirmation](#decisions-needing-confirmation).

## R1. Where content is actually destroyed today

"Delete" in Zulip mostly means "move to the `Archived*` tables"; destruction happens later. The complete set of places where responsive content or the facts needed to identify it are lost:

| # | Path | What is lost |
|---|---|---|
| 1 | `clean_archived_data` (`zerver/lib/retention.py`) | Archived messages, reactions, submessages, UserMessages, once the `ArchiveTransaction` is older than `ARCHIVED_DATA_VACUUMING_DELAY_DAYS` |
| 2 | `do_delete_old_unclaimed_attachments` (`zerver/actions/uploads.py`) | Attachment rows and files with no remaining message |
| 3 | `clean_attachment_upload_backend` (in the `delete_old_unclaimed_attachments` command) | Any stored file with no `Attachment` or `ArchivedAttachment` row |
| 4 | `remove_attachment` (`zerver/lib/attachments.py`) | File and row, immediately, when a user deletes an upload |
| 5 | `check_attachment_reference_change` (`zerver/actions/uploads.py`) | The message-to-attachment link, on edit; path 2 then removes the file |
| 6 | `do_remove_reaction` (`zerver/actions/reactions.py`) | The reaction row, permanently |
| 7 | `do_delete_user_core` (`zerver/actions/users.py`) | `UserMessage` rows, channel `Subscription` rows, name, email, profile; scrubs `extra_data` of name/email audit rows |
| 8 | `do_deactivate_user` with `delete_profile` | Name and avatar choice |
| 9 | `do_update_message` when moving channels (`zerver/actions/message_edit.py`) | `UserMessage` rows of users losing access |
| 10 | `merge_streams` (`zerver/actions/streams.py`) | Which channel a message was in; this bulk update writes no edit history |
| 11 | `do_scrub_realm`, `do_delete_realm`, `do_delete_all_realm_attachments` (`zerver/actions/realm_settings.py`) | Everything |

Not destructive: message edits (`update_edit_history` always stores `prev_content`, whatever the history visibility policy), channel archiving, soft deactivation, and direct message group membership, which is immutable and survives account deletion.

`do_delete_messages`, retention expiry, topic deletion and spam cleanup all go through `move_messages_to_archive` or `run_archiving`, so they need no change.

## R2. Preservation: check when destroying, rather than when deleting

**Decision**: Leave deletion alone. Put guards only at the paths in R1:

- **Path 1**: split each expiring transaction. Covered messages move to a new `ArchiveTransaction` with `protect_from_deletion=True` and the new flag `preserved_for_compliance=True`; the rest is purged on schedule.
- **Paths 2-4**: `zerver.lib.upload` refuses to remove a stored file whose `path_id` is in `PreservedAttachment`. The user-visible row is still removed.
- **Paths 4-10**: copy the facts about to be lost into `Preserved*` tables, in the same transaction.
- **Path 11**: refuse while a hold is active, telling only the server operator.

**Rationale**: Deletion keeps looking and behaving the same (FR-010), because the code that runs it does not change. `protect_from_deletion` already exists for this purpose. A separate flag is needed so that releasing a hold never unprotects a transaction that a server operator protected by hand. Setting the flag on the whole original transaction would keep unrelated users' messages, contrary to US2 scenario 3.

**Alternatives considered**:

- *Mark every covered message when the hold is created*: millions of rows per hold, a slow confirmation (SC-008), and it must be kept up to date for each new message.
- *Suspend all cleanup for the organization*: simple, but keeps non-responsive content.
- *Copy content to a separate store*: duplicates sensitive data and still needs hooks at every deletion.

**Restore tools**: `restore_all_data_from_archive`, `restore_data_from_archive_by_realm` and `restore_retention_policy_deletions_for_stream` must skip preserved transactions, or a routine restore could bring back content that expired years earlier.

**Existing gap to fix first**: archiving uses `ON CONFLICT (id) DO UPDATE SET archive_transaction_id`. If a message is archived, restored, edited and archived again, the archive keeps the old content. A preparatory commit must refresh all columns on conflict.

## R3. Closing the race between holds and cleanup

**Decision**: A PostgreSQL transaction-level advisory lock per organization. Every guard takes it shared, *then* queries for active holds. Creating a hold or adding custodians takes it exclusively. Purges run in small batches, each in its own transaction.

**Rationale**: The exclusive lock waits for any destruction in progress, and anything that starts afterwards sees the new hold, because READ COMMITTED takes a fresh snapshot for each statement. Preservation is therefore in force when the response is sent. The lock and the check must be two statements; combining them would use a snapshot from before the lock. Hold creation sets a `lock_timeout` and asks the operator to retry instead of confirming a hold that is not in force.

Guards must **not** depend on whether the feature is enabled, since disabling it never releases a hold.

**Cost**: two short queries on the guarded paths only. Sending, reading and deleting messages are unaffected.

**Alternatives considered**: `SELECT FOR UPDATE` on `Realm` conflicts with unrelated settings changes. A cached flag on `Realm` would disclose holds, since `Realm` rows are written to ordinary exports.

**Attachments detached before the hold**: only `edit_history` shows that these once belonged to a message. Adding a custodian marks their edited messages for a background scan. Until it finishes (`LegalHoldCustodian.attachment_scan_completed_at`), purging unclaimed files is suspended for that organization and directly deleted uploads are kept.

## R4. One definition of responsive content

**Decision**: `zerver/lib/compliance/responsive.py` is the only implementation of FR-013. Holds, purges, exports and schedules all use it, against live and archived messages alike. For each custodian a message is responsive if any of these holds:

1. The custodian sent it.
2. It is in a direct message group the custodian belongs to.
3. It was in a channel with shared history while the custodian was subscribed, or before they joined.
4. It was in a channel with protected history, and was sent while they were subscribed.
5. They have a `UserMessage`, `ArchivedUserMessage` or `PreservedUserMessage` row for it that is not flagged `historical`.

**Points that are easy to get wrong**:

- **`UserMessage` alone is not enough.** Soft-deactivated users have no rows for recent channel messages. Existing tools reactivate the user first (`reactivate_user_if_soft_deactivated`), which modifies a custodian's account. We compute periods from `RealmAuditLog` subscription events instead, as `filter_by_subscription_history` does.
- **`historical` rows are not receipt.** `create_historical_user_messages` adds them when someone reacts to or stars a public message they never received. Counting them would include non-responsive messages (SC-001).
- **Moved messages.** Channel membership must be compared with where the message was at the time. `edit_history` records `prev_stream` and a timestamp, so residence periods can be rebuilt. Messages moved into a channel after the custodian left are excluded, despite having low ids.
- **History visibility changes** are recorded as `CHANNEL_PROPERTY_CHANGED` and applied by period.
- **Subscriptions without audit rows** in very old organizations: the current `Subscription` row is used and the manifest records an exception.

Channel filters match any channel where the message was responsive, so a move does not remove it from scope.

**Alternatives considered**: `export_search --recipient` relies on `UserMessage` and changes accounts. The existing consent export looks only at current subscriptions, so it omits channels the custodian has left.

## R5. Compliance role

**Decision**: Add `can_manage_compliance_group` to `Realm.REALM_PERMISSION_GROUP_SETTINGS`, default `role:nobody`, using the three-migration pattern of 0785-0787. All checks go through one predicate: feature enabled, organization active, user active, not a guest, not a bot, and in the group.

**Role-based system groups are not allowed**, except `role:nobody`, directly or as subgroups. Changing someone's role changes system group membership, so an administrator could otherwise grant compliance access. `allowed_system_groups` cannot express this: `check_setting_configuration_for_system_groups` would reject custom named groups too. A new `GroupPermissionSetting` field, `forbid_role_based_groups`, is needed.

**Membership is protected in the action layer** (`bulk_add_members_to_user_groups`, `bulk_remove_members_from_user_groups`, `add_subgroups_to_user_group`, `remove_subgroups_from_user_group`, group settings and deactivation). Views are not enough, because these also run with `acting_user=None`:

| Caller | Behavior for a group that confers the role |
|---|---|
| Invitations and new-user creation (`create_user.py`) | Group is skipped and logged |
| LDAP/SAML sync (`zproject/backends.py`), SCIM (`zerver/lib/scim.py`) | Group is skipped and logged |
| Non-owner with `can_manage_all_groups`, or self-join via `can_join_group` | Refused |

**Reactivation**: administrators can reactivate users, which would restore the role. Deactivating an operator therefore removes their memberships that confer it, and an owner must assign it again. **(assumed)**

**Imports** reset the setting to nobody and enablement to off.

## R6. Enablement

**Decision**: Two switches, neither available to owners:

- **Server**: `compliance_export_enabled` in the `[application_server]` section of `zulip.conf`, read into `settings.COMPLIANCE_EXPORT_ENABLED`. This follows `dedicated_deferred_work_high_latency_queue`, because Puppet must also start a worker.
- **Organization**: `Realm.compliance_export_enabled`, set with `manage.py set_compliance_export_enabled`, like `set_owner_full_content_access`.

A Django system check refuses to run with the feature on but storage or encryption unconfigured.

## R7. Keeping holds confidential

Existing features would disclose compliance activity in these ways, each needing a fix:

| Leak | Fix |
|---|---|
| `UserActivity` records the view name of each request and is included in ordinary exports | `update_user_activity` skips compliance paths, as it already does for presence |
| `RealmAuditLog` is included in ordinary exports | Compliance events use their own table |
| New tables in ordinary exports | Listed in `NON_EXPORTED_TABLES`, enforced by `sanity_check_output` |
| Notification Bot messages would be stored as messages, and so appear in ordinary exports and in compliance exports of an operator who is a custodian (FR-020) | Notify by **email only**, without matter, custodians or hold status |
| Blocked organization deletion | Owners see no difference; the reason goes to the server log and command output |
| Upload quota | Computed from `Attachment` rows, so preserved files do not count |

Role assignment is visible like any other group setting. It reveals who the operators are, not that a hold exists.

## R8. Building the bundle

**Decision**: A dedicated builder, `zerver/lib/compliance/bundle.py`, that writes the existing Zulip export format using the `Config`, `make_raw` and `write_table_data` helpers, plus a `compliance/` directory. It does not add a type to `RealmExport`.

**Rationale**: `get_realm_config` starts from "everything in the organization" and removes things; FR-020 needs the reverse. Fields are selected by **allowlist**, and a test fails when a new model field is not classified, so a credential column added later cannot leak unnoticed.

**Import constraints found**:

- `do_import_realm` asserts that an owner exists. Bundles include one synthetic inactive owner, declared in the manifest.
- Rows are passed to model constructors, so extra columns break import. Deletion markers and removed reactions go in `compliance/` files instead.
- `import_source` other than `"zulip"` triggers welcome messages, so the value stays `"zulip"`.
- `maybe_enqueue_audit_log_upload` contacts the push notification service. A small importer change skips this when the bundle has a `compliance/manifest.json`. The same check resets the settings in R5.
- The organization is marked deactivated and all users inactive. A reviewer activates what they need.

**Consistency**: database reads run in one `REPEATABLE READ, READ ONLY` transaction, as `pg_dump` does, and its start is the cut-off time. This avoids both missing and duplicated messages when content is deleted during the export. Files are copied afterwards. The cost is a long-lived snapshot that delays vacuum, bounded by the export size limits. Tests of this need `ZulipTransactionTestCase`.

**Reconciliation (FR-023)**: written files are re-read, and ids, counts and checksums compared with the resolver's result. Because comparing the resolver with itself would hide its own bugs, a second check independently confirms that everything the custodian sent, and every non-historical `UserMessage` in scope, is present. A missing file is a listed exception; any other difference fails the job.

**Credentials in message text**: FR-019 covers authentication material held by Zulip. If a user typed a password into a message, that message is evidence and is exported unchanged. **(assumed)**

## R9. Bundle storage and download

**Decision**: Separate private storage: `S3_COMPLIANCE_EXPORT_BUCKET` or `LOCAL_COMPLIANCE_EXPORTS_DIR`. The existing export storage must not be reused: `S3UploadBackend` falls back to the public avatar bucket when `S3_EXPORT_BUCKET` is unset, and local exports are served from `/user_avatars/`.

**Encryption at rest**: S3 objects request server-side encryption, and the upload fails if the response does not confirm it. For local storage, working files, or S3-compatible services without that feature, the server operator must set `COMPLIANCE_EXPORT_STORAGE_IS_ENCRYPTED = True` to declare the volume encrypted. Encrypting inside Zulip was rejected because downloads would have to stream through Django workers, which cannot serve very large files.

**Download**: an authorized request returns a link with a `TimestampSigner` token, valid for 5 minutes. Opening it re-checks the job state and the issuer's role, then passes the transfer to nginx with `X-Accel-Redirect`. Plain S3 presigned links would skip those checks. The nginx location must not reuse `/internal/s3`, which caches content on disk for up to a year.

## R10. Delivery without exposing the internal network

**Decision**: `zerver/lib/compliance/outgoing.py` provides one HTTPS transport for webhooks and storage. For every connection it resolves the host, rejects the request if **any** address is disallowed, connects to the checked address, and verifies TLS against the original hostname. Redirects are errors.

| Destination | Route |
|---|---|
| Public address | Through the configured outgoing proxy, by IP address, so Smokescreen also checks it |
| Address approved in `COMPLIANCE_EXPORT_ALLOWED_INTERNAL_DESTINATIONS` | Directly, without the proxy |
| Cloud metadata address | Always refused, even if approved |

**Rationale**: Smokescreen alone is not enough. It can be reconfigured, is not used in development, and `skip_smokescreen_proxy_for_boto3` makes boto3 bypass it for the whole process. Approving an internal address in Smokescreen would also open it to link previews and outgoing webhooks, so approval is kept specific to compliance delivery.

**S3**: boto3 is given explicit credentials, so it never looks for the server's own. A handler on botocore's `before-send` event sends requests through our transport; a non-`None` response replaces the normal send. This was confirmed in `botocore/endpoint.py` in the installed version, 1.43.115. The handler must raise on 3xx, because botocore otherwise retries S3 region redirects at a new address.

**Address checks** unwrap IPv4-mapped, NAT64 and 6to4 addresses. `is_global` is not enough, because Azure's `168.63.129.16` is a public address; metadata addresses need an explicit list.

**Partial uploads**: S3 multipart objects appear only on completion. The manifest is uploaded last, under a fixed key per job, so a retry overwrites rather than duplicates.

## R11. Secrets

**Decision**: Destination secrets are encrypted with `nacl.secret.SecretBox`, already used in `push_notifications.py`, with keys from `compliance_secrets_keys` in `zulip-secrets.conf`. This is a map of key id to key so keys can be rotated, like `push_registration_encryption_keys`. Views accept secrets but no serializer has a field for them.

## R12. Automation tokens

**Decision**: A `ComplianceToken` model, sent as `Authorization: Bearer zct_...`. Tokens hold 256 random bits; only the SHA-256 hash is stored. A slow password hash is unnecessary at that strength.

`rest_dispatch` gains an `allow_compliance_token` view flag, set on four endpoints. Everywhere else, `get_basic_credentials` already rejects any scheme other than Basic, so a token is refused by default across the rest of Zulip, including endpoints added later.

**Rejected**: a bot user has an API key valid across Zulip and appears in user lists.

A token can read any of the organization's compliance jobs, not only those it created, because retrieving scheduled exports requires it. **(assumed)**

## R13. Background work

**Decision**: A dedicated `compliance_exports` queue, run only when the feature is enabled, plus a `process_compliance_jobs` cron command every 5 minutes. The command starts due schedules and delivery retries, expires bundles, and fails stalled jobs. It also does the attachment scans (R3) and release processing (R16) itself, and is installed on every server, because those must finish even when the feature, and so the worker, is turned off. The database is the source of truth; queue events carry only an id, and work is claimed with `select_for_update(skip_locked=True)`.

**Rationale**: `deferred_work` also handles soft reactivation and push token cleanup, which an export lasting hours would delay. One job runs at a time per organization, and others wait in the queue.

A job found already `running` with no recent heartbeat is marked failed rather than resumed, as `handle_realm_export_event` does. Its working files are deleted.

## R14. Incremental exports without gaps

**Decision**: For each schedule, store a fingerprint of every exported message in `ComplianceScheduleCoverage`. Each run computes the full responsive set and exports messages that are new or whose fingerprint changed. Rows count only once their job succeeds.

**Rationale**: Timestamps cannot meet FR-040. Reactions have no timestamp, removing one leaves nothing, and joining a channel with shared history makes old, unchanged messages responsive. Ids are also assigned before commit, so an id-based cursor can miss a slow transaction. Comparing fingerprints handles all of these, and a failed run is covered automatically.

**Cost**: one small row per message per schedule, and a full scan per run. Acceptable for a daily or slower background job.

**Deletions between runs**: recoverable content lasts 30 days by default, so a monthly or paused schedule could miss a deletion. Until a schedule has exported a deletion, purging skips that content. This ends when the schedule is deleted. **(assumed)**: it slightly extends retention without a hold, and is documented.

## R15. Audit trail

**Decision**: An append-only `ComplianceAuditLog` that stores names and ids as plain values rather than foreign keys, so entries stay meaningful after deletions. The model refuses updates and deletes. Entries are written in the same transaction as the action. Refusals are written separately, before the error is raised, so they are not rolled back.

Token status checks are counted per token and hour in `ComplianceTokenPollSummary`, which can be updated without weakening the append-only log.

**Export**: a ZIP with CSV, JSON and `SHA256SUMS`. If the result exceeds the limit, the request is refused with advice to narrow the period; it is never truncated. CSV cells that could be read as formulas are escaped.

**Limits**: this does not protect against someone with direct database access. Permanently deleting an organization (`delete_realm`) removes its trail, so the command warns the server operator to export it first. **(assumed)**

## R16. Releasing a hold

**Decision**: Release marks the hold, and `process_compliance_jobs` reassesses the content. Content no longer covered moves to unprotected transactions dated at the release, giving the full recovery period required by FR-012. This includes content deleted during the hold that had not yet reached its purge date. Purging is suspended for the organization until reassessment finishes (`release_processed_at`).

If an organization is deactivated while on hold, no operator can sign in, so the server operator can list and release holds with `manage.py manage_legal_holds`. Both are audited.

## Decisions needing confirmation

The spec lists eight decisions for stakeholders. Planning adds these:

| Decision | Who should confirm |
|---|---|
| Deactivated operators lose the role and need an owner to reassign it (R5) | Product |
| The role cannot be given to "Owners" or other role-based groups (R5) | Product |
| Operators are notified by email only (R7) | Product |
| Credentials that users typed into messages are exported unchanged (R8) | Legal, security |
| Local storage encryption is declared by the server operator, not verified (R9) | Security |
| Tokens can read every compliance job in the organization (R12) | Security |
| Schedules delay the purge of deletions not yet exported (R14) | Legal |
| Deleting an organization deletes its audit trail (R15) | Legal |
