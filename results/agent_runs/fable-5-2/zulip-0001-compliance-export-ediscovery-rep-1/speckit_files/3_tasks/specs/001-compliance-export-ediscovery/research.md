# Phase 0 Research: Compliance Export & eDiscovery API

All unknowns from the plan's Technical Context are resolved here. Nobody was
available to answer questions, so each item is a decision made from the spec
and from reading the code named in it. "Verified" means the cited code was
read in this checkout; "to confirm in implementation" marks points that were
not verified.

The PRD (epic ZS-4907) is not in this repository. Wherever the spec defers to
PRD §6.5 for request shapes, the contracts follow Zulip REST conventions
instead and need reconciling with the PRD.

## R1. How the compliance role is represented

**Decision**: A realm group permission setting, `can_manage_compliance_group`,
default `role:nobody`, owner-only to change, restricted by a new
`GroupPermissionSetting.require_direct_user_members` flag to either the
Nobody group or an anonymous group with direct user members and no subgroups.
Members must be active, non-guest, human users of the realm.

**Rationale**:

- The spec asks for the role to be assigned "in the existing organization
  permission settings" and lists group-based permission settings as a
  dependency. `Realm.REALM_PERMISSION_GROUP_SETTINGS` in
  `zerver/models/realms.py` and `UserProfile.has_permission` in
  `zerver/models/users.py` are that mechanism (verified).
- `user_has_permission_for_group_setting` in `zerver/lib/user_groups.py`
  already refuses guests when `allow_everyone_group` is false (verified), and
  API authentication already refuses deactivated users
  (`validate_account_and_subdomain` in `zerver/decorator.py`, verified), so
  FR-005 follows for interactive requests without new code.
- A named group cannot be allowed. Membership of a named group is governed by
  that group's own `can_manage_group`, `can_add_members_group`, and
  `can_join_group` settings and by the realm's `can_manage_all_groups`, none
  of which are owner-only. Pointing the role at a named group would let those
  people grant themselves access to every private conversation, breaking
  FR-002. An anonymous group's membership exists only as the setting's value,
  and the setting is owner-only.
- Subgroups are rejected for the same reason, including system role groups:
  `role:administrators` membership is changed by administrators.

**Alternatives considered**:

- A new `UserProfile.role` value: roles are a single ordered ladder; a
  compliance role is orthogonal to it and would have to be special-cased in
  every role comparison.
- A boolean on `UserProfile` (like `is_billing_admin` once was): the codebase
  has been migrating such flags to group settings (`can_manage_billing_group`).
- A normal group setting plus an audit record on group membership change:
  detects escalation after the fact, does not prevent it.

**Consequences**: realm permission settings are sent to every client in
`/register`, so the list of compliance operators is visible to the
organization's users. The spec protects holds, not operator identity. Listed
as a review gate in the plan.

## R2. Server-level switch

**Decision**: `COMPLIANCE_EXPORT_ENABLED = False` in
`zproject/default_settings.py`. When false, every compliance endpoint and
every background compliance run refuses, with a fixed error. Hold enforcement
in the vacuum and attachment paths does not consult the setting, so existing
holds keep preserving content (spec edge case).

**Rationale**: matches how server-level capabilities are switched elsewhere in
`default_settings.py`; satisfies FR-006 with one check in the shared
authorization helper.

**Alternatives considered**: a `zulip.conf` key. Not needed, since nothing in
Puppet depends on it; the cron entry is installed unconditionally and the
command exits immediately when the setting is off.

## R3. How holds preserve content

**Decision**: Do not change deletion or retention archiving. Intercept only
permanent removal:

1. `clean_archived_data` (`zerver/lib/retention.py`): held `ArchivedMessage`
   rows in a batch about to be deleted are moved to a new
   `ArchiveTransaction` with `protect_from_deletion=True` and a new
   `protected_for_legal_hold=True` column.
2. `remove_attachment` (`zerver/lib/attachments.py`) and the
   `delete_old_unclaimed_attachments` command: keep the stored file for held
   content and record it in `ComplianceHeldAttachment`.

**Rationale** (all verified in code):

- `zerver/lib/retention.py` states the invariant that live messages are never
  deleted directly; they are moved to `Archived*` tables under an
  `ArchiveTransaction`, by both user deletion (`do_delete_messages` →
  `move_messages_to_archive`) and retention policy (`archive_messages`).
  Permanent removal happens only when `clean_archived_data` deletes
  transactions older than `ARCHIVED_DATA_VACUUMING_DELAY_DAYS`.
- `ArchiveTransaction.protect_from_deletion` already exists and
  `clean_archived_data` already honors it.
