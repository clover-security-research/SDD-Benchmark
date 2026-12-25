# Research: Compliance Export & eDiscovery

**Feature**: `001-compliance-export-ediscovery` | **Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

This document resolves the technical unknowns for the plan. The spec has no `[NEEDS CLARIFICATION]` markers. The open items are the "Needs sign-off" and "Needs security review" entries in the spec's Assumptions. Each decision below records the choice made without a clarification round, so a reviewer can change it.

Code references are symbol names, not line numbers, following `AGENTS.md`.

## 1. Message deletion and archiving

**Finding**: Deletion does not remove rows directly. `zerver/actions/message_delete.py::do_delete_messages` calls `zerver/lib/retention.py::move_messages_to_archive`, which copies messages into `ArchivedMessage`, `ArchivedUserMessage`, and related tables inside an `ArchiveTransaction`. Retention-policy expiry goes through `run_archiving`, `move_expired_messages_to_archive_by_recipient`, and `move_expired_direct_messages_to_archive`. `clean_archived_data` later deletes old `ArchiveTransaction` rows, which cascades to the archived messages.

**Consequence**: The only data that can disappear is the archive copy, and only through `clean_archived_data`. Live rows are removed by the archive step, and the archive is what gets vacuumed. A hold therefore has to act at three points:

1. Live-row deletion or archiving for a held sender is skipped, or redirected to a preserving archive.
2. The vacuum step (`clean_archived_data`) does not remove archive transactions that contain a held custodian's messages.
3. Attachment cleanup (`zerver/lib/retention.py::delete_expired_attachments`, and the unclaimed-attachment step that `clean_archived_data` describes in its docstring) does not remove files referenced by preserved messages.

**Decision**: Keep the existing archive mechanism as the preservation store. Add a `LegalHoldPreservation` link from an `ArchiveTransaction` to the held custodian whose messages it contains. `clean_archived_data` skips transactions that still have a preservation link to a custodian with an active hold. When the last hold is released, the links no longer block vacuuming, so FR-014 holds: normal retention resumes from release.

**Rationale**: Reuses the restore-tested archive path and avoids a second copy of message data. It also keeps edit history, because `Message.edit_history` moves with the row.

**Alternatives considered**:
- *A separate preservation table that copies every held message.* Duplicates the archive, adds a second write path on every send, and needs its own restore logic. Rejected.
- *Skip deletion for held messages entirely.* Breaks FR-008: the end user's deletion must succeed visibly, and the held copy must still exist. Rejected.

**Open risk**: A user-initiated deletion of a held message currently archives it with `acting_user`. Confirm during implementation that the archive path is taken for every delete entry point, including the bulk `do_delete_messages_by_sender` used at account deactivation. The deactivation path must not drop held content (FR-015, edge case "deactivated custodian").

## 2. Retention-policy interaction

**Finding**: `zerver/lib/retention.py::get_realms_and_streams_for_archiving` and the `move_expired_*` functions select messages by age and channel, not by sender.

**Decision**: Add a sender filter to the retention selection. Held custodians' messages are archived with a `LegalHoldPreservation` link, not deleted. The selection stays unchanged for everyone else (FR-013).

**Rationale**: A preserved archive copy is needed anyway for the deletion path, so retention reuses it. This is a narrow change at the selection query. Performance note: the filter is `sender_id IN (active custodians)`. The custodian set is small, so the filter should be cheap, but this must be measured on a large fixture (see quickstart).

## 3. Export data path

**Finding**: The existing exports read live tables only. `zerver/lib/export.py::do_export_realm` and `do_export_user` use `Config` objects with `export_from_config`. Per-user export collects `UserMessage` rows through `fetch_usermessages` and `export_usermessages_batch`. Consent filtering is in `Config.limit_to_consenting_users` and `get_consented_user_ids`. Attachments come from `export_uploads_and_avatars`. The manifest and stats come from `do_write_stats_file_for_realm_export`.

**Consequences**:
- A compliance export must include conversations, not only custodian-authored messages (spec Assumptions, "Conversation scope"). The existing per-user export collects `UserMessage` rows for one user. That is the wrong unit, so a new conversation-based collector is needed.
- The export has to read archived (preserved) messages, not only live rows.
- Consent gating must be off for compliance exports (FR-019). `Config.limit_to_consenting_users` must not be set.

