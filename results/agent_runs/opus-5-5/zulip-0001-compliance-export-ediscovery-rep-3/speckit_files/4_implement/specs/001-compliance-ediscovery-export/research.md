# Phase 0 Research: Compliance Export & eDiscovery

Nobody was available to answer questions, so every open point is resolved below as a
recorded decision. Code references use symbol names; they were verified against the
checkout at `3ed5a54415`.

---

## R1. Shape of the compliance permission (FR-001, FR-002, FR-004)

- **Decision**: Add a realm group-permission setting `can_manage_compliance_group` to
  `Realm.REALM_PERMISSION_GROUP_SETTINGS`. Its configuration is
  `GroupPermissionSetting(allow_nobody_group=True, allow_everyone_group=False,
  default_group_name=SystemGroups.NOBODY)`. It also uses a new flag,
  `allow_only_direct_user_members=True`. With that flag, the only valid values are
  `role:nobody` or an anonymous group containing direct user members and **no
  subgroups**. That rules out named user groups and role system groups.
  `update_realm` changes to this setting are owner-only. The guard is added next to
  the existing `can_manage_billing_group` check in `zerver/views/realm.py`, which
  raises `OrganizationOwnerRequiredError`.
- **Rationale**:
  - Owners control anonymous-group membership only through `update_realm`, which
    satisfies FR-002.
  - A named group could be changed by anyone with `can_manage_group` or
    `can_add_members_group` on it.
  - Including `role:owners` or `role:administrators` would grant compliance access
    implicitly and change it with role changes, which breaks FR-004.
  - Defaulting to `role:nobody` and backfilling with the standard three-migration
    pattern (add nullable FK, `RunPython` backfill, make non-null) satisfies FR-001
    for new and existing realms.
- **Alternatives considered**:
  - A new `UserProfile.role`. Roles are a single linear hierarchy, and compliance
    must be orthogonal to it.
  - A boolean field on `UserProfile`. That would duplicate the group-setting
    infrastructure and audit trail.
  - A plain group setting without the restriction. That violates FR-002.

## R2. Who can see the compliance permission value (FR-012 spirit, separation of duties)

- **Decision**: The setting's value is sent in `/register` (`realm_can_manage_compliance_group`)
  and in `realm`/`update_dict` events **only to organization owners**. Everyone else
  gets no key. A compliance operator learns their own capability from a
  `can_manage_compliance: true` field in the response of
  `GET /compliance/capabilities`.
- **Rationale**: Knowing who the compliance operators are is not the same as knowing
  about a hold, but it is sensitive in a regulated organization. Owners need the
  value to manage it.
- **Alternatives considered**: Sending the value to everyone like other group
  settings. Rejected for confidentiality. The cost is an owner-only branch in
  `fetch_initial_state_data` and `send_event_on_commit`, which has precedent in
  admin-only fields.

## R3. Hold preservation mechanism (FR-008–FR-010, FR-013)

- **Decision**: Every deletion path already archives through
  `zerver/lib/retention.py:move_messages_to_archive` or the retention-policy
  archivers. Content is permanently removed only by `clean_archived_data()` (after
  `ARCHIVED_DATA_VACUUMING_DELAY_DAYS`) and `delete_old_unclaimed_attachments`.
  The changes:
  1. Add `ArchiveTransaction.LEGAL_HOLD = 3` and a nullable
     `preserved_from_type` column.
  2. Add `rehome_held_archived_messages(realm)` in `zerver/lib/legal_holds.py`. It
     finds `ArchivedMessage` rows in non-protected transactions that are covered by
     an active hold. It moves them, by updating `archive_transaction_id` in batches,
     into a per-source protected `LEGAL_HOLD` transaction. That transaction copies
     the source `timestamp` (deletion time) and records `preserved_from_type`
     (`MANUAL` = deleted, `RETENTION_POLICY_BASED` = retention). Child rows
     (`ArchivedUserMessage`, `ArchivedReaction`, `ArchivedSubMessage`,
     `ArchivedAttachment` m2m) hang off `ArchivedMessage`, so they move with it.
  3. Call it at hold creation (covers content deleted within the last 30 days) and
     at the start of `clean_archived_data()` for every realm with active holds.
  4. On release, `unprotect_released_archived_messages(realm)` moves rows no longer
     covered into a non-protected transaction that keeps the original timestamp and
     type. The next vacuum then treats them under normal rules (spec US2 scenario 5).