- Because the check sits at the vacuum, a message that was deleted before the
  hold but not yet vacuumed is preserved from the moment the hold exists,
  with no backfill job and no race at hold placement. This is exactly the
  spec's two "deleted before the hold" edge cases.
- End users, events, API responses, and timing are unchanged, so FR-010 to
  FR-012 hold by construction rather than by careful masking.
- Splitting held rows into their own transaction, instead of protecting the
  whole transaction, keeps non-held content in the same batch on its normal
  schedule (FR-011).
- `Message.edit_history` is written on every edit regardless of
  `message_edit_history_visibility_policy` (comment in
  `zerver/actions/message_edit.py`), and moves to the archive with the row, so
  prior versions are preserved without extra work (acceptance scenario 3.3).
- `get_old_unclaimed_attachments` keeps files that are still referenced by an
  `ArchivedAttachment` with messages, so attachments of held archived messages
  survive that cleanup already. The gap is `remove_attachment`, which deletes
  the stored file immediately when its owner removes an upload, even if
  messages reference it.
- The new transaction copies the original's `timestamp`, `type`, and `realm`,
  so after release the content is judged against the vacuum delay from when
  it was originally archived, not from when it was split off, and the
  existing restore functions treat it like its source transaction.
- A separate boolean distinguishes hold protection from an administrator's
  manual use of `protect_from_deletion`, so release never unprotects something
  an administrator protected.

**Paths that permanently remove content, and their handling**:

| Path | Handling |
|---|---|
| `clean_archived_data` | Enforcement point 1 |
| `remove_attachment` | Enforcement point 2 |
| `delete_old_unclaimed_attachments` | Enforcement point 2; already safe for referenced files |
| `do_delete_user` | Messages go through `do_delete_messages_by_sender` to the archive, so they are covered. The user's profile fields are overwritten today; the spec requires content preservation, not profile preservation, so this is unchanged and documented |
| User deactivation with message deletion (`delete_deactivated_user_messages`) | Goes through the archive; covered |
| `restore_*` functions | Restore held rows to live tables; harmless |
| `do_scrub_realm`, `delete_realm`, organization deletion | Out of scope per the spec; documented as taking precedence |

To confirm in implementation: a `git grep` for direct `.delete()` calls on
`Message`, `ArchivedMessage`, `Attachment`, and `ArchivedAttachment` querysets
outside the paths above, and a test per user-facing deletion route.

**Alternatives considered**:

- Refusing or deferring deletion of held messages: visible to users, breaks
  FR-010 and FR-012.
- Copying held content into separate compliance tables at hold time: doubles
  storage, races with deletion, and duplicates the archive system.
- Marking whole transactions protected at archive time: keeps other users'
  deleted content past its retention, breaking FR-011.

**Release**: the hourly command finds `protected_for_legal_hold` transactions
with no held rows left and clears both flags; the next vacuum deletes them if
they are past the normal delay. Held attachment files are deleted the same
way. No notification is sent (FR-013).

## R4. What "participated in" and "could access" mean for scope

**Decision**:

- Direct messages: every direct message conversation (1:1 and group) in which
  a custodian is a participant.
- Channels: a channel is in scope if a custodian has ever had a subscription
  to it or has sent a message to it. Within an in-scope channel, a message is
  in scope if a custodian sent it, or it was sent while a custodian was
  subscribed, or (for channels with shared history) a custodian is currently
  subscribed. Subscription intervals come from the subscription events in
  `RealmAuditLog`, the same source `zerver/lib/soft_deactivation.py` uses to
  reconstruct what a user received.
- A channel set intersects this; it never adds to it (FR-016). Requested
  channels that contribute nothing are listed in the job result.
- The date range filters on `date_sent`, inclusive start, exclusive end.

**Rationale**: `UserMessage` rows alone are not reliable evidence of access,
because long-term-idle users do not get rows for channel messages; the
existing consent export has that limitation. Legal reviewers escalate
"incomplete export" (SC-003), so the scope uses the audit-log subscription
history instead.

**Alternatives considered**: all messages in every channel a custodian is
currently subscribed to (misses channels they left, includes private history
they could never see); `UserMessage` only (misses soft-deactivated users).

To confirm in implementation: how 1:1 direct messages are represented by
`Recipient` in this version of the schema (`Recipient.PERSONAL` and
`Recipient.DIRECT_MESSAGE_GROUP` both appear in `zerver/models/recipients.py`),
and the query plans for these selections on a large realm.

## R5. How bundles are produced and kept importable