**Decision**: Add a new module `zerver/lib/compliance_export.py` that owns scope resolution and job execution. It reuses the existing serialization pieces:
- the `Config` / `export_from_config` machinery for table serialization, `sanity_check_output`, and `write_data_to_file`;
- `export_attachment_table`, `fetch_attachment_data`, and the upload-copy helpers, for attachments;
- `custom_fetch_realm_audit_logs_for_user` as a model for the custodian user-record config;
- `do_write_stats_file_for_realm_export` as a model for the manifest.

It does not extend `do_export_user` or `do_export_realm` with new flags. Those functions are large and consent-aware, and adding a third mode there would make both paths harder to reason about. The new module reuses their building blocks.

**Scope definition** (decision, flagged for Legal): A conversation is in scope if at least one in-scope custodian **authored** a message in it during the date range. Membership alone is not enough, because it would pull in every channel a custodian was subscribed to. For a DM group, the same rule applies. Messages from all participants in an in-scope conversation are included.

**Rationale**: Authored messages are the narrowest definition that still satisfies FR-017's "participated". It is auditable (the export can show which custodian authored what) and it avoids pulling in whole channels by subscription.

**Alternatives considered**:
- *Subscription or membership as "participated".* Overbroad, and it would make the scope hard to justify to a court. Rejected, but recorded as the main Legal question.
- *Realm-wide export filtered afterwards.* Too large for a custodian-scoped matter. Rejected.

**Round-trip (FR-021)**: The bundle is loaded with the existing import path (`zerver/lib/import_realm.py`). Verification is a round-trip test that loads a bundle into a clean realm and compares content. This is the same approach the existing export tests use.

**Chunking**: Message processing is batched by ID range, following `get_realm_message_ids_gently_from_database` and `batched`. Each chunk updates the job's progress row. This meets the "cannot finish in one pass" edge case.

## 4. Background processing

**Finding**: Background work uses `zerver/worker/*.py` with `@assign_queue` and `QueueProcessingWorker` (`zerver/worker/base.py`). Queues are registered in `zerver/lib/queue.py`. Realm export runs through `zerver/actions/realm_export.py::handle_realm_export_event`.

**Decision**: Add two queues, `compliance_export` for job execution (chunked) and `compliance_delivery` for delivery with retries, declared with `@assign_queue` (`zerver/lib/queue.py` must be checked for any additional registry entry; the lookup did not find a central list). Retries use the queue's deferred or retry mechanism, not a blocking sleep. Schedules are triggered by a periodic job in the same pattern as the existing scheduled work (`zerver/models/scheduled_jobs.py`). Confirm during implementation which trigger pattern fits best.

**Rationale**: Keeps export work out of request handlers and reuses the queue monitoring already in place.

## 5. Delivery: HTTPS webhook and S3-compatible bucket

**Finding**:
- Outbound HTTP goes through `zerver/lib/outgoing_http.py::OutgoingSession`, which routes requests through the Smokescreen proxy and enforces timeouts and retries.
- Smokescreen's default policy denies private and internal destinations. Its policy file is deployment configuration, not in this repository. The lookup found no in-repo Smokescreen ACL file.
- S3 access uses `boto3` (`zerver/lib/upload/s3.py`, `zerver/lib/export.py`). Custom endpoints and regions are supported by `boto3.client(..., endpoint_url=..., region_name=...)`.
- `cryptography` is a declared dependency in `pyproject.toml`, and `pyjwt` is too.

**Decisions**:
- **HTTPS-only webhooks** (FR-027): validate the scheme at save time and refuse non-HTTPS.
- **Private destinations** (FR-029, flagged *Needs security review*): enforce in two places. (a) Save-time validation resolves the host and rejects private, loopback, link-local, and unspecified addresses unless `COMPLIANCE_ALLOW_PRIVATE_DESTINATIONS` is true. (b) Delivery-time: outbound requests still go through Smokescreen, and the Smokescreen ACL must be updated for the setting to take effect. Save-time resolution alone is vulnerable to DNS rebinding, so the proxy policy is the enforcement point and the save-time check is a usability guard. **Open item**: the Smokescreen ACL lives outside this repository, so the deployment change must be documented and tested in the operations docs.
- **S3-compatible** (FR-026): `boto3` client with customer `endpoint_url`, `region_name`, and credentials. The same private-destination rule applies to `endpoint_url`.
- **Integrity** (FR-032): The job is reported as delivered only after the upload returns and a head-object check confirms the stored checksum matches the manifest's `sha256`. This is an application-level check, not reliance on the provider's response alone.