- **"Covered" predicate**: `ArchivedMessage` with `sender_id ∈ C`, **or**
  `is_channel_message=False` and an `ArchivedUserMessage` exists for some user in
  `C`. Here `C` is the set of custodians in active holds of that realm. The sender
  always has a UserMessage row, so the second clause covers 1:1 and group DMs where
  the custodian participates.
- **Rationale**:
  - User-facing deletion stays exactly as it is (FR-009).
  - Unheld rows in mixed transactions keep their normal window (FR-013).
  - No change to the message send or delete hot paths.
- **Alternatives considered**:
  - Blocking deletion. That reveals the hold (FR-012) and breaks FR-009.
  - Copying held messages into a new shadow table at delete time. That duplicates
    the schema and adds a race with vacuuming.
  - Protecting whole transactions. That violates FR-013.

## R4. Retention-policy expiry under hold (FR-010, US2 scenario 3)

- **Decision**: Retention-policy *archiving* runs as today. Held messages leave user
  views at their retention date, and they are not *permanently removed*, because
  vacuuming is hold-aware (R3).
- **Rationale**: Skipping retention archiving would leave held custodians' messages
  visible past the realm's retention window. Any member could notice that, which
  reveals the hold (FR-012) and changes user-visible behavior. The spec's
  requirement is "not permanently removed", and R3 satisfies it.
- **Alternatives considered**: Excluding held senders from `archive_messages`.
  Rejected because it leaks the hold.

## R5. Attachments, reactions, edits, and moves under hold

- **Attachments**: `ArchivedAttachment` rows survive while they reference a held
  `ArchivedMessage`. `remove_attachment` (the "Uploaded files" delete in
  `zerver/lib/attachments.py`) deletes storage immediately. For an attachment owned
  by a custodian, or referenced by covered messages, the change is:
  - Create a `CompliancePreservedFile` row holding the attachment metadata.
  - Delete the `Attachment` and `ImageAttachment` rows (the user-visible effect is
    unchanged).
  - Do **not** delete the stored file.
  - `do_delete_old_unclaimed_attachments` and `run_compliance_tasks` delete the file
    once no active hold covers it.
- **Edits and moves**: These are already preserved in `edit_history`
  (`prev_content`, `prev_stream`, `prev_topic`). No change is needed.
- **Reactions**: Reactions on deleted messages are preserved through
  `ArchivedReaction`. A user *removing* a reaction on a live message is not
  preserved. That is undoing an expression, not deleting content, and keeping a
  removal history would need a new table on a hot path. This limit is documented in
  the help center.
- **Alternatives considered**: Blocking attachment deletion for custodians. Rejected
  because it reveals the hold.

## R6. Account deletion and realm-level destruction (FR-011, edge cases)

- **Decision**: `do_delete_user` and `do_delete_user_preserving_messages` raise
  `JsonableError` while the user is a custodian in an active hold. The check runs
  at the action layer, so both callers, the `delete_user` management command and the
  `corporate/views/support.py` delete action, honor it.
  - Operators see the message "This account cannot be deleted because it is subject
    to a compliance hold."
  - Non-compliance users see the same text without the matter id.
  - The custodian cannot delete their own account. Zulip has no self-delete path;
    deactivation remains allowed.
  - `do_delete_realm`, `do_scrub_realm`, and the `delete_realm` / `scrub_realm`
    management commands log a warning and print the active hold count. They are not
    blocked (server-level operations are out of scope).