**Decision**: Reuse the `zerver/lib/export.py` pipeline
(`export_from_config`, message partials, `export_uploads_and_avatars`,
`do_common_export_processes`) driven by a scope object, after a no-op prep
refactor that lets the caller supply the message id set and the table
allowlist. Custodians are passed as the exportable users, so every other
referenced user is written as the stub record that
`custom_fetch_user_profile` already produces for non-consenting users.
Archived in-scope messages are read from the `Archived*` tables and written
in the same record format as live ones, and their ids are listed in a
`compliance_manifest.json` so a reviewer can tell deleted from live content.

**Rationale**:

- FR-022 requires import into a clean instance. `zerver/lib/import_realm.py`
  consumes exactly the format this pipeline writes, including
  `migration_status.json`; a second format would need a second importer.
- The pipeline already excludes `api_key`, `password`, and `uuid`
  (`EXCLUDED_USER_PROFILE_FIELDS`) and never exports devices, push tokens,
  two-factor tables, or social-auth tables (`NON_EXPORTED_TABLES`), verified.
- It does export tables that FR-019 and FR-020 forbid here:
  `zerver_service` (has a `token` column), `zerver_botconfigdata`,
  `zerver_botstoragedata`, `zerver_externalauthid`, `zerver_realmauditlog`,
  `zerver_realmauthenticationmethod`, all channels, all subscriptions, all
  users' settings-adjacent tables. So the compliance export writes from an
  explicit allowlist (see `contracts/bundle-format.md`) and filters rows to
  the scope.

**Alternatives considered**:

- Run the full `EXPORT_FULL_WITHOUT_CONSENT` export and delete what is out of
  scope afterwards: reads the whole organization for every job, and any
  missed table leaks out-of-scope data.
- A new review-oriented format (EDRM XML, PST, JSON lines): the spec requires
  Zulip import; other formats are out of scope.

**Risk**: the importer requires some realm-wide tables (system groups and the
realm row at least) to build a working instance. The allowlist therefore
includes the minimum the importer needs, with realm-level settings reduced to
non-sensitive defaults. The exact minimum is to be established by the
round-trip test, not assumed.

## R6. Bundle storage, encryption, and download

**Decision**:

- Encrypt the tarball in the worker with libsodium secretstream
  (XChaCha20-Poly1305, chunked) through `pynacl`, using a random per-bundle
  key. Wrap that key with a server key, `compliance_export_secret_key`, added
  to `scripts/setup/generate_secrets.py`. Store the wrapped key on the job
  row.
- Store ciphertext in private storage: the authenticated uploads bucket, or
  `LOCAL_FILES_DIR`, under `compliance_exports/<realm_id>/<random>/`. New
  methods on `ZulipUploadBackend`.
- Download link: `TimestampSigner(salt=...)` over the job id and a per-bundle
  random nonce, `max_age=300`. The view checks the signature, the request's
  realm, the job's status, and the nonce, then streams the decrypted tarball.

**Rationale**:

- `RealmExport` tarballs are stored in the world-readable avatar location on
  the local backend and behind week-long or unsigned URLs on S3
  (`zerver/lib/upload/local.py`, `zerver/lib/upload/s3.py`, verified). That
  is unacceptable for these bundles, so they get their own private location.
- Application-level encryption satisfies FR-029 identically on both backends.
- `TimestampSigner` for short-lived file access has precedent in
  `zerver/views/upload.py` (verified). Binding to a nonce stored on the job
  means a link dies when the job is deleted or expires, with no token table.
- `pynacl` is already a dependency (`zerver/lib/push_notifications.py`).

**Alternatives considered**:

- S3 presigned URL with a 5-minute expiry: cannot serve application-encrypted
  content, and offers nothing on the local backend.
- Storage-side encryption only (SSE): no protection on the local backend.
- A database table of download tokens: more state for no added property.

**Open performance point**: decrypt-and-stream runs in a Django worker for the
duration of the download. The size ceiling bounds it, but this should be
looked at in performance review; a follow-up could hand decrypted bytes to
nginx differently.

## R7. Background execution, concurrency, and limits

**Decision**: Queue `compliance_export` and `compliance_export_delivery`
events to `high_latency_queue_name()`, handled in both `deferred_work.py` and
`deferred_work_high_latency.py` like `realm_export`. The export runs with
`processes=1`. Limits, all server settings:
`COMPLIANCE_EXPORT_MAX_CONCURRENT_PER_REALM` (1),
`COMPLIANCE_EXPORT_MAX_REQUESTS_PER_DAY` (20), and the same message-count and
upload-size ceiling `export_realm` uses. A job that cannot start because the
realm is at its limit stays `waiting` and is started when another finishes or
by the hourly command.

