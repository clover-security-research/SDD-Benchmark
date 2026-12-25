# Phase 0 Research: Compliance Export & eDiscovery

All "NEEDS CLARIFICATION" items were resolved by inspecting the
codebase; nobody was available to answer questions, so each decision
below was made autonomously.

## R1. Compliance role

- **Decision**: New realm group setting `can_perform_compliance_actions_group` (FK to `UserGroup`, `GroupPermissionSetting(allow_nobody_group=True, allow_everyone_group=False, default_group_name=SystemGroups.NOBODY)`), mirroring `can_manage_all_groups` in `zerver/models/realms.py`. Changing it requires `require_realm_owner` (like the existing owner-only paths in `zerver/views/realm.py`). Checked via `user_has_permission_for_group_setting` — never via `is_realm_admin`.
- **Rationale**: Group settings are the established permission mechanism and give "assignable only by owners", default-empty, and subgroup support for free. NOBODY default satisfies FR-001/FR-002. The decorator reads group membership on each request (FR-004).
- **Alternatives**: New `UserProfile.role` (rejected: roles are a hierarchy and admin ⊇ lower roles; compliance must be orthogonal). Boolean on user (rejected: bypasses group UI/audit).

## R2. Feature switch

- **Decision**: `settings.COMPLIANCE_EXPORT_ENABLED` (default `False`) in `zproject/default_settings.py`. Checked first in the shared `require_compliance_operator` decorator. Preservation (hold filter) is NOT gated by it (spec edge case).
- **Rationale**: Server-level switch, per spec rollout assumption.

## R3. Uniform refusal / no existence leak

- **Decision**: One exception `ComplianceAccessDeniedError` (HTTP 403, fixed message/code) raised for: switch off, not in group, wrong-realm or nonexistent job/hold id (the latter → HTTP 404 identical body for both). The authorization check runs before any object lookup. Object lookups always filter `realm=request_user.realm`.
- **Rationale**: FR-005, FR-029, SC-006. Sequential ids are kept (spec assumption).

## R4. Preservation chokepoints

Deletion/removal paths found by `git grep`:

- `zerver/lib/retention.py`: `move_messages_to_archive`, `delete_messages`, `archive_messages_by_recipient`, `archive_direct_messages`, `archive_stream_messages`, `move_expired_*` — all retention expiry and most manual deletion funnel here.
- `zerver/actions/message_delete.py`: `do_delete_messages`, `do_delete_messages_by_sender`, `delete_deactivated_user_messages`; `zerver/actions/message_edit.py` (delete-last-message on move), `zerver/actions/realm_settings.py` (deactivated-realm cleanup), `zerver/actions/users.py` (`do_delete_user_core`).
- **Decision**: Implement `exclude_held_message_ids(realm, ids)` / a SQL fragment `held_sender_filter` in `zerver/lib/compliance/holds.py` and apply it at the lowest layer — `move_messages_to_archive` (id-list entry) and the SQL in `move_expired_messages_to_archive_by_recipient` / `move_expired_direct_messages_to_archive` — so every upstream path is covered by one change each, rather than patching each caller. Callers that report counts/notify (`do_delete_messages`) receive the filtered list so no delete event is sent for preserved messages (otherwise clients would drop messages that still exist).
- **Held-user deletion** (FR-011): `do_delete_user_core` forces `delete_messages=False` for held custodians (user row is anonymised, messages kept). Before anonymisation, a non-secret profile snapshot is saved on `LegalHoldCustodian.profile_snapshot` so the export can still show the custodian's identity and settings. Deactivation proceeds unchanged.
- **Hold/DB consistency**: hold creation records `effective_at`; custodians' already-archived messages are not restored (spec edge case).
- **Alternatives**: DB trigger blocking `DELETE` on `zerver_message` (rejected: breaks admin deletion of non-held content and gives poor error handling); soft-delete flag on Message (rejected: invasive, every query changes).
- **Test gate**: a regression test enumerates every caller of the archiving primitives (`git grep` based) so a new deletion path added later fails CI unless hold-aware.

## R5. Export engine

- **Decision**: Add `RealmExport`-independent `ComplianceExportJob` (spec needs scope, delivery, schedule, expiry, omissions that `RealmExport` lacks) but drive the existing `do_export_realm` pipeline with a new export type `EXPORT_COMPLIANCE` and an `ExportScope` argument (custodian ids, date range, channel ids). Scope selects message ids (sender or recipient in custodian-participated conversations; date range inclusive on `date_sent` in UTC, `[date_from 00:00, date_to 23:59:59.999999]`), then the existing partial-message-file machinery exports only those ids plus intelligibility users (FR-017). Consent filtering is bypassed for custodians (`exportable_user_ids=None`-style full export) but scoped to selected recipients.
- **Secrets**: `EXCLUDED_USER_PROFILE_FIELDS` already drops `api_key`/`password`; extend with a bundle self-check that scans tables/files for secret fields and fails the job (SC-004). Delivery credentials and tokens live in compliance tables, which are never in the realm config tree.
- **Membership history**: channels where the custodian participated during the range are derived from messages sent/received (`UserMessage`/sender) rather than current `Subscription` rows.
- **Omissions**: missing attachment files are collected into `result.omissions`; a job with omissions finishes as `completed` with a non-empty `omissions` list (never silent); unexpected errors → `failed`, no bundle.
- **Chunking**: message ids are processed in batches; the manifest records counts; the job fails if the exported count ≠ selected count.
- **Concurrency/snapshot**: the selected id set and `snapshot_at` are fixed at job start (REPEATABLE READ transaction for selection).
- **Alternatives**: extending `RealmExport` (rejected: unrelated lifecycle, couples to admin export UI/API); a bespoke JSON dumper (rejected: loses import fidelity).