## R7. Scoped export engine and importability (FR-014–FR-020, FR-024)

- **Decision**: Add an internal `RealmExport.EXPORT_COMPLIANCE = 4` constant. It is
  deliberately absent from `RealmExport.EXPORT_TYPES`, so `/export/realm` cannot
  request it. `do_export_realm` gets an optional `compliance_scope` argument:
  `custodian_ids`, `participant_ids`, `message_ids`, `archived_message_ids`.
  In compliance mode:
  - **Users**: export `UserProfile` rows for custodians (full non-secret profile,
    custom profile values, subscriptions and their `RealmAuditLog` subscription
    history, settings) and for `participant_ids` only. Participants are rendered as
    mirror dummies with name, email, and id, reusing the consent-export dummying in
    `custom_fetch_user_profile`.
  - **Messages**: `message_ids` from `zerver_message`, plus `archived_message_ids`
    read from `zerver_archivedmessage` and written into the same
    `messages-*.json` partials (same `AbstractMessage` schema). `UserMessage` rows
    are limited to exported users. Reactions, submessages, and attachments use the
    archived counterparts for archived ids.
  - **Channels**: only channels referenced by exported messages or by custodian
    subscriptions. Realm FKs to non-exported channels are nulled.
  - **Uploads**: attachments referenced by exported messages, plus
    `CompliancePreservedFile`s. Avatars are limited to exported users. Realm emoji
    and icons are included because they are not personal content.
  - **Secrets**: unchanged handling. `api_key` and `password` are already removed
    (comment above `custom_fetch_user_profile`). OTP, two-factor, and
    `social_auth_*` tables are in `NON_EXPORTED_TABLES`. Every new `zerver_compliance*`
    table is added to `NON_EXPORTED_TABLES`, so `sanity_check_output` and the
    all-tables assertion enforce the exclusion.
- **Rationale**: The output is a standard export directory, so `manage.py import`
  works unchanged (FR-019, SC-010). The existing secret exclusions and table
  classification assertions give defense in depth for FR-018.
- **Alternatives considered**:
  - A bespoke JSON or EML format. It would not be importable.
  - Reusing `EXPORT_FULL_WITHOUT_CONSENT` and filtering afterwards. That exports far
    more than scope (FR-024) and is slow.

## R8. In-scope conversation definition (spec Assumptions "Export context")

- **Decision**: For custodians `C`, inclusive UTC range `[start, end]`, channel set
  `S` (or all channels), and `include_dms`:
  - **DMs**: every live and archived message whose recipient is a 1:1 or group-DM
    conversation in which some `c ∈ C` has a UserMessage, with
    `date_sent ∈ range`. Both sides are included.
  - **Channel topics**: the `(recipient, topic)` pairs where some `c ∈ C` sent a
    message in range in a channel in `S`. All messages of those topics in range are
    exported.
  - "Channel the custodian never accessed" gives zero items for that channel, and the
    manifest notes it. Live message ids are computed with `Message.objects` filters
    and gathered with `get_id_list_gently_from_database`.
  - **Incremental schedule runs**: messages with `date_sent > cutoff` **or**
    `last_edit_time > cutoff` within scope, plus archived rows with
    `ArchiveTransaction.timestamp > cutoff`.
- **Rationale**: This matches the spec assumptions exactly. Using topics keeps
  reviewer context bounded.

## R9. Background execution, progress, and cancellation (FR-022)

- **Decision**: `do_create_compliance_export` creates a `ComplianceExportJob`
  (`queued`) and enqueues `{"type": "compliance_export", "job_id": …}` on
  `deferred_work_high_latency` with `queue_event_on_commit`, following the realm
  export pattern. The worker runs export phases (scope → users → messages in batches
  → uploads → tarball → store). Progress (`phase`, `done`, `total`) is written to the
  job row after each phase and batch. Between phases the worker re-checks
  `compliance_features_enabled(realm)` and the job's `cancel_requested` flag. If
  either says stop, it marks the job `cancelled` and cleans the temp dir.
