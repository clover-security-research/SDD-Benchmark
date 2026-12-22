# Phase 0 Research: Compliance Export & eDiscovery

**Feature**: `001-compliance-export-ediscovery` | **Date**: 2026-11-26

No clarifier was available for this planning pass. Every open question
below was settled by reading the existing Zulip code and choosing the
option that best fits the spec and Zulip's conventions. Each decision
records the code it is based on, so reviewers can check the reasoning.
Decisions marked **[review]** are product or security tradeoffs that a
maintainer should confirm before implementation begins (AGENTS.md:
"Don't make design or UX decisions silently").

---

## R1. How the compliance operator role is represented

**Decision**: Add a realm permission group setting,
`Realm.can_access_compliance_features_group`, registered in
`Realm.REALM_PERMISSION_GROUP_SETTINGS` with the default
`SystemGroups.NOBODY`. It has these extra constraints:

- Only organization owners can change it. This is enforced in
  `zerver/views/realm.py` with the same `OrganizationOwnerRequiredError`
  pattern already used there for `authentication_methods` and
  `message_retention_days`.
- Its value MUST be either `role:nobody` or an anonymous group that has
  only `direct_members` and no `direct_subgroups`. This is enforced by a
  new `GroupPermissionSetting` flag, `require_direct_members_only=True`,
  that the setting-validation code in `zerver/lib/user_groups.py`
  checks.
- Changes are rejected while `settings.COMPLIANCE_FEATURES_ENABLED` is
  `False`.

**Rationale**:

- Group settings are how Zulip expresses permissions today (see
  `Realm.REALM_PERMISSION_GROUP_SETTINGS` in `zerver/models/realms.py`
  and `GroupPermissionSetting` in `zerver/lib/types.py`). Changing a realm group setting already writes a
  `RealmAuditLog` entry of type `REALM_PROPERTY_CHANGED` that records
  old and new values, which satisfies FR-004 at no extra cost.
- Forbidding subgroups and named groups is what keeps the duties
  separate. If the setting could point at a named user group, anyone
  allowed by that group's `can_manage_group` or `can_add_members_group`,
  or by the realm's `can_manage_all_groups` (which administrators can be
  given), could add members. Admitting `role:administrators` or
  `role:owners` as subgroups would quietly give the role to every
  administrator or owner. An anonymous group with only direct members
  can be changed only by changing the realm setting itself, and that is
  owner-only (FR-001, US1 scenario 4).
- An empty default (`role:nobody`) matches US1 scenario 1.

**Alternatives considered**:

- *A new system group (`role:compliance_operators`)*: Rejected. System
  groups are derived from `UserProfile.role`. A role is exclusive, and a
  compliance operator must be able to be any role, from member to owner.
- *A standalone `ComplianceOperator` membership table*: Rejected. It
  duplicates the group-permission machinery, its audit, its events, and
  its settings UI.
- *Allowing a named user group*: Rejected because of how group
  management delegation works (above).

**[review] Visibility**: Like every realm group setting, the value
(the list of member user IDs) is sent to all clients in `/register`
and `realm` `update_dict` events. That shows everyone who the compliance
operators are. It does not show holds, custodians, or exports. Holds are
the information FR-008 protects, and they stay hidden. If maintainers
want operator identity hidden too, the fallback is to leave the setting
out of `fetch_initial_state_data` for users who are neither owners nor
operators. That would be a new pattern and needs discussion.

---

## R2. Where legal-hold preservation hooks into deletion

Findings from `zerver/lib/retention.py`, `zerver/actions/message_delete.py`,
`zerver/actions/users.py`, `zerver/actions/realm_settings.py`,
`zerver/lib/attachments.py`, and
`zerver/management/commands/delete_old_unclaimed_attachments.py`:

