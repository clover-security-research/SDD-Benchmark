# Phase 0 Research: History Import

No `NEEDS CLARIFICATION` markers remain. Each decision below was made without live input and is recorded with its rationale. Findings come from reading the current code.

## R1. Merge engine versus reusing `do_import_realm`
- **Decision**: Reuse the converters to produce the standard export directory, then write a new merge engine (`zerver/lib/history_import/merge.py`) that inserts into the existing realm.
- **Rationale**: `do_import_realm` (`zerver/lib/import_realm.py`) creates the realm and remaps ids on the assumption that the target is empty. It has no name or email matching and no privacy rules. The converters already implement threads, reactions, emoji and pinned/starred state (FR-020, FR-023).
- **Alternatives**: Adding a "merge mode" to `do_import_realm` was rejected because it would risk FR-038 in a 2,800-line module. A converter-free direct source parser was rejected because it duplicates converter logic.

## R2. Credential storage
- **Decision**: Encrypt with PyNaCl `SecretBox`, using a key derived from `settings.SECRET_KEY` (the same primitive as `push_notifications.py`). Store the ciphertext in `HistoryImport.encrypted_credentials` and null it in every terminal transition, inside the same transaction as the status change.
- **Rationale**: This is an existing dependency and pattern, and the credentials are wiped on completion, failure, cancel or decline (FR-030).
- **Alternatives**: Plaintext JSON (rejected), a separate secrets store (not available in Zulip).
- **Note**: The existing Slack web import logs the token (`import_slack_data` logs `slack_access_token`). This feature must not copy that. Add a log-redaction test.

## R3. Outbound access and SSRF (FR-025, FR-027)
- **Decision**: A `safe_download` layer on top of `OutgoingSession`.
  - **Resolution**: Resolve each destination and refuse loopback, private, link-local, metadata and other reserved ranges.
  - **Redirects**: Follow redirects manually, applying the same checks at every hop.
  - **Smokescreen**: Smokescreen remains the default egress path, as with the existing `data_import` role.
  - **Self-hosted allowlist**: Operators allow named hosts or CIDRs through a new config option (`zulip.conf` `[history_import] allowed_private_hosts`, exposed as `HISTORY_IMPORT_ALLOWED_PRIVATE_NETWORKS`). Allowlisted destinations connect directly, because Smokescreen would refuse them.
  - **Zulip Cloud**: The allowlist is empty, so private destinations are refused.
- **Credential scoping**: Slack and Graph credentials are attached only when the (post-redirect) host is in the vendor host set. Credentials are dropped on any cross-host redirect. Teams file hosts are confirmed during implementation, including the SharePoint and OneDrive hosts Graph returns.
- **Rationale**: This matches the spec's "private network access is opt-in by operators" assumption and the existing proxy architecture.
- **Alternatives**: A direct connection for everyone (rejected: SSRF). Smokescreen only (rejected: breaks internal file stores).

## R4. Reading an archive's table of contents without copying (FR-004)
- **Decision**: Use HTTP `Range` requests through the guarded downloader.
  - **Zip (Slack, Teams exports)**: Read the end-of-central-directory record and the central directory, then fetch only small metadata members (`users.json`, `channels.json`, `mpims.json`/`dms.json`, `groups.json`). Estimate message counts from the entry sizes and sampled compressed ratios.
  - **Mattermost (`.tar.gz` with a `.jsonl`)**: Tar has no index, so stream the start of the file until the first post line. Users and channels come first, and the message count is estimated from the compressed size.
  - **Servers without `Range` support**: Fail setup with a clear message. This is an accepted limitation, to be confirmed with the design partners.
- **Archive identity (FR-012)**: A fingerprint of total size, entry list, central-directory hash and metadata-file hashes (for tar, size plus the hash of the leading metadata section). It is stored at preview time and compared when a link is replaced.
- **Rationale**: This is the only way to satisfy the 10-minute and 100 GB goal without copying. At run time the archive is fetched in full.

## R5. Preview and conversion cost
- **Decision**: The preview does not run the full converters. It uses lightweight readers (R4) plus the same email, role and channel-matching modules used at run time (`people.py`, `channels.py`), so the preview and the run cannot disagree.
- **Rationale**: Full conversion downloads files and takes hours.

## R6. Idempotent, resumable run (FR-028, SC-009)
- **Decision**:
  - **Checkpointing**: Messages are inserted in 5,000-message batches, each in one transaction that also advances `HistoryImport.progress` (phase, batch index, counts).
  - **Dedup**: Each imported message is keyed by a deterministic source id kept in an `ImportedSourceId` mapping, written in the same transaction as the message. A redelivered event skips batches below the checkpoint. This map also guards accounts, channels and files.
  - **Queueing**: The worker takes a per-realm Postgres advisory lock, which gives one import per realm. The server limit of two comes from a `Semaphore`-like count of `running` rows checked in the worker, with excess events requeued.
- **Rationale**: This follows the orphan-cleanup lesson in `import_slack_data`. A crash after commit but before ack must not duplicate data.
- **Alternatives**: A single huge transaction (rejected: memory and lock time). Deleting and redoing the partial work (rejected: it would remove content live users may have replied to).
- **Open point**: Where `ImportedSourceId` is stored. The plan uses a table keyed by `(history_import, kind, source_id) -> object id`. See `data-model.md`.