- **Alternatives considered**: A Celery-like scheduler. Zulip does not use one.

## R10. Private bundle storage and encryption at rest (FR-034, FR-036)

- **Decision**: Add upload-backend methods `store_compliance_bundle`,
  `delete_compliance_bundle`, and `get_compliance_bundle_download`.
  - **S3**: store in `S3_COMPLIANCE_EXPORT_BUCKET`, falling back to the **private**
    `S3_AUTH_UPLOADS_BUCKET`. Never use the public avatar bucket, which the existing
    realm export falls back to. Pass `ExtraArgs={"ServerSideEncryption": …}`
    (default `AES256`; `aws:kms` with `COMPLIANCE_EXPORT_S3_KMS_KEY_ID` if set).
    Download redirects to a presigned GET that expires in 60 seconds.
  - **Local**: store under `LOCAL_FILES_DIR/compliance_exports/<realm_id>/<random>/`
    with mode 0600, and serve via `X-Accel-Redirect` to
    `/internal/local/uploads/compliance_exports/...` (the same internal location
    `serve_local` uses). No `Attachment` row ever matches that path, so
    `/user_uploads` cannot serve it.
  - **Encryption on local storage**: delegated to the volume. Production docs state
    that local-storage deployments using compliance features must keep
    `LOCAL_UPLOADS_DIR` on an encrypted filesystem.
- **Rationale**: SSE keeps presigned-URL delivery and S3-compatible delivery
  streaming-friendly. Application-level encryption of multi-GB tarballs would force
  every download to stream through Django.
- **Deviation note**: FR-036 "encrypted at rest" is met by SSE on S3 and by
  documentation on local storage. This is an explicit, reviewable trade-off (G6).

## R11. Download links (FR-034, US5)

- **Decision**: `POST /compliance/exports/{id}/download_url` returns
  `/compliance/exports/bundle/<token>`. The token is
  `TimestampSigner(salt="compliance_bundle").sign_object({"job": id, "realm": realm_id, "nonce": job.download_nonce})`.
  - The unauthenticated GET view verifies `max_age=COMPLIANCE_DOWNLOAD_LINK_SECONDS`
    (900). It then re-loads the job with a realm filter and requires
    `state == succeeded`, bundle present, and a matching nonce.
  - Deleting or expiring a job clears the bundle and rotates `download_nonce`.
  - An audit entry `BUNDLE_DOWNLOAD_LINK_ISSUED` is written when the link is issued.
- **Rationale**: This follows the `generate_unauthed_file_access_url` pattern, which
  allows hand-off to tools that cannot send auth headers. The nonce makes deletion
  revoke outstanding links immediately.

## R12. Outbound delivery protections (FR-028, SC-008)

- **Decision**: All webhook POSTs use `OutgoingSession(role="compliance_delivery", timeout=…)`,
  which is proxied through Smokescreen in production. S3-compatible uploads create a
  boto3 client with `botocore.config.Config(proxies={"http": proxy, "https": proxy})`
  using the same `[http_proxy]` config. That client never inherits `S3_SKIP_PROXY`.
  - The **server-admin allowlist** is Smokescreen's existing `[http_proxy]`
    `allow_addresses` / `allow_ranges` in `/etc/zulip/zulip.conf`.
  - If no proxy is configured (`[http_proxy] host = ""`), delivery is refused with
    "Outbound delivery requires the outgoing proxy" unless the server admin sets
    `COMPLIANCE_DELIVERY_ALLOW_UNPROXIED = True`. The development and test settings
    set it to `True`.
  - **Application-level pre-checks** (defense in depth, testable in dev):
    - Webhook URLs must be `https`.
    - The host must not be an IP literal in loopback, private, link-local,
      multicast, or reserved ranges, or `169.254.169.254` / `fd00:ec2::254`, unless
      the address is in `COMPLIANCE_DELIVERY_ALLOWED_ADDRESSES`.
    - Redirects are disabled for webhook POSTs (`allow_redirects=False`; a 3xx counts
      as a failed attempt).
