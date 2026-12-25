# Phase 0 Research: Compliance Export & eDiscovery

All decisions below were made without maintainer input (none available);
items marked **REVIEW** should be confirmed by maintainers before
implementation.

## R-1 Operator group representation
- **Decision**: New realm group setting `can_operate_compliance_group` on `Realm`, using the existing `GroupPermissionSetting` machinery in `zerver/models/realms.py` (`allow_nobody_group=True`, `allow_everyone_group=False`, default `Nobody`). System groups other than Nobody are rejected so role membership (owner/admin) can never confer access (FR-002). Only owners may change it (same `OrganizationOwnerRequiredError` pattern as in `zerver/views/realm.py`).
- **Rationale**: Zulip's convention for "who may do X" is a group setting; gives API, events and audit for free. Permission check uses `user_has_permission_for_group_setting`.
- **Alternatives**: a new `UserProfile.role` (touches every role check, makes the operator an admin-like role, contradicts FR-003); a boolean per user (no group semantics, no events).
- **Risk**: the existing validation may require `require_system_group` to restrict `allowed_system_groups`; if combining with arbitrary user groups is unsupported, add explicit validation in the realm update path.

## R-2 Feature kill switch
- **Decision**: `COMPLIANCE_EXPORT_ENABLED = False` in `zproject/default_settings.py`; the operator decorator raises the same "not found" error as an unknown route when disabled, and queue workers stop running jobs into a recorded `CANCELLED_FEATURE_DISABLED` state (edge case in spec). Not audited when disabled (no operations exist).
- **Alternatives**: realm-level flag (spec says server level).

## R-3 Preservation mechanism (holds)
- **Findings**: user/admin deletion, topic/channel deletion, retention expiry and `do_delete_user` all call `retention.move_messages_to_archive`, which copies rows to `ArchivedMessage` etc. under an `ArchiveTransaction`; `clean_archived_data` permanently deletes transactions older than `ARCHIVED_DATA_VACUUMING_DELAY_DAYS` unless `protect_from_deletion` is set. `ArchivedAttachment` is only deleted when no `ArchivedMessage` references it.
- **Decision**: Do not block deletion (that would be visible). Let archiving proceed as today and add `ArchiveTransaction.legal_hold_protected` (separate from the manual `protect_from_deletion` flag so release does not clobber manual protection). After each archive, mark transactions containing held messages; `clean_archived_data` filters on both flags. On hold creation, mark existing transactions containing custodians' archived messages; on release, recompute and clear flags for transactions with no remaining held messages.
- **"Held message"**: sent by a custodian, or having a `UserMessage`/`ArchivedUserMessage` row for a custodian, or a DM whose recipient set includes a custodian.
- **Account deletion**: `do_delete_user_core` overwrites the user's identity in place. For a held custodian, perform deactivation and message archiving as usual but record a `HeldUserDeletionRequest` and defer the identity overwrite until the last hold is released (a queue event then completes it). From the custodian's side the account is deactivated as today.
- **Edit history, reactions, attachments**: live on `Message.edit_history`, `Reaction`, `Attachment`; all are archived alongside the message, so they are covered.
- **Alternatives**: per-message `held` flag (write amplification, race-prone); refusing deletion (visible, violates FR-008).
- **Limit** (matches spec edge cases): content vacuumed before the hold is recorded cannot be restored.

## R-4 Realm isolation and job ids
- **Decision**: Every query is `realm=user.realm`. Jobs, schedules, tokens and holds expose a random UUID `public_id`; integer pks are never in the API. Lookup failure for missing or foreign ids raises one identical `ResourceNotFoundError`-style error with the same message and timing path (no existence-dependent branches).
- **Alternatives**: sequential ids with realm check only (enumeration risk, FR-026).

