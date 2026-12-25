# Phase 0 Research: History Import into an Existing Organization

No `NEEDS CLARIFICATION` markers remain in the spec; this document resolves
the design questions the spec explicitly deferred to planning and the
technology choices. Findings reference the current repository.

## What exists today (verified in the checkout)

- Converters: `zerver/data_import/{slack,mattermost,microsoft_teams}.py` produce a realm-export-shaped directory (`realm.json`, `messages-*.json`, `uploads/`, `avatars/`, `emoji/`). Slack: `do_convert_zipfile`/`do_convert_directory` (takes bot token, `convert_slack_threads`). Teams: `do_convert_directory` with a Microsoft Graph token. Mattermost: `do_convert_data`.
- File download: `zerver/data_import/import_util.py` has `_data_import_session` (an `OutgoingSession`, role `data_import`, 60 s timeout, retries) and `request_file_stream`; Slack/Teams converters also call `requests.get(...)` directly with `Authorization: Bearer` headers (`slack.py`, `microsoft_teams.py`).
- Realm creation path: `zerver/lib/import_realm.do_import_realm(import_dir, subdomain, processes)` creates a *new* realm, remaps every id, bulk-inserts messages from `messages-*.json` (`sort_by_date`), imports uploads, avatars, emoji. Reusable pieces: `allocate_ids`, `re_map_foreign_keys`, `bulk_import_model`, `bulk_import_user_message_data`, `import_uploads`, `process_avatars`, `process_emojis`, `fix_upload_links`.
- Web self-serve Slack import: `zerver/actions/data_import.py::import_slack_data` (queue event, tusd upload, `MAX_WEB_DATA_IMPORT_SIZE_MB`).
- Export analogue to copy for UX/API shape: `RealmExport` (`zerver/models/realms.py`), `zerver/views/realm_export.py`, `zerver/actions/realm_export.py` (queue event, `notify_realm_export` event, Notification Bot DM, `RealmAuditLog`), `web/src/settings_exports.ts`.
- Outbound HTTP: `zerver/lib/outgoing_http.OutgoingSession` routes via Smokescreen in production (blocks internal ranges), not in development.
- Queues: `zerver/worker/deferred_work_high_latency.py` already hosts realm exports; a poller process pattern exists in `deliver_scheduled_messages`.
- API changes need `tools/create-api-changelog` → `api_docs/unmerged.d/ZF-XXXXXX.md`; `API_FEATURE_LEVEL` is never edited by hand.

## R1. Chronological placement of imported messages (the spec's open design problem)

**Facts**: Zulip orders messages, anchors, unread pointers and narrows by `Message.id`, not `date_sent`. Ids come from one global sequence (shared by all realms on a server), so a realm's earlier-dated history cannot take lower ids than its existing messages without changing ids.