## R7. No notifications, no mention entries, original timestamps (FR-022)
- **Decision**: Insert `Message` rows directly, as import code does. Set `date_sent` from the source. Create `UserMessage` rows with the `read` flag set and no `mentioned`, `wildcard_mentioned` or `group_mentioned` flags. Do not call `do_send_messages`, so no event, email, push or edit history is produced.
- **Rendering**: Render content using realm context after users and groups exist. Ordering among existing messages follows `date_sent`.
- **Sidebar caches**: Any denormalized data (channel `first_message_id`, `last_message_id`, recent-topic caches) must be repaired after each batch. The exact list is checked against `import_realm.py` and `do_send_messages`.
- **Rationale**: This is the only way to guarantee silence, and it matches the existing bulk-import pattern. A new test asserts that zero `ScheduledEmail`, queue events or `UserMessage` flags are produced.

## R8. Person matching, roles and deactivated accounts (FR-014..017)
- **Decision**:
  - **Matching**: Match on `delivery_email` case-insensitively against the real email address. Ambiguous or missing emails always produce a deactivated placeholder (`is_mirror_dummy`-style), and are never guessed.
  - **Role elevation**: The elevation is the higher of the current and the mapped role. Elevations are listed in the preview (FR-008) and recorded in `HistoryImport.preview` at approval.
  - **Owner grants**: At run time the engine re-derives the elevation list and applies a grant of owner only if it is in the approved set. This protects against a changed archive or a role change between approval and run.
  - **Deactivated accounts**: Deactivated Zulip accounts are never touched.
- **Rationale**: Source emails are unverified, so an unreviewed owner grant would be privilege escalation. This follows the spec's G4 and role-elevation assumptions.

## R9. Channel merge rules (FR-018, 019)
- **Decision**: Match on `Stream.name__iexact` for the realm.
  - A private source channel with a more visible match is excluded by default and flagged.
  - A private match absorbs messages but receives no new subscribers.
  - Merged channels keep all their settings.
  - Unmatched channels are created with the existing `create_stream_if_needed` path, with `acting_user=None`, so the history-import acting context is recorded.
- Two source channels that match one Zulip channel both merge, and each merge is shown in the preview.

## R10. Approval, links and notifications (FR-010, 013, 029)
- **Decision**:
  - **Approval DM**: Notification Bot DMs are sent via `internal_send_private_message`. The Approve/Decline link points to `/#organization/history-import/<id>`, a settings route that shows the summary and two buttons. The buttons call the approve and decline endpoints with the session and CSRF token, so a link alone cannot approve.
  - **Authorization**: Owner status is checked in the endpoint.
  - **Owners**: If no owner can approve, the import stays awaiting approval.
- **Rationale**: This works on mobile through the browser and avoids tokenized one-click links.

## R11. Scheduling (FR-011)
- **Decision**: Store `scheduled_start`. A management command `start_due_history_imports`, run once a minute from the existing cron and supervisor mechanism, enqueues due `approved` imports. A scheduled time in the past or earlier than the approval time starts the import as soon as it is approved.
- **Rationale**: This matches `deliver_scheduled_messages`-style processing. A missed run only delays the start.
- **Alternatives**: RabbitMQ delayed messages (not used elsewhere), or Celery (not used).

## R12. Feature flags (FR-035)
- **Decision**: A server setting `HISTORY_IMPORT_ENABLED` in `zproject`, with a default that depends on the Zulip Cloud flag and `ZULIP_VERSION` (off for self-hosted until 13.1). A per-organization flag for early rollout is a boolean on `Realm`, implemented as a column, because Zulip has no generic feature-flag framework. It is only consulted when `CORPORATE_ENABLED` is true.
- **Risk**: A further column is another migration. It can be folded into the same migration as `can_import_history_group`.

## R13. Group setting default and permissions (FR-034)
- **Decision**: Add `can_import_history_group` using the group-permission pattern from `can_summarize_topics_group` (commit `4ca28bb850`).
  - **Default**: The system group `role:administrators`.
  - **Setting restriction**: Owner-only to change, via `allow_nobody_group=False` and `require_system_group=False`. This is confirmed against `GroupPermissionSetting` options.
  - **Owner access**: Owners always have access, through an explicit `is_realm_owner or has_permission(...)` helper, since owners are not necessarily in the group.
  - **Touchpoints**: The full list is in the plan's source tree.

## R14. Frontend
- **Decision**: A new panel in Organization settings, using the layout of the Export organization page: list of imports plus a creation form. The preview, progress and approval views live on the same panel. Follow `.claude/rules/frontend.md` and `ui-testing.md`.
- **Open items (design choices recorded)**:
  - Progress is polled while the panel is open, with realm events for status changes. Polling is simplest and matches the export page.
  - Archive upload uses the existing upload endpoint with the server upload cap (FR-003).

## R15. Migration and API compatibility
- **Decision**: The migration is additive (nullable or defaulted columns, a new table) and is safe to deploy in advance of the code. `API_FEATURE_LEVEL` is bumped once (526 → 527) in the commit that introduces the first documented API change. The group setting and the endpoints use the same level if they land in one PR, otherwise one bump per commit.
- **Per AGENTS.md**: Migrations and API design should get maintainer discussion before merge.

## R16. Out of scope
Dry run, ongoing sync, rollback, Rocket.Chat merging and changes to the new-organization import (FR-038).