## R-5 Export serialization reuse
- **Findings**: `zerver.lib.export.do_export_realm` takes `exportable_user_ids` for consent filtering; `export_partial_message_files` writes message batches; archive tables are intentionally excluded from export (`NON_EXPORTED_TABLES`/`IGNORED_TABLES`); `export_realm_wrapper` records checksums.
- **Decision**: `compliance_export.py` first resolves in-scope message ids (custodian-sent or -received, optional `date_sent` range, optional channel ids; DMs included by default) from both `Message` and `ArchivedMessage` (the latter restricted to hold-protected transactions), then calls a new scope-aware hook in `export.py` that exports exactly those messages plus related reactions, edits, submessages, attachments (and attachment files) and the users, streams, subscriptions and settings relevant to custodians. Non-custodian participants get basic identity only (id, full name, delivery email omitted unless already visible, role, bot flag). Output is the standard realm export layout so it is importable into a clean instance (FR-017).
- **Consistency**: DB reading happens in one `REPEATABLE READ` read-only transaction, with `point_in_time` recorded in the manifest; attachment file copies occur afterwards and failures are recorded as omissions.
- **Alternatives**: extending `EXPORT_FULL_WITHOUT_CONSENT` (exports the whole realm; cannot scope); writing a second serializer (duplicates subtle logic).

## R-6 Job model
- **Decision**: new `ComplianceExportJob` rather than `RealmExport`. States: `queued, running, succeeded, partially_failed, failed, deleted, expired, cancelled`; separate `delivery_state`: `none, pending, delivered, retrying, failed`. Any recorded omission forces `partially_failed` (FR-016).
- **Rationale**: different scope/semantics; avoids showing jobs in the admin export panel.

## R-7 Secret stripping
- **Decision**: a single module-level policy in `compliance_export.py`: for user records an explicit allowlist for non-custodians and a denylist for custodians covering `password`, `api_key`, `zerver_pushdevicetoken`, `zerver_scheduledmessage` recipients' secrets, session/token tables, and any compliance-model columns. A test inspects every exported table against the model field list and fails on unclassified new fields (forces a decision on future migrations). A recursive scan of the bundle for known secret values backs this in tests (SC-008).

## R-8 Bundle manifest
- **Decision**: `manifest.json` includes scope, `point_in_time`, schema/export version, per-category counts, `omissions` list (type, id, reason), and per-file SHA-256 plus overall archive SHA-256 stored on the job. Written last, inside the archive.

## R-9 Encryption at rest
- **Decision**: chunked AES-256-GCM (`cryptography`), 1 MiB chunks, per-bundle random data key wrapped by a server key from `zulip-secrets.conf` (`compliance_bundle_key`); ciphertext is stored via the existing export backends (`upload_export_tarball` pattern in `zerver/lib/upload`). Download decrypts as a stream. S3 additionally sets SSE where supported.
- **Alternatives**: S3 SSE only (no local coverage); Fernet (not streaming).
- **REVIEW**: key management/rotation story.

## R-10 Destination safety (FR-022)
- **Decision**: `compliance_delivery.validate_destination`: webhook must be `https`; host resolved; refuse always-unsafe ranges (169.254.0.0/16 incl. cloud metadata, fe80::/10, `fd00:ec2::254`, 0.0.0.0/8, multicast, loopback); `COMPLIANCE_DELIVERY_ALLOW_PRIVATE_NETWORKS` (default True for S3, False for webhooks unless set) governs RFC1918/ULA. Validation runs at configuration time and again at delivery and, for S3, at connection time through a custom connection class so DNS rebinding cannot bypass it. Webhooks go through `OutgoingSession` (Smokescreen) with `allow_redirects=False`; S3 follows the `S3_SKIP_PROXY` precedent for on-prem reachability. Errors surface only a fixed category (`unreachable`, `rejected`, `timeout`, `tls`, `blocked_address`), never remote body or headers.
- **Alternatives**: rely only on Smokescreen (blocks on-prem S3 by design, absent in dev).

## R-11 Credentials
- **Decision**: `ComplianceDeliveryDestination.encrypted_credentials` (AES-GCM with `compliance_credentials_key`), write-only through the API; serializers have no credential field; audit `extra_data` is built from an allowlist (bucket, endpoint host, region, webhook host+path without query) so credentials cannot leak by accident. Logging uses the same redacted dict.