**Rationale**: this is how `zerver/views/realm_export.py` and
`zerver/actions/realm_export.py` work today (verified), including marking a
job failed when the worker sees it already started (a crash retry). A
dedicated worker process would cost memory on every server, including those
with the feature off, which the comments in `zproject/computed_settings.py`
show the project avoids.

**Alternatives considered**: a dedicated queue and worker; Celery-style
scheduling (not used in Zulip).

**Job deletion while running**: the worker re-reads the job's status at phase
boundaries (before encrypting, before uploading, before each delivery
attempt) and discards its output if the job was deleted. The export pipeline
itself is not interruptible mid-phase; this is a stated limitation.

## R8. Scheduling, retries, and expiry

**Decision**: One management command, `process_compliance_exports`, run hourly
from `puppet/zulip/manifests/app_frontend_once.pp`. It (1) suspends schedules
whose owner fails authorization, (2) creates jobs for due schedules,
(3) queues delivery retries that are due, (4) starts waiting jobs,
(5) expires bundles past `COMPLIANCE_EXPORT_RETENTION_DAYS`, (6) writes a
token-expired audit row once per expired token, (7) releases hold protection
that is no longer needed. Delivery backoff after the immediate first attempt:
1h, 2h, 4h, 8h, 16h, then `delivery_failed`.

**Rationale**: `zulip::cron` entries on the "once" host are how periodic
single-server work is run (verified). Hourly granularity is enough for
schedules that are at most daily, and retry delays that are multiples of an
hour avoid a new always-on process.

**Alternatives considered**: a supervisor-managed loop like
`deliver_scheduled_messages` (a new always-on process for a default-off
feature); `retry_event` in the queue (no delay control, blocks the queue).

**Schedule windows**: each run covers `(last_successful_run_end, run_time]`;
`last_successful_run_end` advances only when the run's job reaches
`completed`. A failed run's window is therefore included in the next one.

## R9. Outbound delivery and SSRF

**Decision**: Two layers.

1. `validate_compliance_destination()` at save time and before every attempt:
   scheme must be `https`; no userinfo; host must not be an IP literal in a
   non-global range; every address the host resolves to must satisfy
   `ipaddress.ip_address(...).is_global`, unless the address is covered by
   the operator's `[http_proxy] allow_addresses` / `allow_ranges` in
   `zulip.conf`. Bucket names and regions are validated against fixed
   patterns. Failure is reported as category `not_allowed`.
2. All connections go through the outgoing proxy: completion notices with
   `OutgoingSession(role="compliance_export", ...)`, `allow_redirects=False`;
   S3 pushes with a `boto3` client built with explicit credentials, explicit
   `endpoint_url`, path-style addressing, and `Config(proxies=...)` pointing
   at the same proxy. If production has no outgoing proxy configured,
   delivery is refused.

**Rationale**:

- `docs/production/deployment.md` documents that Zulip routes outgoing HTTP
  through Smokescreen, which denies non-public addresses by default and has
  an operator allow list (verified). The proxy resolves the name itself for
  each connection, which is what defeats DNS rebinding and covers redirects;
  an application-only check cannot (FR-032 "each time a connection is made").
- The application check is still needed: FR-032 requires rejection at save
  time, and it gives the operator an immediate, specific error.
- Reusing the `[http_proxy]` allow list gives operators one place to allow an
  on-premises object store (FR-032, FR-033) on a standard install.
- The server's own S3 client bypasses the proxy by default
  (`S3_SKIP_PROXY = True`) so it can reach instance metadata. The delivery
  client must not share that configuration or the server's credentials; it is
  built separately with only the customer's values.
- Path-style addressing keeps the connected hostname equal to the validated
  one.

**Alternatives considered**: application-level IP pinning with a custom
transport adapter (re-implements the proxy and must be kept correct for both
`requests` and `botocore`); following redirects for notices (no customer
need, more attack surface).

**Failure categories** (FR-035): `unreachable`, `timed_out`, `tls_error`,
`refused` (any non-2xx or redirect), `not_authorized` (401/403 or S3 access
denied), `not_allowed` (validation or proxy denial), `too_large`,
`expired` (bundle expired before delivery). Temporary: `unreachable`,
`timed_out`, and 5xx `refused`. Everything else is permanent. Response bodies
and exception messages from the destination are neither stored nor logged.

To confirm in implementation: how Smokescreen denials surface through
`botocore` so they map to `not_allowed` rather than `unreachable`; and that
development mode, where `OutgoingSession` skips the proxy, is covered by the
application check alone and documented as such.

## R10. Destination credentials and notice signing