- **Rationale**: This reuses the same SSRF control as outgoing webhooks and
  Camo. Smokescreen resolves DNS itself, which defeats rebinding.
- **Trade-off**: Smokescreen's allowlist is global, so allowlisting an on-prem MinIO
  makes it reachable by outgoing-webhook bots too. This is documented for server
  admins.

## R13. Delivery credentials (FR-029)

- **Decision**: `ComplianceDeliveryDestination.encrypted_credentials` (binary) holds
  `nonce || AESGCM(key).encrypt(nonce, json, aad=f"{realm_id}:{destination_id}")`.
  The key comes from the new secret `compliance_credentials_encryption_key`, which
  `generate_secrets.py` creates. It is 32 random bytes, base64-encoded, read through
  `get_secret` in `computed_settings.py`.
  - Serializers never include the field. Audit `extra_data` stores the endpoint,
    bucket, and prefix only.
  - The webhook HMAC signing secret is generated by the server, returned once, and
    stored encrypted the same way.
- **Alternatives considered**: Fernet. AES-GCM is already used in
  `zerver/views/auth.py`. Plaintext with DB-level encryption was rejected because it
  does not satisfy FR-029.

## R14. Retries and periodic work (FR-030, FR-031, FR-036)

- **Decision**: A new management command `run_compliance_tasks` runs every 5 minutes
  via `zulip::cron` in `app_frontend_once.pp`, so only one host runs it. It:
  1. starts due schedule runs, creating jobs and enqueueing them,
  2. enqueues `compliance_delivery` events for attempts whose `next_attempt_at` is
     due,
  3. expires bundles older than `COMPLIANCE_BUNDLE_EXPIRY_DAYS` (30) and deletes
     unprotected `CompliancePreservedFile`s.

  Rows are claimed with `select_for_update(skip_locked=True)`.
  - Delivery runs in the worker. On failure it records a
    `ComplianceDeliveryAttempt` and schedules the next attempt with delays
    `[5 min, 30 min, 2 h, 6 h, 16 h]` (5 attempts, ≈24 h). After the last failure the
    job's `delivery_state` is `failed`, with an audit entry.
- **Alternatives considered**: RabbitMQ requeue. It has no delay support in Zulip's
  queue layer. A long-running supervisor daemon (like `deliver_scheduled_messages`)
  would be overkill for minute-level granularity.

## R15. Compliance tokens and authentication (FR-039, FR-043–FR-046, FR-006)

- **Decision**:
  - **Token format**: `zcompliance_` + `secrets.token_urlsafe(32)`. It never matches
    `has_api_key_format`, so every normal API endpoint rejects it with
    `InvalidAPIKeyFormatError` (FR-044 by construction).
  - **Storage**: SHA-256 hash plus a non-secret 8-character display prefix.
  - **Request handling**: compliance views carry the view flag
    `allow_compliance_token`. For `/api/` requests with that flag, `rest_dispatch`
    uses `authenticated_compliance_api_view`. It accepts the user's normal API key
    *or* a compliance token, passed as Basic `email:token`. For tokens it:
    - checks the token is not revoked and the email matches the owner,
    - runs `validate_account_and_subdomain`,
    - re-checks operator membership through `compliance_access_check`.
  - **Credential attribution**: on every request, `RequestNotes` records the
    credential type and token id (`session`, `api_key`, or `compliance_token`). The
    audit writer reads it from there.
  - `last_used_at` is updated at most once per minute.
  - **Revocation**: by the creator, an owner, or automatically when the creator is
    removed from the permission (the R1 setting-change hook) or deactivated
    (`do_deactivate_user` hook). Each revocation writes `TOKEN_REVOKED` with reason.
  - **Visibility**: tokens appear in owners' `GET /compliance/tokens?all=true`.