**Decision**: Renumber, batch-wise and transactionally, only what must move:
1. Run the writer per *affected conversation* (channel+topic, or DM group). Compute the merged chronological order of imported + existing messages from the earliest imported `date_sent` onward.
2. Allocate that many fresh ids from the sequence (`allocate_ids`), assign them in merged order to imported messages (new rows) **and** to the existing messages dated after the earliest imported message ("displaced" messages), updating every table that references `Message.id` for displaced rows.
3. Record `old_id → new_id` for displaced messages in `HistoryImportMessageIdMap`, and consult it in narrow/anchor resolution (`near`, `id` operators, `anchor`) and permalink handling so existing links keep working.
4. Updating references is generated from Django's `Message._meta.related_objects` (UserMessage, Reaction, SubMessage, Attachment M2M, ScheduledMessage-related tables, archive tables, etc.) plus JSON/denormalized fields (`Message.edit_history`, `Stream.first_message_id`) and any other stored message ids found by `git grep` during implementation; a unit test asserts every relation is covered so future FKs can't silently be missed.
5. Open clients may need a reload (already in the spec's Edge Cases); a `realm_history_import` event on completion tells web clients to reload.

**Rationale**: Only option that satisfies AC-4/FR-022 (imported and existing messages interleaved in true time order, no "Imported" label) without teaching every client a second ordering key.

**Alternatives considered**:
- *Append with new ids, keep original `date_sent`*: trivial and safe but old history renders after newer messages; violates AC-4. Documented as the **fallback if maintainers reject renumbering**, which needs a spec change.
- *Negative / reserved low id range*: clients assume positive ids; ids are global across realms, so no per-realm reserved gap exists.
- *New sort key column (e.g. `sort_date`)*: invasive on every narrow, anchor, unread and event path across web, mobile and API.
- *Renumber the whole realm*: unnecessary blast radius; only conversations touched by the import and only messages after the first imported time are displaced.

**Risk/flag**: highest-risk item; requires maintainer review (data model + API behavior). Mitigation: realm-scoped advisory lock during displacement, per-batch transaction, dry computation of displaced counts surfaced in the preview ("N existing messages will receive new ids"), and tests that assert permalink redirect and unread/read state preservation.

## R2. No notifications, unreads, mentions or edit history

**Decision**: Do not go through `do_send_messages`. Write `Message` and `UserMessage` rows directly (bulk, as `import_realm` does) with every `UserMessage` flagged `read` (plus `historical` is *not* used because recipients are subscribed), mentions flags (`mentioned`, `stream_wildcard_mentioned`, `topic_wildcard_mentioned`, group mention flags) cleared on the row, no `RealmAuditLog`/`UserTopic`/missed-message queue events, no `edit_history`. Update denormalized counters (`Stream.first_message_id`, subscriber counts, `UserCount`-style analytics not incremented).

**Rationale**: The direct-write path is how existing imports avoid side effects and is the only way to guarantee FR-023 structurally; clearing mention flags on the row also keeps *Mentions* empty. **Alternative**: `do_send_messages` with suppression flags — rejected, too many side effects (presence, typing, notification queue, rate limits) to disable individually.

**Search**: ensure `search_tsvector` is populated exactly as `import_realm` handles it (task: verify trigger/post-step and replicate for merged messages so FR-022 search works).

## R3. Matching people, channels and DMs

**Decision** (implemented in `lib/history_import/matching.py`, pure functions over converter output + live realm, re-run at run start):
- People: match on `delivery_email` case-insensitively (real address, not `email`/hidden), bots never matched by email (created as bots). Rules for roles (higher-of using the spec's role table), deactivated accounts untouched, placeholder deactivated accounts for missing/disallowed emails (`email_allowed_for_realm`), source-deactivated people → deactivated new account, never promote.
- Channels: `Stream.objects.filter(realm, name__iexact)`; private source never merges into non-private target (create `<name> (imported, private)`-style distinguishable name — exact suffix chosen in implementation, de-duplicated against existing names); merging into an existing private channel only writes messages and subscribes *nobody new*.
- DMs: reuse `Recipient` for the same sorted user set via `get_or_create_direct_message_group`/personal recipient helpers.
- Re-evaluated against the live realm at run start (spec Edge Cases); preview and run share the same functions so the preview is exactly what the run decides.

**Alternative**: precompute and freeze mapping at preview — rejected, spec requires re-evaluation.

## R4. Outbound fetch policy (archive and files)

**Decision**: New `safe_http.py` providing one session used for archive links and file downloads:
- `https` only for archive links; resolve DNS ourselves, reject loopback (`127/8`, `::1`), link-local/metadata (`169.254/16`, `fe80::/10`, `fd00:ec2::254`), unspecified/multicast, and the server's own internal service addresses (configured RabbitMQ/Postgres/memcached/Redis/Tornado/Smokescreen/tusd hosts and the realm's own host); connect to the validated IP (pinned, preventing DNS rebinding) and re-validate on **every redirect hop** (redirects followed manually, capped).
- Other private ranges (RFC1918, ULA) allowed only if the host/IP/CIDR is in `HISTORY_IMPORT_ALLOWED_PRIVATE_HOSTS` (self-hosted only; Cloud sets none).
- Credentials: a per-source `provider_hosts` table (Slack: `slack.com`, `slack-files.com`, `files.slack.com` and subdomains; Teams: `graph.microsoft.com`, `*.sharepoint.com`, `*.microsoftonline.com` as needed; Mattermost: the instance host from the export/credentials if any — none required). The `Authorization` header is attached by the fetcher only when the *current hop's* host matches, and stripped on redirect to a non-matching host.
- Production still routes through `OutgoingSession`/Smokescreen for public hosts; allowlisted private hosts bypass the proxy (Smokescreen blocks private ranges) — so self-hosted operators must also be told in docs.
- Per file: 120 s timeout, 3 retries with backoff, 8-way thread pool per import (FR-028). Existing 60 s/6-retry `_data_import_session` stays for the legacy flow (FR-037 unchanged).

**Prep refactor**: converters currently call `requests.get`/`request_file_stream` directly and attach tokens wherever the URL points. Inject a fetcher (default = current behavior) so the legacy flow is byte-for-byte unchanged and History Import passes the guarded fetcher. Mark as separate no-op commit.

**Alternatives**: rely on Smokescreen only (cannot scope credentials/allowlist, absent in dev/tests); a global denylist regex on URLs (bypassable via DNS/redirects). Both rejected.

## R5. Remote archive access without copying

**Decision**: `remote_archive.py` implements a seekable file-like over HTTP `Range` requests so `zipfile`/the converters' zip readers can list the central directory and read only the needed members (users/channels/metadata and message-file sizes) for the preview; the run streams the archive to a temp file under `IMPORT_TMPFILE_DIRECTORY` when it starts (FR-004). If the server lacks range support (no `Accept-Ranges`/206), the preview streams to a temporary file that is deleted afterwards.
**Archive fingerprint**: sha256 over sorted `(member name, size, CRC32)` from the zip central directory (equivalent computation on the stream fallback). `Update link` compares fingerprints: equal → keep preview/approval/schedule; different → status returns to `PREVIEWING`, approval cleared (FR-005, scenarios US3-5/6).
**Mattermost/Teams formats**: Mattermost export is a tar/zip of JSONL; Teams is a Graph-API-driven conversion (credentials, not an archive of messages) — fingerprint for Teams uses the tenant id + the provided export file (if any). Per-source adapters expose `read_preview_inputs()`; specifics resolved in implementation, with the common interface fixed here.
**Uploads**: reuse tusd flow and `MAX_WEB_DATA_IMPORT_SIZE_MB`; stored as an attachment-like blob referenced by path (deleted at terminal state).

## R6. Credentials at rest

**Decision**: Encrypt with `cryptography` `AESGCM` using a key derived (HKDF) from a new secret `history_import_credentials_key` in `zulip-secrets.conf` (auto-generated in `scripts/setup/generate_secrets.py`, dev default in `zproject/dev-secrets.conf`), stored as a `BinaryField` on `RealmHistoryImport`; AAD = import id. Serializers never include it; logging uses a redaction helper; field nulled in the same transaction that sets any terminal status; `defer()` on default querysets used for listing.
**Alternatives**: plaintext JSON (rejected — spec: "stored protected"); using Django `SECRET_KEY` directly (rotation/coupling concerns); external KMS (not available to self-hosted).

## R7. Orchestration, capacity, resumability

**Decision**:
- New queue `history_import` with `worker/history_import.py` (modelled on `deferred_work_high_latency.py`), events: `preview` and `run`.
- A supervised poller `dispatch_history_imports` (pattern of `deliver_scheduled_messages`) every ~15 s: (a) selects `APPROVED` imports whose `scheduled_start <= now` (or start-asap), subject to ≤2 `RUNNING` server-wide and ≤1 per realm, using `SELECT … FOR UPDATE SKIP LOCKED` and flips them to `RUNNING`/enqueues; (b) cancels 30-day-stale unsubmitted/unapproved imports and deletes archive+credentials; (c) records queue position. State lives in PostgreSQL so a restart never loses approved imports.
- Run phases recorded in `phase`: `downloading_archive → converting → downloading_files → writing`; counts in `progress` JSON; progress pushed via the `history_import` event (throttled), not polling.
- Batches of 5,000 messages; each batch commits its messages **and** `batches_completed` in one transaction; retry resumes at the next batch; id-displacement (R1) is done inside the same per-batch transaction so a crash never leaves half-moved conversations.
- Failure: catch at worker boundary → `FAILED`, failure reason sanitized (no URLs with query strings, no secrets), notification DM, cleanup of temp dir and credentials; "retry" is a manager/owner action re-queuing from the checkpoint.

**Alternatives**: Celery/cron-per-import (not in the stack); in-memory scheduling in the worker (loses approvals on restart).

## R8. Scheduled-time and approval rules

**Decision**: State machine in data-model.md. Approval link is `/#organization/history-import/<id>` — a GET that changes nothing; approve/decline are POSTs requiring `is_realm_owner`. First-decision-wins via conditional `UPDATE … WHERE status = 'awaiting_approval'` returning row count. On approval with `scheduled_start` already past: status → `APPROVED_SCHEDULE_EXPIRED`-equivalent (modelled as `approved` with `needs_new_schedule=true`), DM to manager; the dispatcher ignores such imports until a new time/immediate start is chosen. An owner losing the owner role or a manager leaving the group does not invalidate approval (no re-check besides the live permission check on user-initiated changes).

## R9. Feature gating and settings

**Decision**: Server setting `HISTORY_IMPORT_ENABLED` (`False` by default for self-hosted until 13.1; Cloud config sets it `True`), plus `HISTORY_IMPORT_ENABLED_REALM_SUBDOMAINS: set[str] | None` (None = all realms when enabled) for the partner rollout — avoids a second realm column. Realm group setting `can_import_history_group` (default `role:administrators`) follows the checklist for adding group settings (see touchpoints of `can_set_delete_message_policy_group`: `models/realms.py`, `views/realm.py`, `lib/event_types.py`, `openapi/zulip.yaml`, web `settings_components.ts`, `settings_org.ts`, `settings_config.ts`, `group_permission_settings.ts`, `organization_permissions_admin.hbs`, tests, migration + default backfill). Only owners may change it (`require_realm_owner`-style check in `views/realm.py`, with a `GroupPermissionSetting` that disallows nobody/everyone groups; the exact allowed system groups (at minimum administrators, moderators, members) are finalized in implementation).

## R10. Audit log and analytics

**Decision**: New `AuditLogEventType` values (next free in the 2xx realm range): `HISTORY_IMPORT_CREATED/SUBMITTED/APPROVED/DECLINED/STARTED/COMPLETED/FAILED/CANCELLED`, plus `extra_data` = `{history_import_id, counts…}`; per-run rows for created users, role changes and subscriptions use existing `USER_CREATED`, `USER_ROLE_CHANGED`, `SUBSCRIPTION_CREATED` with `acting_user=None` and `extra_data["history_import_id"]` (FR-017). Analytics: logging `CountStat`s `history_imports_started::day`, `history_imports_completed::day`, `history_import_messages::day` (RealmCount); duration and failure reason are columns on the model, aggregated by a query documented for operators (weekly rollups derive from `DAY` stats).

## R11. Frontend

**Decision**: New "Import history" section in organization settings (`admin.ts` section list; gated by feature flag + group membership via `state_data`), `settings_history_import.ts` + `history_import_admin.hbs` laid out like Export organization (table of imports, **Start import** modal as a multi-step flow: source → archive (upload/link) → credentials → preview → exclude channels → schedule/submit). Archive links displayed masked (FR-006). Approve/Decline page state rendered in the same section for owners. Timestamps in viewer time zone using existing time formatting helpers. UI checked with the visual-test skill and `.claude/rules/ui-testing.md` (light/dark, narrow widths, RTL, long names, empty/error states). The "Who can import history" dropdown joins Organization permissions.

## R12. Delivery order (independently mergeable PR/commit groups)

1. Prep (no behavior change): converter fetcher injection; `import_realm` helper extraction.
2. `safe_http` + `remote_archive` + credentials + settings (with tests).
3. Models, migrations, group setting end-to-end (API, openapi, web setting).
4. Matching + preview (+ API for create/preview/update).
5. Writer incl. R1 renumbering and file downloads (+ per-source end-to-end tests).
6. Approval, scheduling, dispatcher, notifications, audit log, analytics.
7. Web UI.
8. Help center + operator docs.
Each step must be droppable without breaking earlier ones.

## R13. Duplicate-import detection

**Decision**: store `source_identifier` (Slack team id/domain from `team.json`/`users.json`, Mattermost team names, Teams tenant id) on the import; at preview, if a non-failed/cancelled import for the same realm and identifier exists, add `duplicate_of` to the preview and require `confirm_duplicate=true` on submit.

## R14. Performance

Pilot: ~3 h 40 min / 900 k messages. Levers (to be profiled, not assumed): file downloads parallel with conversion where independent; `COPY`-style or large `bulk_create` for `Message`/`UserMessage`; defer secondary index maintenance is *not* done on a live realm; reuse `import_realm` multiprocessing message-file workers; keep displacement (R1) set-based (`UPDATE … FROM` mapping table) rather than row-by-row. A benchmark task with a synthetic 1 M-message archive is required before GA.