| Removal path | Today | Where content goes |
|---|---|---|
| User or admin deletes messages (`do_delete_messages`) | `move_messages_to_archive` → `ArchiveTransaction(type=MANUAL)` | `ArchivedMessage`/`ArchivedUserMessage`/`ArchivedReaction`/`ArchivedSubMessage`/`ArchivedAttachment` |
| Deactivation with message deletion (`delete_deactivated_user_messages`), `do_delete_messages_by_sender` | `move_messages_to_archive` | Archive |
| Retention policy (`archive_messages` cron at 06:00) | `move_expired_messages_to_archive_by_recipient` / `move_expired_direct_messages_to_archive` → `ArchiveTransaction(type=RETENTION_POLICY_BASED)` | Archive |
| Cleanup of deleted data (`clean_archived_data`) | Deletes `ArchiveTransaction` older than `ARCHIVED_DATA_VACUUMING_DELAY_DAYS` unless `protect_from_deletion=True`. This cascades to the archived rows. | **Permanent loss** |
| Unreferenced files (`delete_old_unclaimed_attachments` cron, `get_old_unclaimed_attachments`) | Deletes `Attachment`/`ArchivedAttachment` rows with no messages, and their files | **Permanent loss** |
| User removes an upload (`remove_attachment`) | Deletes the file and the `Attachment` row | **Permanent loss** |
| `do_delete_user` / `do_delete_user_preserving_messages` | Deactivates the user and scrubs or deletes data | Partial loss |
| `do_scrub_realm`, `scrub_deactivated_realm`, `delete_expired_demo_organizations`, `do_delete_realm`, `manage.py delete_realm`/`scrub_realm`/`delete_user` | Hard delete | **Permanent loss** |

**Decision**:

1. Preservation keeps the existing archive design. Deleted or expired
   held content still moves to the archive tables, so users see the same
   behavior as before (FR-007). The archive transaction that holds it is
   then protected from vacuuming.
2. Add a new field, `ArchiveTransaction.protected_by_legal_hold`
   (boolean, indexed, default `False`). It is separate from the existing
   `protect_from_deletion` flag, which administrators set by hand.
   Keeping them apart means releasing a hold never clears protection
   that an administrator set. `clean_archived_data` skips rows where
   either flag is set.
   As a second guard, just before deleting a batch, `clean_archived_data`
   also drops any transaction that contains an `ArchivedMessage`
   matching the current `LegalHoldScope`. This check runs only when the
   realm has an active hold. It covers any future archiving caller that
   bypasses partitioning.