**Rationale**: Reuses the existing proxy-based outbound policy, which is already the codebase's SSRF control. Adds a server-level gate that is independent of realm roles, as FR-029 requires.

**Alternatives considered**:
- *Python-side IP filtering only.* Vulnerable to DNS rebinding and TOCTOU. Rejected as the sole control.
- *Allowing private destinations per realm.* Contradicts FR-029, which says the setting is server-level and independent of realm roles. Rejected.

## 6. Encryption at rest and credential storage

**Finding**:
- The codebase already uses `nacl.secret.SecretBox` in `zerver/lib/push_notifications.py`, backed by a configured key list in `zproject/computed_settings.py` (`push_registration_encryption_keys`).
- `cryptography` is available.
- `SECRET_KEY` is the Django key and must not be reused for encryption.

**Decisions**:
- **Destination credentials** (FR-028): encrypt with a dedicated server secret, `compliance_encryption_key`, read through `get_secret` and loaded like the other keys in `computed_settings.py`. Store as an opaque ciphertext. Show only a hint (last 4 characters) after save.
- **Bundles at rest** (FR-035): bundles can be large, and `SecretBox` is not streaming. Use chunked authenticated encryption from `cryptography` (AES-256-GCM, one nonce per chunk, with a per-job data key wrapped by the server key). The per-job key is stored wrapped, not in plaintext. This is a security-sensitive design. **Flagged for security review before implementation**, as the spec's Assumptions already require.

**Rationale**: `cryptography` is already a dependency, and chunked AEAD fits large bundles. Keeping the server key separate from `SECRET_KEY` limits blast radius.

**Alternatives considered**:
- *Rely on storage-provider encryption (SSE).* Does not protect against a leaked local storage path, and does not satisfy "encrypted at rest" for local-disk installs. Kept as defense in depth, not as the sole control.
- *`SecretBox` for the whole bundle.* Loads the whole bundle in memory, which fails at large sizes. Rejected.

## 7. Access control: compliance operator group

**Finding**: Realm permissions are group-valued settings. `zerver/models/groups.py::NamedUserGroup.GROUP_PERMISSION_SETTINGS` defines them, and `zerver/lib/user_groups.py::user_has_permission_for_group_setting` and `is_user_in_group` check them. Group membership changes go through the existing user-group API, which already enforces `can_manage_group`.

**Decision**:
- Add a realm group setting `can_use_compliance` (name decided in the data model). It points at a `NamedUserGroup` that is created empty at realm creation (FR-005, FR-001 "empty by default").
- Set `can_manage_group` for that group to the realm **Owners** system group. This makes "assignable only by realm owners" (FR-001) fall out of the existing permission model without new endpoints for membership.
- Compliance surfaces check `is_user_in_group(user, realm.can_use_compliance_group)` and the server setting `COMPLIANCE_ENABLED` (FR-002, FR-005).
- Realm owners and administrators get no implicit access (FR-004). The check does not look at the admin role.
- Refusal of settings, user, and channel changes (FR-003) is preserved because the compliance group grants no permission in those settings. The check is a deny-by-default group check, and tests must cover it.

**Rationale**: Reuses the group model and its membership API, and gives separation of duties by construction.

**Alternatives considered**:
- *A new `UserProfile` role flag.* Parallel to admin roles and inconsistent with group-based permissions. Rejected.
- *Reuse the `Administrators` system group.* Violates FR-004. Rejected.

## 8. Audit trail

**Finding**: `zerver/models/realm_audit_logs.py::RealmAuditLog` is the generic audit table, with `AuditLogEventType` integer enum values and a JSON `extra_data`. Realm export already writes audit records (`REALM_EXPORT_DELETED` in `zerver/actions/realm_export.py`).

