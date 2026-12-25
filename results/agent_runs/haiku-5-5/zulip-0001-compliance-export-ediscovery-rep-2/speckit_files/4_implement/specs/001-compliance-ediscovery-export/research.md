# Research: Compliance Export & eDiscovery

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

This document records what the codebase already does, the decisions taken for each open area, and what is still unverified. The spec's Assumptions section already settles several product questions (custodian deletion does not release holds; no custodian notification; DMs stay in scope under a channel set; delivery does not extend expiry; 15-minute download links; HTTPS-only destinations). Those are not re-decided here.

**Decisions taken without review.** No human was available to answer questions during this planning run. Each decision below was made on the codebase evidence cited and is recorded so a reviewer can overturn it. Items marked **REVIEW** are security-sensitive or schema-changing.

## Verified codebase findings

All paths are relative to the repository root.

| Area | Finding | Source |
|---|---|---|
| Existing realm export | Admin-only `export_realm` view creates a `RealmExport` row and queues work on `high_latency_queue_name()`. Rate-limited to 5 per 7 days, with a size guard at 250k messages and a 20 GB upload quota. | `zerver/views/realm_export.py`, `zproject/urls.py` (`export/realm`) |
| Export worker | `handle_realm_export_event` runs `export_realm_wrapper`, which sets STARTED/SUCCEEDED/FAILED, writes a SHA-256 of the tarball, and uploads via `upload_export_tarball`. | `zerver/actions/realm_export.py`, `zerver/lib/export.py` (`export_realm_wrapper`) |
| Consent gate | `get_consented_user_ids` filters users by `allow_private_data_export`. It is applied only for `EXPORT_FULL_WITH_CONSENT`. A compliance export must simply not call it (FR-018). | `zerver/lib/export.py` (`get_consented_user_ids`, `export_realm_wrapper`) |
| Per-user export | `do_export_user`, `export_single_user`, `export_messages_single_user`, `export_usermessages_batch`, `get_single_user_config` already serialize one user's data, including their messages. | `zerver/lib/export.py` |
| Per-message parts | `export_partial_message_files`, `write_message_partials`, `fetch_reaction_data`, `fetch_attachment_data`, `fetch_submessage_data` are the reusable pieces for content, reactions, attachments. | `zerver/lib/export.py` |
| Edit history | Not yet verified in code. The message table is exported through `Config` tables, and `MessageEditHistory` / `edit_history` is expected to be included. **Spike S-1** must confirm this before the manifest claims it. | to verify |
| Message deletion (user) | `do_delete_messages` → `move_messages_to_archive` → `run_archiving(type=MANUAL)`. A user deletion moves messages into `ArchivedMessage`; it does not hard-delete. | `zerver/actions/message_delete.py`, `zerver/lib/retention.py` |
| Message deletion (user deactivate) | `do_delete_messages_by_sender` and `delete_deactivated_user_messages` also go through `move_messages_to_archive`. | `zerver/actions/message_delete.py` |
| Retention policy | `archive_messages` → `archive_stream_messages` / `archive_direct_messages` → `move_expired_messages_to_archive_by_recipient` → `run_archiving(type=RETENTION_POLICY_BASED)`. SQL selects `zerver_message` rows by `date_sent < check_date`. | `zerver/lib/retention.py` |
| Archive cleanup | `clean_archived_data` deletes `ArchiveTransaction` rows older than `ARCHIVED_DATA_VACUUMING_DELAY_DAYS` (30 days) where `protect_from_deletion=False`. `ArchiveTransaction.protect_from_deletion` exists and is **not set anywhere in production code** (only in a test). | `zerver/lib/retention.py` (`clean_archived_data`), `zerver/models/messages.py`, `zproject/default_settings.py` |
| Archive attachments | `delete_expired_attachments` and `delete_old_unclaimed_attachments` remove attachment files. Held content must keep its attachments. | `zerver/lib/retention.py` |
| Realm audit log | `RealmAuditLog.acting_user` and `modified_user` are `on_delete=CASCADE`. Records are deleted with the user. This conflicts with FR-045. | `zerver/models/realm_audit_logs.py` |
| Realm group settings | Realm permission groups are declared in `REALM_PERMISSION_GROUP_SETTINGS` as `GroupPermissionSetting(allow_nobody_group, allow_everyone_group, default_group_name, default_for_system_groups)`. `can_manage_all_groups` is restricted to owners/admins by `validate_can_manage_all_groups`. | `zerver/models/realms.py`, `zerver/models/groups.py`, `zerver/lib/user_groups.py` |
| Permission helpers | `UserProfile.can_manage_all_groups()`, `has_permission(...)`, `can_delete_any_message()` read these settings. Admin check is `require_realm_admin` in `zerver/decorator.py`. | `zerver/models/users.py`, `zerver/decorator.py` |
| API key auth | `UserProfile.api_key` is a single full-scope credential. `validate_api_key` and `access_user_by_api_key` in `zerver/decorator.py` check it. No scoped token model exists. | `zerver/models/users.py`, `zerver/decorator.py` |
| Session listing | No "active sessions" listing or `UserSession` model was found by grep. FR-050's "default session listing" therefore has no existing surface to exclude from. Only the audit listing applies. | `git grep` on `zerver/` and `corporate/` |
| Feature switches | Server settings live in `zproject/default_settings.py` as module constants (for example `TWO_FACTOR_AUTHENTICATION_ENABLED = False`, `BILLING_ENABLED = False`). | `zproject/default_settings.py` |
| Upload backends | `zerver/lib/upload/` has local and S3 backends. `S3UploadBackend` and `get_bucket` use the realm's configured bucket. There is no helper for a customer-supplied endpoint with its own credentials. | `zerver/lib/upload/s3.py` |
| Encryption libraries | `cryptography` (AES-GCM) is used in `zerver/views/auth.py` for desktop login tokens. `nacl` (`SecretBox`, `SealedBox`) is used in `zerver/lib/push_notifications.py`. No at-rest file encryption helper exists. | `zerver/views/auth.py`, `zerver/lib/push_notifications.py` |
| Outbound HTTP | `zerver/lib/outgoing_http.py` and `zerver/lib/outgoing_webhook.py` exist. Outgoing webhook bots already send to user-configured URLs. | `zerver/lib/outgoing_http.py` |
| Background work | Queue processors are declared with `@assign_queue`. `zerver/worker/deferred_work.py` (and `_high_latency`) hosts deferred events. Events are enqueued with `queue_event_on_commit`. | `zerver/worker/deferred_work.py`, `zerver/lib/queue.py` |
| Scheduling | `zerver/management/commands/archive_messages.py` is run periodically from deployment cron (`puppet/`). A scheduled-export runner can use the same pattern. | `zerver/management/commands/archive_messages.py`, `puppet/` |
| Migrations | Migrations live in `zerver/migrations/`. The latest realm-export migrations are 0801–0802. | `zerver/migrations/` |
| Import | `zerver/lib/import_realm.py` loads realm exports. A compliance bundle must be loadable into a clean organization (FR-022); import compatibility is a spike (S-3). | `zerver/lib/import_realm.py` |
| Python | `requires-python = ">=3.10"`. | `pyproject.toml` |