- **Alternatives considered**:
  - Generalized scoped API keys for all of Zulip. That is a much larger product
    change.
  - OAuth. Zulip has no OAuth provider.

## R16. UI scope

- **Decision**: The web app gets only the owner-facing "Who can manage compliance"
  user picker. It goes in Organization settings → Organization permissions, shown
  only to owners and only when the server feature is enabled. Holds, exports,
  schedules, the audit log, and tokens are API-only in this iteration. They are
  documented in the API docs and the help center, with `curl` examples.
- **Rationale**: The PRD is titled "Compliance Export & eDiscovery **API**". Design
  partners integrate with SIEM/GRC tools, and in-product review UI is out of scope.
  Keeping UI minimal lowers the "no detail is too small" UI-testing surface for a
  first iteration.
- **Alternatives considered**: A full compliance settings panel. Deferred to a
  follow-up, flagged for product review.

## R17. Feature switch (FR-005, edge "switch turned off")

- **Decision**: `COMPLIANCE_FEATURES_ENABLED: bool = False` in `default_settings.py`,
  plus `COMPLIANCE_FEATURES_REALM_SUBDOMAINS: list[str] | None = None` (None means
  all realms) so Zulip Cloud can enable design partners first.
  `compliance_features_enabled(realm)` gates every compliance view: when disabled,
  views return 404 "Feature not available". The export worker also checks it (R9).
  Holds stay in force when the switch is off: R3 vacuuming checks holds regardless
  of the switch.

## R18. Rate limits (FR-047)

- **Decision**: Add new `RATE_LIMITING_RULES` domains, applied with
  `rate_limit_user(request, user, domain)`. Token requests are additionally keyed by
  a `RateLimitedComplianceToken` subclass of `RateLimitedObject`.
  - `compliance_read`: (60, 120)
  - `compliance_write`: (60, 30)
  - `compliance_export_create`: (3600, 20)
  - `compliance_download`: (3600, 60)

## R19. Audit log design (FR-038–FR-042, SC-005)

- **Decision**: `ComplianceAuditLog`:
  - **Writes**: append-only, one `ComplianceAuditLog.objects.create` in the same
    transaction as the state change, inside `zerver/actions/compliance.py`.
  - **Immutability**: `save()` raises on updates and `delete()` raises. Realm
    deletion is the only cascade.
  - **Actor references**: actor FKs use `on_delete=SET_NULL`, with a snapshot
    `acting_user_email`/`acting_user_id_snapshot` in `extra_data`, so entries stay
    meaningful after user scrubbing.
  - **Read-only requests**: list and status calls are not audited (FR-040).
  - **Audited actions**: download-link issue, every state change, and audit-log
    export.
  - **Endpoints**: `GET /compliance/audit_log` filters by `matter_id`,
    `acting_user_id`, `token_id`, `event_types`, `start`, `end`, with `anchor`/`limit`
    paging. `GET /compliance/audit_log/export` streams NDJSON.
  - **Permission-membership changes (FR-042)**: the realm setting-change action
    writes `COMPLIANCE_ROLE_GRANTED` / `REVOKED` with the user ids diff.

## R20. Cross-organization isolation (FR-021, FR-035, SC-007)

- **Decision**: Every lookup goes through `access_legal_hold(user, id)`,
  `access_compliance_export_job(user, id)`, `access_schedule`, or `access_token`.
  Each filters by `realm=user.realm`. Any miss raises `ResourceNotFoundError` with
  the same message, `"Invalid {object} ID"`. Custodian and channel ids are resolved
  with existing realm-scoped helpers (`get_user_profile_by_id_in_realm` with
  deactivated users allowed, and `Stream.objects.filter(realm=…)`); any miss gives
  one generic "Invalid user ID" / "Invalid channel ID".
  - Tests: a dedicated cross-realm matrix test iterates every compliance endpoint
    with ids from `lear` and `zephyr` realms and asserts identical responses for
    other-realm and nonexistent ids.