**Decision**: Destination secrets (S3 access key id and secret; notice signing
secret) are encrypted with `nacl.secret.SecretBox` under
`compliance_export_secret_key` and stored in one binary column. They are
never serialized. They are deleted when the owning job or schedule is
deleted, and for one-off jobs also when delivery reaches a final state. The
signing secret is generated by the server and returned once in the creation
response. Notices carry
`X-Zulip-Compliance-Signature: t=<unix time>,v1=<hex HMAC-SHA256 of "t.body">`.

**Rationale**: FR-034 and FR-036. A server-generated secret guarantees
entropy; timestamped HMAC is the common, easily verified webhook scheme.

**Alternatives considered**: customer-supplied signing secret (weak secrets);
asymmetric signatures with a published key (key distribution and rotation for
little gain in this version).

## R11. Automation token

**Decision**: New model `ComplianceToken`; token string
`zcx_<token id>_<43 url-safe random characters>`; only the SHA-256 digest is
stored. Presented as `Authorization: Bearer <token>`. `rest_dispatch` in
`zerver/lib/rest.py` accepts it only for views registered with a new
`allow_compliance_token` flag, sets `request.user` to the minter, and records
the token in `RequestNotes`. Unflagged endpoints, and `/json` session
endpoints, reject it. `last_used` is written at most once per 10 minutes.
Tokens may create one-off exports with delivery, but not schedules.

**Rationale**:

- Zulip API keys authenticate a whole user (`validate_api_key`,
  `has_api_key_format`), so reusing them cannot meet FR-040. A distinct
  scheme and prefix means existing authentication code never recognizes the
  token: deny by default.
- Running as the minter through the same helper gives FR-041 without a
  second authorization path.
- Schedules outlive a token and carry standing authority; keeping them
  interactive-only is the narrower reading of "export job management".

**Alternatives considered**: a bot user with a restricted role (bots can be
reconfigured by their owner and administrators, and have API-wide keys);
JWT (revocation needs state anyway).

**Listing** (FR-043): Zulip has no organization-wide credential or session
listing today. `GET /compliance/tokens` is that listing for these tokens, and
they are deliberately not filtered out of anything.

## R12. Audit trail

**Decision**: New `AuditLogEventType` values 1101 to 1119 (listed in
data-model.md). `extra_data` holds a fixed set of keys: `matter_reference`,
`custodian_ids`, `date_range_start`, `date_range_end`, `channel_ids`,
`include_direct_messages`, `destination` (type, address, bucket),
`compliance_token_id`, and object ids. `acting_user` is the operator (the
minter for token requests). `GET /compliance/audit_log` returns JSON, newest
first, with `anchor`/`limit` pagination and filters for time range, matter
reference, actor, and event type. "Export" of the trail means paging this
endpoint.

**Rationale**: FR-045 to FR-049; `RealmAuditLog` is the organization's audit
log and existing export code already writes `REALM_EXPORTED` there. There is
no existing audit log API to extend. Reads of job status and listings write
nothing (FR-047).

**Refusals**: recorded for create-export and download requests from an
authenticated user of the realm who fails authorization, with a dedicated
rate-limit domain so a member cannot flood the log. Delivery "refused for
lack of authorization" is the background case: the requester lost the role
before the run.

**Alternatives considered**: a separate compliance audit table (the spec says
the organization's audit log); CSV output (not a Zulip API convention; can be
added later).

To confirm in implementation: an index for the audit query. Filtering
`RealmAuditLog` by realm, event type, and time should use the existing
indexes; matter-reference filtering reads `extra_data`.

## R13. Web client change

**Decision**: Add `can_manage_compliance_group` to the organization
permissions panel using the existing group-setting pill widget, restricted to
user pills, shown editable to owners only, and hidden when the server setting
is off. No other UI.

**Rationale**: the spec keeps this version API-only "apart from assigning the
compliance role in the existing organization permission settings".
`.claude/rules/frontend.md` and the visual-test skill apply to this change.

## R14. Documentation and API versioning

**Decision**: Document every endpoint in `zerver/openapi/zulip.yaml`, add
`api_docs/changelog.md` entries under "Changes in Zulip 15.0" (or the current
development section if 15.0 has not been opened), and bump
`API_FEATURE_LEVEL` in `version.py` (currently 526) once per merged API
commit, following `.claude/rules/api-changelog.md`. Add
`docs/production/compliance-exports.md` for operators and help center
articles for owners and operators.

**Rationale**: required by `AGENTS.md`. `version.py` currently says
`14.0-dev`; the spec targets 15.0, so the changelog section depends on when
this lands.

## Summary of settings introduced

See `contracts/server-configuration.md`.