## R-12 Background execution, progress, retries
- **Decision**: jobs run in the `deferred_work_high_latency` queue (as `realm_export` does) with events `compliance_export` and `compliance_delivery`. Progress is stored in `ComplianceExportJob.progress` (phase, counts) updated per batch. Delivery retries use DB fields (`attempt_count`, `next_attempt_at`) with delays 1m, 5m, 30m, 2h, 12h; the `compliance_scheduler` management command (cron, every minute) enqueues due retries, due schedule runs and expired bundles. Webhooks are idempotent (carry job public id).
- **Alternatives**: RabbitMQ delayed messages (not used elsewhere in Zulip).

## R-13 Schedules without gaps/overlaps
- **Decision**: schedule row stores `last_cutoff`; a run, under `select_for_update`, sets `range_start = last_cutoff`, `range_end = floor(now)` (the same instant becomes the next `last_cutoff` in the same transaction). Range semantics `[start, end)` on `date_sent`. First run starts at the schedule's configured start. Intervals: daily, weekly. Schedules linked to a matter are cancelled inside the hold-release action.

## R-14 Web UI footprint **REVIEW**
- Spec is API-only. Adding a realm group setting may require an entry in the organization permissions settings UI so generic realm-setting tests pass. Plan: smallest possible addition (owner-only dropdown, shown only when the server feature is enabled); if maintainers prefer API-only, exclude it from the UI via the existing mechanism for such settings. Must be confirmed; no UX decisions are taken here.

## R-15 Compliance tokens
- **Decision**: `ComplianceToken` stores `sha256(token)`; token format `zct_<public_id>_<secret>` so it can never pass `has_api_key_format` and is rejected by every non-compliance endpoint. Accepted via `Authorization: Bearer`. Each request re-checks owner active, realm active, and group membership (FR-031). Token minting and group changes require a session or API-key-authenticated operator, not another token. Revocation by the owning operator or by any realm owner (revocation only grants no read access).
- **FR-032 interpretation**: Zulip has no admin-facing active-session listing; "listing" is satisfied by `GET /compliance/tokens` (operator view, marked, filterable) plus audit entries carrying `token_id`, filterable. Tokens are never excluded from any listing.

## R-16 Audit
- **Decision**: new `RealmAuditLog` event types in a new 1100 range (`COMPLIANCE_*`): hold placed/released, export created/delivered/delivery failed/job deleted/bundle expired, download link issued, group changed, token minted/revoked, access denied. `extra_data` carries `matter_id`, scope, destination (redacted), `token_id`. Denied attempts are written in their own committed transaction before raising. Status/list reads and `audit_log` reads are not audited. No view or action updates or deletes these rows; a test asserts the compliance model/actions never delete `RealmAuditLog` and that job/hold deletion leaves entries. Note `RealmAuditLog.acting_user` is `CASCADE`, but users are never row-deleted (they are anonymized), so entries survive.
- **REVIEW**: DB-level immutability (trigger) was rejected for now because realm deletion cascades.

## R-17 Download links
- **Decision**: `POST /compliance/exports/{id}/download` issues a Django `signing` token (default TTL 15 min, `COMPLIANCE_DOWNLOAD_LINK_TTL_SECONDS`) embedding job id and expiry; `GET /compliance/fetch/{token}` streams decrypted data. Issuance is audited; fetch is logged (no content). Webhook notice reuses the same mechanism; the operator can request a new link at any time.

## R-18 Limits
- **Decision**: settings `COMPLIANCE_MAX_CUSTODIANS=500`, `COMPLIANCE_MAX_CONCURRENT_JOBS_PER_REALM=2`, rate rule via `RATE_LIMITING_RULES` (`compliance_export_create`), `COMPLIANCE_MAX_BUNDLE_BYTES=20GiB`; clear `JsonableError`s.

## R-19 Docs and API versioning
- **Decision**: bump `API_FEATURE_LEVEL` (527) in `version.py`, add `api_docs/changelog.md` entry and per-endpoint **Changes** notes in `zerver/openapi/zulip.yaml` per `.claude/rules/api-changelog.md`; endpoints must be documented or `test_openapi` fails. Add `docs/production/compliance-export.md` (server operator) and a help center article.