**Decision**:
- Add new `AuditLogEventType` values for each FR-038 action. Store `matter`, `scope`, `destination_id` (never credentials), and `outcome` in `extra_data`.
- Append-only (FR-039) is enforced by the API surface: no compliance endpoint edits or deletes `RealmAuditLog` rows. Add a database-level guard only if the review asks for one.
- Audit export (FR-040) filters by matter and time window. Matter filtering uses a JSON key lookup. Add a composite index on `(realm_id, event_type, event_time)`, and measure the matter filter on a seeded fixture.
- Credential-attributed actions (FR-041) store both `credential_id` and `minted_by_id` in `extra_data`.
- The viewer-side filter for credential activity (User Story 6, scenario 4) is a query parameter. Records are never excluded.

**Rationale**: The spec lists "existing realm audit logging, extended" as a dependency. This keeps one audit table for the auditor.

**Alternatives considered**:
- *A separate compliance audit table.* Auditors would have to query two tables. Rejected, unless the index cost on `RealmAuditLog` proves prohibitive, which would be a new decision to raise.

## 9. Authentication for the automation credential

**Finding**: Zulip authenticates API requests in `zerver/decorator.py` (`authenticated_rest_api_view` and related). Per-user API keys exist on `UserProfile`.

**Decision**: Add a separate `ComplianceCredential` model with a hashed token. A new decorator resolves the credential and the endpoint must be in the compliance set, so credentials are refused everywhere else (FR-044). Revocation takes effect on the next request because status is read on every call (FR-043). Expiry is optional (FR-042). Every use writes an audit record attributed to the credential and the minting operator (FR-041).

**Rationale**: A credential must not be a general API key. Keeping it a distinct principal makes the "refused outside compliance" rule enforceable at one choke point.

## 10. Fetch links (webhook and operator download)

**Decision**: Generate a 256-bit random token. Store only its SHA-256 digest in `ComplianceDownloadLink`, bound to one job and, for operator links, to one recipient. Tokens are checked for expiry and revocation on each request. Operator download links last 15 minutes (FR-024). Webhook fetch links expire within a configurable window (default 7 days, flagged as a decision).

**Rationale**: A stored digest allows revocation and makes a leaked database row useless. A random token is not guessable, so it is not an access control by sequence alone (FR-006).

**Alternatives considered**: Signed stateless tokens (`pyjwt`). Cannot be revoked individually, and a single-job binding needs the same state anyway. Rejected.

## 11. Cross-realm and identifier safety (FR-006)

**Decision**: Every object lookup goes through a helper that filters by the requester's realm first and returns the same 404-style response for "other realm" and "does not exist". Job IDs may be sequential because the realm filter, not secrecy, is the control.

## 12. Schedules

**Decision**: A schedule stores `last_successful_run_at`. Each run creates a job with `date_from = last_successful_run_at` (or the schedule start) and `date_to = now` in UTC. The run is counted as successful only when the job completes and delivery, if configured, succeeds. Schedules stop when no active hold remains on their matter (FR-034). Pause, resume, and delete are state changes with audit records.

## 13. Feature flag and rollout

**Decision**: `COMPLIANCE_ENABLED` defaults to `False` in `zproject/default_settings.py`, following the existing `*_ENABLED` flags such as `BILLING_ENABLED`. Every surface checks it first, and when it is off it refuses without touching data (FR-005).

## Summary of decisions requiring review

| # | Decision | Why it needs review |
|---|----------|---------------------|
| D1 | Preservation via archive transactions plus `LegalHoldPreservation` | Changes deletion, retention, and vacuum behavior. Touches data-loss paths. |
| D2 | "Participated" = authored a message in the date range | Legal definition of scope. |
| D3 | Private destinations via Smokescreen ACL plus server setting | Security-sensitive SSRF control; ACL lives outside this repo. |
| D4 | Bundle encryption with chunked AEAD and a wrapped per-job key | Security-sensitive cryptography design. |
| D5 | Webhook fetch-link default window of 7 days | Not in the spec. Legal may want a different value. |
| D6 | Operator-facing surface is API-first; no admin UI in this plan | Product decision. The spec names capabilities, not a UI. |