3. **Partition held messages into their own transactions.** Inside
   `move_messages_to_archive` and the two retention query functions,
   message IDs are split into *held* and *not held* (see R3 for the
   predicate). Held IDs go to a separate `ArchiveTransaction` with
   `protected_by_legal_hold=True`. The protection therefore never
   extends retention for users who are not held (SC-002: "Retention
   for users who are not under hold is unaffected"). When a realm has
   no active holds, the queries are unchanged, so there is no
   performance cost to other organizations.
4. **Release** (`do_release_legal_hold` and custodian removal): in the
   same database transaction, recompute `protected_by_legal_hold` for
   the protected transactions in that realm. Clear it on any
   transaction whose archived messages are no longer covered by an
   active hold, and set its `timestamp` to the release time. Resetting
   the timestamp gives content that "was due for removal during the
   hold" a fresh, predictable vacuuming delay, and makes it "eligible
   for removal from that point on" (US2 scenario 6). It is never
   removed instantly. This keeps a mistaken release recoverable for
   `ARCHIVED_DATA_VACUUMING_DELAY_DAYS`.
5. **Attachments**: `get_old_unclaimed_attachments` excludes any
   `ArchivedAttachment` that is linked to an `ArchivedMessage` in a
   protected transaction, and any attachment whose `owner` is currently
   held. When a held owner calls `remove_attachment`, the `Attachment`
   row is still deleted, so the user sees the usual result. The file is
   kept, and an `ArchivedAttachment` copy of the row is written first so
   that exports can still reach it.
6. **Hard-delete paths** (FR-010): add a single guard,
   `ensure_no_legal_hold_blocks_deletion(realm, user=None)` in
   `zerver/lib/legal_hold.py`. It raises `LegalHoldActiveError`, a new
   `JsonableError` whose message names a legal hold as the reason. It is
   called at the top of `do_delete_user_core`, `do_scrub_realm`,
   `do_delete_realm`, and `do_delete_all_realm_attachments`. It is also
   called inside the realm loops in `scrub_deactivated_realm` and
   `delete_expired_demo_organizations`, which log the refusal and skip
   that realm instead of crashing the loop. The management commands
   inherit the guard because they call these actions.
   `deactivate_realm` in `zerver/views/realm.py` checks the guard up
   front whenever `deletion_delay_days` would schedule permanent
   deletion, so the owner gets the explanation immediately instead of
   finding out when the scrub job silently skips the realm.
7. **Deactivation** (`do_deactivate_user`, `do_deactivate_realm`) stays
   allowed (spec edge case). Any message deletion it triggers goes
   through `move_messages_to_archive`, which already partitions held
   messages.

**Rationale**: Each hook sits at a function that every caller already
passes through. There is no new parallel storage for messages, so the
retention module's "never delete a live object" principle, and its
transaction structure, stay intact. Partitioning confines protection to
exactly the held content.

**Alternatives considered**:

- *Protect any whole transaction that contains a held message*: Simpler,
  but one held message in a 1,000-message retention batch would keep the
  other 999 messages from users who are not held. This violates SC-002
  and is surprising from a privacy point of view.
- *Skip held messages in retention so they stay live*: Violates FR-007,
  because expired content would stay visible.
- *Copy held content into a separate `PreservedMessage` table*: Duplicates
  the archive schema, the restore logic, and the attachment bookkeeping.

---

## R3. Defining "held" efficiently

**Decision**: `zerver/lib/legal_hold.py` exposes
`get_legal_hold_scope(realm) -> LegalHoldScope | None`. It returns
`None` when the realm has no active hold (the fast path). Otherwise it
returns a frozen dataclass with:

- `held_user_ids`: custodians in any active hold.
- `held_dm_recipient_ids`: `Recipient` IDs of type `PERSONAL` whose
  `type_id` is a held user, plus `DIRECT_MESSAGE_GROUP` recipients that
  have a held user among their subscribers.

A message is held if `sender_id IN held_user_ids` or
`recipient_id IN held_dm_recipient_ids`. This matches the spec
assumption "What a hold preserves". In the retention SQL this becomes
`zerver_message.sender_id = ANY(%s) OR zerver_message.recipient_id =
ANY(%s)`. The query can use the existing
`zerver_message_realm_sender_recipient` and recipient indexes.

**Rationale**: Active holds are rare and custodian lists are small, often
fewer than 100 users. Computing the scope once per realm per run is
cheap. Direct-message recipients are bounded by the custodians'
conversation count.

---

## R4. Compliance export engine: reuse vs. new pipeline

Findings: `zerver/lib/export.py` (`do_export_realm`,
`export_partial_message_files`, `export_attachment_table`,
`export_uploads_and_avatars`, `launch_user_message_subprocesses`, and
`Config`/`export_from_config`) produces the bundle that
`zerver/lib/import_realm.py` imports. Consent is threaded through
`export_type` and `exportable_user_ids`. `EXCLUDED_USER_PROFILE_FIELDS`
already drops `api_key`, `password`, and `uuid`. The `NON_EXPORTED_TABLES`
list already drops the `otp_*`, `two_factor_*`, and `social_auth_*`
tables. The importer does not know about `ArchivedMessage`.

**Decision**: Build `zerver/lib/compliance_export.py`. It produces a
standard Zulip export tree, so it stays importable (FR-018), but it
selects messages with an explicit **scope** instead of consent:

1. **Config tables**: run `export_from_config` on a new
   `get_compliance_realm_config()`. This is derived from
   `get_realm_config()` with consent switched off. It behaves like
   `EXPORT_FULL_WITHOUT_CONSENT` for structural tables: realm, channels,
   subscriptions, groups, user profiles without secrets, custom profile
   fields, and emoji. It removes the per-user private child tables that
   are not responsive and are not needed for display: drafts, saved
   snippets, alert words, muted users and topics, presence, activity,
   `UserActivityInterval`, onboarding steps, scheduled messages,
   navigation views, push devices, and analytics. Compliance-only tables
   and `RealmAuditLog` are never exported in bundles.
2. **Message selection**: `compute_compliance_message_ids(scope)`
   returns the live `Message` IDs and the `ArchivedMessage` IDs in
   scope. It applies the custodian, channel set, `include_direct_messages`
   flag, and `[start, end)` date range, using the semantics in FR-012 and
   FR-013. It works in ID-ordered batches through
   `get_id_list_gently_from_database`.
3. **Preserved deleted content** (FR-015): archived rows in scope are
   written into the same `messages-*.json` partials as ordinary
   `zerver_message` rows, together with their archived usermessages,
   reactions, submessages, and attachments. They are therefore imported
   and *visible to reviewers*, which is the purpose of an eDiscovery
   bundle. They are marked as deleted in two places:
   `compliance_manifest.json` → `preserved_deleted_message_ids`, and a
   new optional per-row key, `compliance_deleted: true`. The importer
   strips that key before inserting the row, and after import it records
   the IDs in a `RealmAuditLog` note for reviewers.
4. **Attachment files**: reuse `export_uploads_and_avatars`. It is
   wrapped so that a missing file becomes a manifest exclusion
   (`reason: "file_missing_from_storage"`), not an exception (spec edge
   case).
5. **Secrets** (FR-017): reuse `EXCLUDED_USER_PROFILE_FIELDS` and
   `NON_EXPORTED_TABLES`, and add the new compliance tables to
   `NON_EXPORTED_TABLES`. After the bundle is written, run
   `assert_bundle_has_no_secrets(output_dir)`, which scans every table
   name and key against a deny-list. If it finds anything, the job fails
   (SC-004). The importer already forces new passwords for imported
   users (`import_realm` sets unusable passwords), which covers the
   credential-reset part of FR-018.
6. **Chunking and progress** (FR-020): the job runs in the
   `deferred_work_high_latency` queue (`zerver/worker/deferred_work_high_latency.py`),
   the same queue that ordinary realm exports use. Progress is
   `ComplianceExport.progress_percent`. It is updated after each
   message batch and each stage, and saved with `update_fields` so the
   writes stay cheap. Parallelism reuses
   `settings.DEFAULT_DATA_EXPORT_IMPORT_PARALLELISM`.
7. **Ordinary export unchanged** (FR-021): no consent code paths in
   `export.py` change. The changes to `export.py` are limited to
   (a) extracting small helpers that the compliance export calls, in
   no-op refactoring commits, and (b) leaving compliance audit event
   types out of `custom_fetch_realm_audit_logs_for_realm` and
   `custom_fetch_realm_audit_logs_for_user`. Change (b) is needed so that
   an administrator's realm export, or a custodian's single-user export,
   cannot reveal holds (FR-008, US7 scenario 3).

**Alternatives considered**:

- *Add `RealmExport.EXPORT_COMPLIANCE` and reuse `export_realm_wrapper`*:
  Rejected. Compliance jobs would appear in `GET /export/realm`, which
  administrators can read. The model also has no place for scope,
  manifest, destination, or delivery state.
- *A custom non-Zulip JSON format*: Rejected. It breaks FR-018 and SC-003.

---

## R5. Bundle encryption at rest and download links

**Decision**:

- Write the bundle as a tarball, then encrypt it with **envelope
  encryption**: a random 256-bit data key per bundle, AES-256-GCM in
  framed chunks of 1 MiB with a counter nonce and the frame index in
  the AAD, using the `cryptography` package, which is already a
  dependency (`zerver/views/auth.py` uses `AESGCM`). The data key is
  wrapped with a server key from a new secret,
  `compliance_encryption_keys` in `zulip-secrets.conf`. That secret is a
  JSON dict of key ID → key, which allows rotation. It follows the
  `push_registration_encryption_keys` pattern in
  `zproject/computed_settings.py` and is generated by
  `scripts/setup/generate_secrets.py`.
- Store the ciphertext through the existing export storage backend:
  `S3_EXPORT_BUCKET` or the local `LOCAL_UPLOADS_DIR`. Add new methods,
  `store_compliance_bundle` and `delete_compliance_bundle_from_storage`,
  on `ZulipUploadBackend` under a separate `compliance/` prefix.
- **Downloads** (FR-030): `POST /compliance/exports/{id}/download_url`
  returns a URL to `GET /compliance/bundles/{signed_token}`. The token
  is a `django.core.signing.TimestampSigner` signature, salted per
  purpose, over `(export_id, bundle_sha256, realm_id)`. It expires after
  `COMPLIANCE_DOWNLOAD_LINK_SECONDS` (default and maximum 900). The
  endpoint checks the signature, the age, that the job is still
  `completed`, and that the bundle hash matches, then streams the
  plaintext tarball by decrypting it frame by frame with a
  `StreamingHttpResponse`. The pattern follows
  `generate_unauthed_file_access_url` in `zerver/views/upload.py`. The
  link works only for one bundle, because the hash and ID are inside
  the signature.
- **Delivery** to S3 or webhook fetch uses the same decrypting stream.

**Rationale**: The spec requires encryption at rest (FR-030), a short
link lifetime, and binding to one bundle. A presigned S3 URL would hand
out ciphertext, or would require server-side S3 encryption that doesn't
exist on local storage. Streaming through Django uses a uWSGI worker for
the duration of the download. That is acceptable for a rare, operator-only
action, and is recorded as a performance note in the plan.

**Alternatives considered**: relying on S3 SSE only (it doesn't cover
local storage, and isn't app-controlled); handing out the data key with
the download (it pushes decryption onto review platforms and breaks
"import into clean server").

---

## R6. Outbound delivery and SSRF controls (FR-023)

Findings: `zerver/lib/outgoing_http.py` `OutgoingSession` sends all
traffic through Smokescreen, the server's egress proxy. Smokescreen
denies private ranges by default. Server administrators can allow
ranges with `[http_proxy] allow_addresses` and `allow_ranges` in
`/etc/zulip/zulip.conf` (`puppet/zulip/manifests/smokescreen.pp`). S3
uploads skip the proxy by default (`S3_SKIP_PROXY`) only for the
server's *own* bucket.

**Decision**:

- Webhook POSTs use `OutgoingSession(role="compliance_delivery",
  timeout=...)`.
- S3-compatible uploads use a dedicated `boto3` client that is
  *always* configured with Smokescreen as its proxy
  (`botocore.config.Config(proxies=...)`), whatever `S3_SKIP_PROXY` says.
  Uploads are multipart for large bundles.
- **Validation when saving and before each attempt**
  (`zerver/lib/compliance/destinations.py`): the scheme must be `https`,
  and every A/AAAA record of the host must be outside
  loopback/link-local/RFC1918/ULA/CGNAT/`169.254.169.254`/`fd00:ec2::254`
  unless it falls in `settings.COMPLIANCE_DELIVERY_ALLOWED_PRIVATE_RANGES`
  (CIDR list, default empty). This gives operators a clear error at
  save time (US4 scenario 4). Smokescreen remains the authoritative
  enforcement at connect time and defeats DNS rebinding.
- The documentation tells administrators who allow a private range
  (for example, on-premises MinIO) to add it both to
  `COMPLIANCE_DELIVERY_ALLOWED_PRIVATE_RANGES` and to `[http_proxy]
  allow_ranges`.

**[review]** Configuring the same range in two places is a known source
of mistakes. The alternative, reading Smokescreen's allowlist from
`zulip.conf` through `get_config`, ties app logic to the proxy's
configuration and does not work when an external proxy is used. The
plan keeps an explicit Django setting and documents the pairing.

---

## R7. Delivery retries, schedules, and bundle expiry

**Decision**: Add a management command, `manage.py
run_compliance_jobs`, registered as a `zulip::cron` entry that runs
every 5 minutes in `puppet/zulip/manifests/app_frontend_once.pp`, next
to `archive-messages`. Each run:

1. Creates a `ComplianceExport` and queues it for every
   `ComplianceExportSchedule` that is due (`state=active`,
   `next_run_time <= now`). Scheduled runs use
   `[schedule.last_successful_run_end, now)` as the "changed since"
   window (R8).
2. Queues a delivery for every `ComplianceDeliveryAttempt` that is due.
   Backoff is `min(60s × 2^n, 1h)` with ±10% jitter. Once 24 hours have
   passed since the first attempt
   (`COMPLIANCE_DELIVERY_RETRY_HOURS`), the job is marked
   `delivery_failed` and an audit entry is written.
3. Expires completed bundles older than `COMPLIANCE_EXPORT_RETENTION_DAYS`
   (default 30): deletes them from storage, sets `bundle_state=expired`,
   and writes an audit entry.

Delivery itself runs in the `deferred_work` queue under a new event
type, `compliance_delivery`, so slow destinations never block the cron.

**Rationale**: Zulip already runs periodic work through `zulip::cron`
commands (`archive_messages`, `delete_old_unclaimed_attachments`).
Queue workers have only crude retry (`retry_event`) and cannot express a
24-hour backoff window. A database-backed "next attempt time" survives
restarts. Only one host runs the `app_frontend_once` crons, so jobs are
not duplicated. Each run also takes a row lock with
`select_for_update(skip_locked=True)`, which keeps it safe if two
instances overlap.

**Alternative considered**: a supervisor daemon like
`deliver_scheduled_messages`. Rejected, because minute-level precision
isn't needed and a daemon adds operations burden.

---

## R8. Incremental ("changed since") semantics

**Decision**: When run with `changed_since=T` (scheduled runs), a
message is in scope if it otherwise matches the scope and any of these
is true:

- `date_sent >= T`
- `last_edit_time >= T`, which covers content edits and moves
- it was archived (preserved) in an `ArchiveTransaction` whose
  `timestamp >= T`, which covers newly preserved deletions (US4
  scenario 6)

Each scheduled run's own `[T, run_start)` window is recorded on the
job. `schedule.last_successful_run_end` advances only when the job
completes successfully, so a failed run is covered by the next one.

**Known limitation [review]**: `Reaction` rows have no timestamp. A
reaction added to an older, unedited message is therefore not picked
up by incremental runs. The plan documents this in the API docs rather
than adding a timestamp column to `zerver_reaction`, a very large hot
table, because that needs separate discussion. Full (non-incremental)
exports always include current reactions.

---

## R9. Compliance tokens (FR-034, FR-035)

Findings: API keys live in `UserProfile.api_key`, and
`zerver/decorator.py` `access_user_by_api_key` /
`has_api_key_format` validate them. There are no scoped tokens in
Zulip today. `rest_path` handlers accept a `(view, {flags})` tuple that
`rest_dispatch` interprets.

**Decision**:

- New model `ComplianceToken`. It stores `token_hash` (SHA-256 of the
  secret), a `token_prefix` (the first 8 characters, for display), the
  owner, the realm, a name, `date_created`, `last_used`, `revoked_at`,
  and `revoked_by`. The secret is `zcmp_` followed by 40 URL-safe random
  characters. It is shown once, at creation.
- Authentication: HTTP Basic, with the owner's email as the username
  and the token as the password, which is the same shape as API keys.
  A token can never authenticate a regular endpoint, because it fails
  `has_api_key_format` (different length and prefix) and is not in
  `UserProfile.api_key`. This needs no change to the regular auth path.
  As a defense in depth, a test walks every URL pattern and asserts that
  a compliance token is refused (SC-006).
- A new `rest_dispatch` flag, `"allow_compliance_token"`, is set only on
  compliance routes. When that flag is present and the Basic password
  starts with `zcmp_`, `rest_dispatch` calls `validate_compliance_token`
  instead of `validate_api_key`. That function checks, on every request,
  that the hash matches, the token is not revoked, the owner is active,
  the owner's realm is active and matches the subdomain, the owner is
  still in `can_access_compliance_features_group`, and the feature is
  enabled (FR-035, which requires the effect to be immediate). The token
  is attached to `RequestNotes` so views and audit code can see it.
- The endpoints that create, list, and revoke tokens are themselves
  **refused** when called with a compliance token. A token cannot mint
  more tokens.
- **Listing and revocation by owners** (US6 scenario 4, FR-028): `GET
  /compliance/tokens` returns all of the realm's tokens to owners and
  operators. `DELETE /compliance/tokens/{id}` is allowed for the token's
  creator and for any owner. Zulip has no organization-wide "active
  sessions" page today, so this endpoint is that listing for compliance
  tokens.

**Usage audit** (FR-033):

- Each state-changing or data-access call made with a token (create
  export, request download URL, fetch bundle, delete, hold changes,
  destination and schedule changes) writes its usual compliance audit
  entry, with `extra_data.actor_token_id` and the owner as
  `acting_user`. It also bumps `last_used`.
- Read-only GETs made with a token increment
  `ComplianceTokenDailyUsage(token, date).request_count` with an atomic
  `F()` upsert. The audit trail endpoint returns these rows as
  `compliance_token_polling_summary` entries. Auditors can filter by
  `actor_type=token|user`. The summary is part of the trail and cannot
  be turned off.

---

## R10. Audit trail storage and API

**Decision**: Use `RealmAuditLog` (FR-031) with a new event-type range,
`11xx`, in `AuditLogEventType`. Numbers `1101`–`1199` are unused today;
the highest realm value is `1001`. The full list is in
[data-model.md](./data-model.md#auditlogeventtype-additions).

Conventions for these entries:

- `acting_user` is the operator, or the token owner.
- **`modified_user` is never set** for custodians. Custodian IDs go in
  `extra_data.custodian_ids`. This keeps entries out of every per-user
  view, including `custom_fetch_realm_audit_logs_for_user` (FR-008),
  and avoids `modified_user`'s `on_delete=CASCADE`.
- `extra_data` always contains `matter`, `scope`, and, for destination
  entries, the destination *without credentials*
  (`destination_summary`: type, host, bucket, path prefix). It also
  contains `acting_user_email_snapshot`, so the trail still reads
  correctly after a user is renamed or scrubbed.
- No `send_event` is sent for any compliance audit entry or model
  change. Compliance state is never pushed to clients.
- Entries are append-only. No compliance endpoint updates or deletes
  them (FR-032).

`GET /compliance/audit_log` returns these entries, plus
`REALM_PROPERTY_CHANGED` entries where `property ==
"can_access_compliance_features_group"`, plus the token polling
summaries. It is paginated by `anchor` and `num_entries`, and can be
filtered by `matter`, `event_types`, `actor_type`, and time range. The
same filters on `GET /compliance/audit_log/export` return a
downloadable JSON Lines file (FR-032, US7 scenario 2). Owners who are
not operators may call both endpoints (FR-003).

---

## R11. Feature flag and rollout

**Decision**: Add these server settings to `zproject/default_settings.py`
and document them in `zproject/prod_settings_template.py`:

| Setting | Default |
|---|---|
| `COMPLIANCE_FEATURES_ENABLED` | `False` |
| `COMPLIANCE_EXPORT_RETENTION_DAYS` | `30` |
| `COMPLIANCE_DOWNLOAD_LINK_SECONDS` | `900`. A startup check rejects values > 900 |
| `COMPLIANCE_DELIVERY_RETRY_HOURS` | `24` |
| `COMPLIANCE_DELIVERY_ALLOWED_PRIVATE_RANGES` | `[]` |

When the feature is off, every `/compliance/*` endpoint returns HTTP 400
with the new error code `COMPLIANCE_FEATURES_DISABLED`, and changing the
realm setting is rejected. `zerver/lib/legal_hold.py` and the
deletion-path guards **do not check the flag**, so existing holds keep
preserving content (FR-036, spec edge case). `/register` gains
`server_compliance_features_enabled`, so clients can show or hide the
settings control.

---

## R12. Error semantics for job lookup (FR-029)

**Decision**: There is one helper,
`access_compliance_export_by_id(user_or_token, export_id)`, in the
style of `access_stream_by_id`. It filters by `realm=requester.realm`
and `id=export_id`, and raises `ResourceNotFoundError(_("Compliance
export not found."))` (HTTP 404) when nothing matches. This is the same
response for "other realm" and "does not exist". The role check comes
first, so callers who are not operators get the same authorization error
on every endpoint. Holds, destinations, schedules, and tokens use
matching `access_*` helpers.

---

## R13. Frontend scope

**Decision**: The first release is API-first (spec assumption
"Interface"). The only web app change is one control in **Organization
settings → Organization permissions**: a "Who can use compliance
features" pill input that only owners can edit. It is shown only when
`server_compliance_features_enabled` is true, and is built with the
existing group-setting widget (`web/src/group_permission_settings.ts`).
It accepts direct users only, because system groups and named groups are
not allowed (R1). A help center article,
`starlight_help/src/content/docs/compliance-exports.mdx`, documents the
role, holds, exports, and API usage. Admin documentation goes in a new
`docs/production/compliance-exports.md`, covering settings, secrets,
Smokescreen allowlisting, and cron.

---

## R14. Performance target (SC-008: 5 custodians × 100k messages < 1h)

**Decision and evidence**: The existing realm export runs comfortably
above this rate. It uses ID-batched `make_raw` with
`MESSAGE_BATCH_SIZE`-sized partials and parallel usermessage
subprocesses. The compliance scope query is an indexed ID scan,
`zerver_message_realm_sender_recipient` /
`zerver_message_realm_recipient_id`, joined against a bounded recipient
set. The job runs in the high-latency queue, which servers can isolate
with `DEDICATED_DEFERRED_WORK_HIGH_LATENCY_QUEUE`. Normal traffic is
therefore not affected. Because a 100k-message seed is too slow for CI, SC-008 is
checked with a manual benchmark script, `tools/benchmark-compliance-export`,
whose result is reported in the PR (see quickstart.md).