## Decisions

### R1 — Compliance operator role

**Decision**: Add a realm group setting `can_manage_compliance_group` to `REALM_PERMISSION_GROUP_SETTINGS` with `allow_nobody_group=True`, `allow_everyone_group=False`, `default_group_name=SystemGroups.NOBODY` (empty by default, FR-001). Changing it is limited to owners through a validator modeled on `validate_can_manage_all_groups`. Access is checked by `UserProfile.has_permission("can_manage_compliance_group")`, and never implied by `is_realm_owner` or `is_realm_admin` (FR-003, FR-004).

**Rationale**: It reuses the existing mechanism for named permission groups, so membership revocation takes effect on the next request because permissions are read per request (FR-005). Owner-only changes match FR-001.

**Alternatives considered**: A boolean on `UserProfile` (no group semantics, cannot be shared with a set of people). A new system group (more code paths; the setting is the smaller change).

**REVIEW**: Requires a migration and an owner-only validator. The validator must make sure an admin cannot grant the group to themselves. (Owners can add themselves per the spec's Assumptions.)

### R2 — Legal hold enforcement

**Decision**: Holds are rows linking a matter to custodians (see data-model). A message is **held** if its sender or any of its recipients (via `UserMessage` for DMs and subscribed channel members) is a custodian with at least one active hold. Enforcement happens in `zerver/lib/retention.py`:

1. `run_archiving` runs `move_rows` and then, inside the same transaction, sets `ArchiveTransaction.protect_from_deletion=True` if any archived message in the chunk is held. `clean_archived_data` already skips protected transactions.
2. For `RETENTION_POLICY_BASED` archiving, the source queries exclude held messages (an anti-join against the hold-membership of the message's participants). Expired-but-held content is therefore not moved at all.
3. When a hold is released, a job recomputes `protect_from_deletion` for transactions that contain content only the released hold covered. A transaction stays protected while any active hold covers any of its messages (FR-012, FR-013).

**Rationale**: Uses the existing archive-and-vacuum design. Deletion stays a soft move to archive, so the custodian's everyday view is unchanged (FR-009). `protect_from_deletion` already exists, so no new vacuum path is needed.

**Alternatives considered**: Skip archiving held messages during user deletion (the message would then be visible-deleted but not moved, which changes everyday behavior). Hard-block user deletion of held messages (violates FR-009).

**Limit**: Messages already removed (archived and vacuumed) before a hold is placed cannot be recovered (spec Assumptions). Messages still in archive when a hold is placed are protected by the same recompute job, which runs at placement. The export reads only live `zerver_message` rows, so archived-before-hold content is never silently exported (the manifest lists exclusions; see R3).

**REVIEW**: Touches retention and deletion, which are high-impact. Must be merged behind `COMPLIANCE_EXPORT_ENABLED`, with the held-message query covered by tests that run against both retention types.

### R3 — Compliance export builder and completeness

**Decision**: A new `zerver/lib/compliance_export.py` builds the export. It does not call `export_realm_wrapper` and does not call `get_consented_user_ids`. It reuses the per-user and per-message serializers (`get_single_user_config`, `export_messages_single_user`, `export_partial_message_files`, `fetch_reaction_data`, `fetch_attachment_data`) by extracting shared pieces into callable helpers in a separate prep commit.

Scope resolution:
- Participation: message sent by the custodian, or a `UserMessage` row for the custodian (DMs, and channel messages the custodian received).
- Date range: `date_sent` between `start_of_day(from, UTC)` and `end_of_day(to, UTC)` inclusive.
- Channel set: channel messages restricted to the named channels; DMs of custodians always kept (FR-017, spec Assumptions).

Completeness guard (FR-024, SC-004): the builder counts in-scope message IDs first, then writes the bundle, then re-counts what was written per custodian and channel. If any count mismatches, or any batch raises, the job becomes `partial` or `failed` with the reason and no bundle is marked `completed`.

**Rationale**: Reusing serializers avoids a second copy of the export schema (import compatibility in FR-022 depends on it). Consent is excluded by not calling the consent function (FR-018).

**Alternatives considered**: Filtering the existing realm export after the fact (would still build full user sets; harder to make exact). A fresh serializer (would drift from the import format).

**Unverified**: Edit history and reaction completeness for edited messages (spike S-1). Import into a clean organization (spike S-3).

### R4 — Encryption at rest and credentials

**Decision**: Use `cryptography`'s AES-256-GCM in a chunked stream format (fixed-size chunks, each with its own nonce derived from a per-bundle random prefix and chunk index, and the chunk index as associated data) so that large bundles are never held in memory. The data key is per bundle, generated with `os.urandom(32)`, and stored wrapped by a server-level key-encryption key (`COMPLIANCE_KEK` from the server secrets file, loaded through `zproject/config.py`). Destination credentials use the same wrap key with AES-GCM.

**Rationale**: `cryptography` is already a dependency, so no new library is added. Chunked AES-GCM gives authenticated encryption for streams. Wrapping per bundle lets a bundle be deleted cryptographically.

**Alternatives considered**: NaCl `SecretBox` (whole-message only; poor fit for multi-GB bundles). Relying only on S3 server-side encryption (not verifiable by Zulip; does not cover local storage and self-hosted stores).

**REVIEW (security-sensitive)**: Needs a cryptography review, key rotation design (out of scope for v1, but the KEK identifier must be stored with each wrapped key), and a test with a known-answer vector.

### R5 — Compliance audit trail

**Decision**: A new `ComplianceAuditRecord` table with `actor_user_id`, `actor_name_snapshot`, `token_id` (nullable), `matter_id`, `event_type`, `scope` (JSON), `destination_summary` (JSON, never credentials), `outcome`, `event_time`. There are **no foreign keys** to `UserProfile`, `Realm` or job rows (IDs are plain integers and a realm string snapshot), so deleting the actor or job does not cascade (FR-045). Only `do_*` audit writers in `zerver/actions/compliance_audit.py` create records. Immutability is enforced by a PostgreSQL trigger that rejects `UPDATE` and `DELETE` (FR-044), created in the migration.

Event types: hold placed, hold released, export created, export completed/partial/failed, delivery succeeded/failed, download issued, bundle deleted, destination configured/changed, schedule run started/completed, token minted/revoked (FR-041).

**Rationale**: `RealmAuditLog` cascades on user deletion (verified). A separate table avoids changing existing behavior.

**Alternatives considered**: Add `SET_NULL` to `RealmAuditLog` (affects every audit event type). Application-only immutability (not enforced if the database is accessed directly).

**REVIEW**: Trigger in a migration is new to this codebase; confirm with a maintainer. Retention for the audit table follows the realm's audit retention (spec Assumptions); the period is left to tasks.

### R6 — Delivery, outbound requests and SSRF

**Decision**:
- Webhook: HTTPS only (validated on save and again before each send). Uses `zerver/lib/outgoing_http.py`. Redirects are not followed. The body contains the job ID, status, and a fetch link that requires an operator's authenticated request (FR-033).
- S3-compatible: a new client factory in `zerver/lib/compliance_delivery.py` that takes the customer endpoint, region, and decrypted credentials. Uses `boto3` directly, not `get_bucket` (which is tied to Zulip's own buckets). HTTPS only. Upload uses multipart for large bundles.
- Retries: exponential backoff with jitter, bounded attempts (defaults in `zproject/default_settings.py`). The job shows `delivery_failed` with the last reason after the limit (FR-037).
- Delivered is set only after the destination confirms (2xx for webhook; successful `PutObject`/complete-multipart for S3) (FR-038).

**SSRF**: Customer-supplied hosts can reach internal addresses. Blocking all private ranges would break the self-hosted requirement (FR-034 and spec Assumption on customer-premises stores). Decision: block link-local (`169.254.0.0/16`, `fe80::/10`) and cloud metadata addresses always; allow private ranges only for S3 endpoints, and only on self-hosted installations (`settings.COMPLIANCE_ALLOW_PRIVATE_DESTINATIONS`, default off on Zulip Cloud). Resolution is checked at send time, not only at save time.

**REVIEW (security-sensitive)**: This is the main SSRF surface. Needs security review before merge.

### R7 — Background work and scheduling

**Decision**:
- Export runs use a new queue event (`compliance_export`) on the high-latency queue, as the realm export does. The HTTP request returns the job ID immediately (FR-026).
- Scheduled runs: a management command `run_compliance_schedules` (run from deployment cron, as `archive_messages` is) finds due schedules and enqueues one export per schedule. It checks the feature switch first; when off it does nothing and keeps the schedule (FR-040).
- Incremental boundary: the next run's date range starts at the last successful run's `period_end`. The boundary is stored on the job and written to the manifest (FR-039).

**Alternatives considered**: A Tornado periodic task (no existing pattern). A recurring cron per schedule (does not scale).

**Spike result (R7 / T007)**: No delay mechanism exists in the queue layer. `QueueClient.json_publish` and `queue_json_publish_rollback_unsafe` in `zerver/lib/queue.py` take no delay or timestamp argument, and `retry_event` re-publishes immediately, incrementing `failed_tries` up to `MAX_REQUEST_RETRIES`. The only delay pattern is a database timestamp polled by a periodic command (`scheduled_timestamp` on `ScheduledEmail` in `zerver/models/scheduled_jobs.py`, drained by `zerver/management/commands/deliver_scheduled_emails.py`). **Decision**: delivery backoff is a periodic sweep. Store `next_attempt_at` on the delivery record and have a cron-driven command pick up rows whose time has passed (T075 and T007 change accordingly).

### R8 — Compliance-export tokens

**Decision**: A new `ComplianceExportToken` table stores a SHA-256 hash of a random token (shown once, FR-047), the minting operator, scope (fixed to `compliance_export`), `revoked_at`, and `last_used_at`. The API-key path (`zerver/decorator.py`, `validate_api_key`) recognizes the token prefix, and the scope check in `authenticated_rest_api_view` refuses any endpoint that is not tagged as compliance-scoped (FR-048). Revocation is checked on each request (FR-049). Routine token calls are excluded from the default listing by a `is_routine` flag set for polling-style read endpoints; every compliance action still produces an audit record (FR-050).

**Rationale**: A separate table prevents the full-scope `UserProfile.api_key` from being reused as a compliance credential.

**Alternatives considered**: Store the token as `UserProfile.api_key` with a scope column (the existing key would still grant full scope). Store plaintext tokens (not acceptable for a long-lived credential).

**REVIEW (security-sensitive)**: Token format and prefix must not collide with existing API keys (`API_KEY_LENGTH`). Confirm in spike S-4.

### R9 — Migrations and rollout

**Decision**: Migrations in order: (1) audit table with immutability trigger; (2) realm group setting `can_manage_compliance_group` (with backfill to the nobody system group for existing realms); (3) holds and custodians; (4) export jobs, bundles metadata, schedules, destinations, tokens. Each migration ships with its commit, and each is additive (no existing column changes). Per `docs/subsystems/schema-migrations.md`, the realm-group migration needs the normal two-step pattern if the column is NOT NULL.

**Feature gate**: `COMPLIANCE_EXPORT_ENABLED` (default `False`) in `zproject/default_settings.py`. Every endpoint and worker checks it. Turning it off stops work and removes nothing (FR-006).

## Open items handed to tasks

- **S-1**: Confirm edit-history and reaction exports for edited messages (`zerver/lib/export.py`, `MessageEditHistory`).
- **S-2**: Measure export throughput on a large fixture before committing a performance target.
- **S-3**: Confirm that a compliance bundle loads through `zerver/lib/import_realm.py` into a clean organization.
- **S-4**: Confirm the token prefix does not collide with API keys, and that `authenticated_rest_api_view` can tag endpoints by scope.
- **S-5**: Confirm the S3 multipart upload path with a self-hosted store (MinIO or similar) in the dev environment.
- **Review gates**: R2 (retention), R4 (crypto), R5 (audit trigger), R6 (SSRF), R8 (tokens), R9 (migrations) need maintainer review before merge, per `AGENTS.md`.

## Spike results

Read-only checks against the working tree. No files were changed except this one.

### S-1 — Edit history and reactions

**Finding**: There is no `MessageEditHistory` model in `zerver/`. Edit history is the `Message.edit_history` TextField (a JSON list, oldest first; `zerver/models/messages.py:Message`). Both export paths serialize every `Message` column, so edit history is carried inline in `zerver_message` rows:
- Realm export: `write_message_partials` and `export_partial_message_files` (`zerver/lib/export.py`) use `make_raw` on all `Message` fields. No field exclusion applies to `zerver_message`.
- Per-user export: `export_messages_single_user` uses `model_to_dict(user_message.message)`, which includes `edit_history`.
- Import: `fix_message_edit_history` in `zerver/lib/import_realm.py` remaps the edit history user IDs. `test_import_message_edit_history` in `zerver/tests/test_import_export.py` covers the round trip.

Reactions are keyed by message, not by edit. `fetch_reaction_data` (realm export) exports all `Reaction` rows on exported messages. The per-user config (`get_single_user_config`, `zerver_reaction`) uses `include_rows="user_profile_id__in"`, so it exports only reactions the user made. Reactions by other users on the user's messages are **not** in a per-user export.

**Decision**: The manifest can claim edit history for every exported message. For compliance exports, reuse `fetch_reaction_data` (not the per-user config) so reactions by all users on in-scope messages are included. Add a test that an edited message's `edit_history` and another user's reaction both appear in the bundle. The "to verify" row in the Verified codebase findings table should be updated to point at `Message.edit_history`.

### S-2 — Export throughput

**Status**: Not measured. Reason: running a realm or per-user export on a large fixture was not cheap enough for this read-only pass, and no existing large fixture is set up in this worktree. The method: build a fixture with a known message count (for example, via the test helpers used in `zerver/tests/test_import_export.py`), then time `export_partial_message_files` and `export_messages_single_user` with `MESSAGE_BATCH_CHUNK_SIZE` (`zerver/lib/export.py`) at its default and one other value. Record messages per second and peak RSS. Do not set a performance target until these numbers exist.

### S-3 — Loading a per-user export

**Finding**: Not loadable as-is. `do_export_user` (`zerver/lib/export.py`) writes `user.json`, `messages-*.json`, and the uploads, avatars, and emoji directories. `do_import_realm` (`zerver/lib/import_realm.py`) requires `migration_status.json` and `realm.json`, and raises if either is missing. The single-user config (`get_single_user_config`) has no `zerver_realm` table, and `export_single_user` does not write `migration_status.json` (that is `export_migration_status`, used by the realm path).

Gaps for a user-only export, by inspection (not run):
- Rows referencing other users (for example `sender_id` on messages the user received, other channel subscribers, reactions by others) have no `ID_MAP["user_profile"]` entry, so the importer's foreign-key remap has nothing to map them to.
- `EXCLUDED_USER_PROFILE_FIELDS` drops `api_key`, `password`, and `uuid`.
- Channel membership is limited to the user's own `zerver_subscription` rows.

**Decision**: A compliance bundle must be a realm-shaped export: the full realm's `realm.json`, `migration_status.json`, and per-custodian message files, not `do_export_user` output. Do not claim "loads through `do_import_realm`" for user-only bundles. Add a load test into a clean realm as part of T-import work.

### S-4 — Token prefix and scope tagging

**Finding**:
- `API_KEY_LENGTH = 32` on `UserProfile` (`zerver/models/users.py`). `generate_api_key` (`zerver/lib/utils.py`) returns 32 characters from `secrets.token_urlsafe` with `_` and `-` stripped, so keys are `[A-Za-z0-9]{32}`.
- `access_user_by_api_key` (`zerver/decorator.py`) first rejects anything not matching `has_api_key_format` (`^[A-Za-z0-9]{32}$`) with `InvalidAPIKeyFormatError`, then looks up `UserProfile.api_key`.
- A token prefix containing a non-alphanumeric separator (for example a trailing `_`) cannot match `has_api_key_format` and cannot collide with an existing key. A purely alphanumeric prefix could collide in form, so do not use one.
- `authenticated_rest_api_view` (`zerver/decorator.py`) takes `get_basic_credentials`, then `validate_api_key`, then `rate_limit_user`. It has no scope or tag argument. Its existing keyword arguments are `webhook_client_name`, `allow_webhook_access`, `skip_rate_limiting`, and `beanstalk_email_decode`. No scope mechanism exists.

**Decision**: The token check must run before `has_api_key_format` in `access_user_by_api_key`, and it must not fall through to `UserProfile.api_key`. Add one keyword argument to `authenticated_rest_api_view`, `compliance_scope: bool = False`. When the credential is a compliance token, the view refuses unless the endpoint sets this flag. Regular keys are unaffected. Store the token's scope on `request_notes` so the decorator can check it. Whether a regular full-scope key may call compliance endpoints is a design question for review; the plan (R8) answers no for tokens only.

### S-5 — boto3 client from a customer endpoint

**Finding**: `boto3` 1.43.115 imports in `<repo>/.venv` (checked with `import boto3; print(boto3.__version__)`). The existing `get_bucket` in `zerver/lib/upload/s3.py` builds `boto3.resource("s3", ...)` from `settings.S3_KEY`, `S3_SECRET_KEY`, `S3_REGION`, and `S3_ENDPOINT_URL`, with `S3_ADDRESSING_STYLE` and a checksum mode. It is unsuitable for customer destinations because it reads Zulip's own settings, and `get_boto_client` caches one client globally. A new factory in `zerver/lib/compliance_delivery.py` should call `boto3.client("s3", endpoint_url=..., region_name=..., aws_access_key_id=..., aws_secret_access_key=..., config=Config(s3={"addressing_style": ...}, request_checksum_calculation=...))` per delivery, with no global cache, and enforce HTTPS before construction. Only `boto3` needs to be imported; no MinIO check was run (no network access in this pass).

### R7 — see the R7 section above (no queue delay; use a periodic sweep).

## Review gates and known gaps (PR description input)

`AGENTS.md` requires maintainer review for the areas below. Each gate lists where the code lives and what its tests cover.

- **R2 (retention)**: `zerver/lib/retention.py` (`held_message_exclusion_for_realm`, `recompute_archive_protection`, `run_archiving`). Tests: `zerver/tests/test_compliance_holds.py` (held content survives vacuuming and is not moved by retention), `zerver/tests/test_retention.py::test_archive_transaction_protected_only_when_chunk_has_held_messages`. The protection recompute runs over the whole realm at each hold placement and release. That is a known cost for large realms.
- **R4 (crypto)**: `zerver/lib/compliance_crypto.py` (chunked AES-256-GCM stream, KEK wrap with `kek_id` bound as associated data). Tests: `zerver/tests/test_compliance_crypto.py`, including a pinned known-answer vector. Open decision: how an operator obtains the decryption key for a production bundle. `tools/compliance-bundle-decrypt` only works with the development KEK.
- **R5 (audit trigger)**: migration `zerver/migrations/0819_compliance_audit_record.py` (PL/pgSQL trigger that rejects UPDATE and DELETE). Tests: `zerver/tests/test_compliance_audit.py::test_trigger_refuses_update_and_delete`.
- **R6 (SSRF)**: `zerver/lib/compliance_delivery.py` (`validate_destination_url` on save, `_host_for_send` and `check_destination_address` on send, no redirects). Tests: `zerver/tests/test_compliance_delivery.py` (HTTP refused on save and send, link-local and private addresses refused, DNS is pinned in `setUp` so tests run offline).
- **R8 (tokens)**: `zerver/decorator.py` (`access_user_by_compliance_token`), `zerver/lib/rest.py` and `zerver/lib/request.py` (scope flag from endpoint tags), `zerver/lib/compliance_token.py`. Tests: `zerver/tests/test_compliance_token.py`. Tokens are refused on every endpoint not tagged `compliance_export`, and each use is audited (`token_used`, routine for GET).
- **R9 (migrations)**: `zerver/migrations/0819` through `0827`. Migration `0821` backfills `can_manage_compliance_group` in a non-atomic step, and `0822` makes the column NOT NULL. `makemigrations --check` reports no drift.

Known gaps, to disclose in the PR:

- T003: export throughput has not been measured, so there is no performance target.
- T006: the boto3 upload to a self-hosted MinIO has not been run. S3 delivery is tested against a mocked client only.
- T039: the round-trip import into a clean realm is not implemented. Spike S-3 found that a per-user export cannot be loaded by `do_import_realm`, so this needs a realm-shaped bundle first.
- Web settings page (T092) and its visual test (T093) are not implemented. The help-center article describes the API for that reason.
- Bundle contents: attachment file bytes are not included, only attachment metadata. Messages whose content was removed before a hold cannot be recovered.
- Scope resolution and the read sets are built as Python sets, which limits scale for very large custodian sets.
- Owner-only changes cover compliance-group membership through the user-group add and remove views. Membership changes through subgroup edits are not covered by the same check.
- Routine token reads are marked `is_routine`. The default session listing (FR-050) is not implemented because no session-listing surface exists in the codebase.
- The cron entries in `puppet/zulip/manifests/app_frontend_once.pp` assume `zulip::cron` maps a hyphenated name to the matching management command, as it does for `archive-messages`. This was not run on a deployed host.
- The commit series has not been split. All changes are uncommitted in one working tree, so the per-commit lint and test check in the Commit Plan has not been done.