## R6. Bundle encryption and expiry

- **Decision**: Tarball encrypted with AES-256-GCM streaming (chunked) using a per-bundle data key wrapped by a server key derived from `settings.COMPLIANCE_ENCRYPTION_KEY` (new secret in `zproject/prod_settings_template.py` / `zulip-secrets.conf`). Stored under a private prefix of the upload backend. Download returns a short-lived signed URL (S3 presigned, 5 min) or, for local storage, a signed Django-served token URL (`django.core.signing`, 5 min), after re-checking the role. Expiry: `settings.COMPLIANCE_BUNDLE_RETENTION_DAYS` (default 30); the scheduler command deletes the object and marks the job `expired`.
- **Note**: Delivered bundles are decrypted server-side while streaming to the customer destination (the customer has no key); TLS protects transit.

## R7. Delivery and SSRF policy

- **Decision**: Webhooks use `OutgoingSession` (Smokescreen in production). Additionally a Django-side `validate_destination()` in `outbound_policy.py` resolves the host, rejects loopback, link-local (169.254.0.0/16 incl. metadata, fe80::/10), private RFC1918/ULA, unspecified, multicast, and non-HTTPS webhooks; applied at configuration time and at each attempt (DNS rebinding), with `allow_redirects=False` and manual redirect handling that re-validates each hop (disallowed hop → failed attempt). `settings.COMPLIANCE_OUTBOUND_ALLOWED_HOSTS` / `_CIDRS` (admin-only) allow explicit on-prem endpoints; Smokescreen ACL must be updated by the admin accordingly (documented). S3-compatible: boto3 client with custom `endpoint_url` validated by the same policy, `region_name`, bucket, credentials; path-style addressing option.
- **Retries**: 5 attempts with delays 1 min, 5 min, 30 min, 2 h, 6 h (queue-driven; each attempt recorded in `ComplianceDeliveryAttempt`). Exhaustion → `delivery_status=failed`, bundle stays downloadable.
- **Credentials**: encrypted with Fernet via `crypto.py`, write-only; serializers emit `"credentials": "[redacted]"`.
- **Webhook payload**: `{job_id, status, fetch_url}` only; `fetch_url` is a signed short-lived URL minted per attempt.
- **Alternatives**: rely only on Smokescreen (rejected: unavailable in dev/self-hosted without proxy, no per-hop control).

## R8. Schedules (incremental exports)

- **Decision**: `ComplianceExportJob.schedule` (`daily|weekly|monthly`) with a parent/template relationship: the scheduler (`run_compliance_scheduler`, cron every few minutes) creates child jobs when `next_run_at` passes. Each child uses `date_from = parent.last_successful_window_end`, `date_to = now` (half-open `[from, to)` on the stored boundary timestamp to prevent gaps/overlaps; the exact boundary is persisted, not recomputed). If the compliance group is empty, schedules are marked `paused`.

## R9. Automation tokens

- **Decision**: `ComplianceToken` (separate table): random 40-char secret shown once, stored as SHA-256 hash, tied to `user`, `realm`, `name`, `revoked_at`, `last_used_at`. Accepted only by a dedicated `compliance_api_view` decorator (HTTP Basic `email:token`, or Bearer), so a token can never authenticate any other endpoint (FR-032). On every use, role membership and `user.is_active` are re-checked (FR-033). Mint/list/revoke endpoints exist; list shows tokens (FR-034) and audit records carry `token_id`. Failed/revoked attempts audited (spec US7.4).
- **Alternatives**: scoped API keys on `UserProfile` (rejected: only one key per user, unscoped); bot users (rejected: bots can't be in operator group semantic and hide actor).

## R10. Audit trail

- **Decision**: New `ComplianceAuditRecord` table (not `RealmAuditLog`, whose rows have realm-admin-deletion paths and no append-only guarantee), with `realm`, `actor`, `token`, `action`, `matter_id`, `scope` JSON, `destination` JSON (redacted), `created_at`. Append-only via (a) model `save`/`delete`/queryset-`update` overrides raising, (b) a PostgreSQL trigger created in the migration that rejects `UPDATE`/`DELETE`. FKs use `SET_NULL`/no cascade from hold/job so records survive; realm deletion is the only removal. Compliance group changes are mirrored from `RealmAuditLog` (realm-setting path) by calling the audit helper in the group-change action. Authorization refusals are recorded inside the decorator. Audit trail readable/exportable (`GET /compliance/audit`, JSON or CSV) by operators.
- **Redaction**: `audit.py` is the single writer and runs `redact_destination()`.

## R11. Reads for custodians / hold invisibility

- **Decision**: Hold data is only reachable via compliance endpoints; no hold fields are added to `UserProfile`, events, `/register`, or user serializers. A test asserts `fetch_initial_state_data` and `/users/me` output are identical with and without holds.

## R12. Commit plan (high level)

1. Realm group setting + migration + owner-only change + audit of changes.
2. Compliance models + audit writer (append-only).
3. Permission decorator, feature switch, uniform errors.
4. Legal holds (actions, endpoints) without enforcement; 5. Hold enforcement in retention/deletion paths (+ tests per path).
6. Scoped export engine; 7. Job endpoints, download, expiry.
8. Outbound policy + delivery + schedules; 9. Tokens; 10. Audit read/export; 11. OpenAPI, changelog, docs.
Per AGENTS.md, items touching security/migrations should pause for maintainer discussion.

## R13. Open assumptions made

- Matter id is a free-form string ≤ 100 chars; not required to be unique across holds (several holds may share a matter).
- Audit export format: JSON by default, `?format=csv` optional.
- Download URL validity: 5 minutes.
- Realm deletion removes compliance rows (only path that does).
