# Research: Compliance Export & eDiscovery

No `NEEDS CLARIFICATION` items remained after the spec. Each decision below was made
without stakeholder input; reversible decisions are marked so.

## Findings about the existing code

- Deletion in Zulip is archiving: `zerver/lib/retention.py:move_messages_to_archive`
  is the shared choke point used by `do_delete_messages`, `do_delete_messages_by_sender`,
  and retention (`archive_messages`). Permanent removal happens later in
  `clean_archived_data`, so holds must guard both stages.
- `zerver/lib/export.py:do_export_realm` takes an `export_type`
  (`RealmExport.EXPORT_PUBLIC`, `..._WITH_CONSENT`, `..._WITHOUT_CONSENT`) and an
  `exportable_user_ids` set used only for consent filtering; `export_realm_wrapper`
  handles status, checksum, and upload. `EXCLUDED_USER_PROFILE_FIELDS` already omits
  `api_key`/`password`; other secret-bearing tables must be audited (R-4).
- Exports already run via the `deferred_work` queue (`handle_realm_export_event`).
- Account deletion lives in `zerver/actions/users.py` (`do_delete_user`,
  `do_delete_user_preserving_messages`).
- `RealmAuditLog` is realm-scoped and cascades with the realm/users in some paths;
  it is not designed to be immutable.
- Group permissions use `GroupPermissionSetting` on `Realm`; settings are changed via
  the existing realm-settings API with per-setting permission rules.
- API changes use `api_docs/unmerged.d/ZF-*.md` plus `**Changes**` notes in OpenAPI.
- Version is `14.0-dev`; the feature ships as "New in Zulip 15.0" per the spec.

## Decisions

**R-1 Operator group.** `Realm.can_manage_compliance_group`, `GroupPermissionSetting`
with default = empty system group, `allow_nobody_group=True`, editable only by owners
(realm owner check in the settings view; administrators cannot change it). A single
`require_compliance_operator` function is the only authorization check; it also
verifies the server flag. Rationale: reuses the group framework; keeps owners without
membership denied (FR-002). Alternative rejected: new `role` value on `UserProfile` —
would touch role plumbing everywhere and could imply admin powers.

**R-2 Server gate.** `settings.ZULIP_COMPLIANCE_EXPORT_ENABLED = False`. When false,
all endpoints return the generic "not found" and workers no-op. Holds already placed
keep being honored by retention even if the flag is later turned off (preservation
must not silently lapse). Reversible.

**R-3 Hold enforcement at the choke point.** Add `get_held_message_ids(realm, ids)` in
`zerver/lib/compliance/holds.py` and call it inside `move_messages_to_archive`,
excluding held ids; also in the retention selection queries (to avoid re-selecting
held rows every run) and in `clean_archived_data`. Held = sent by a custodian, or in
a DM/group-DM (personal/huddle recipient) a custodian belongs to. Edit history,
reactions, attachments are children of the message and stay with it. Callers that
notify clients of deletion are made to skip held ids so clients are not told a
message vanished. Hold state is never put into any serializer/event
(FR-009). Rationale: one place, one query per batch. Alternative rejected: DB
triggers on `zerver_message` — hard to test, hidden behavior. Risk: any deletion path
that bypasses `move_messages_to_archive`; mitigated by a `git grep` audit task and a
test that enumerates `Message.objects...delete()` call sites.

**R-4 Export reuse and secrets.** Add `RealmExport.EXPORT_COMPLIANCE` and an optional
`ComplianceScope` (custodian ids, date range, channel ids, min message id watermark)
passed through `do_export_realm`'s context. The message selection is performed in a
new `zerver/lib/compliance/scope.py`; whole conversations (topic / DM thread) within
the range are included for intelligibility, other participants' user records are
included in minimal form. Consent set is bypassed (treated as "all consenting" for
in-scope data only). A completeness report is produced from the export stats
(missing attachment files recorded explicitly); any missing item or failed chunk sets
the job to `INCOMPLETE`/`FAILED`, never `SUCCEEDED`. A test asserts that no field in
a denylist (api_key, password, tokens, sessions, bot API keys, push device tokens,
webhook/integration URLs with keys, destination credentials) appears in a bundle.
Alternative rejected: separate exporter — duplicates serialization (FR-019).

**R-5 Job model.** A new `ComplianceExportJob` linked 1:1 to a `RealmExport` row
(type compliance) holding scope, schedule, watermark, completeness report; reusing
`RealmExport` for state/bundle fields. Job ids stay sequential per realm; all lookups
use `(realm_id, id)` and return the same error for missing/foreign/unauthorized.

**R-6 Background work.** New queues `compliance_export` and `compliance_delivery`
(worker module `zerver/worker/compliance_export.py`), separate from `deferred_work`
so long exports don't starve it. Large scopes use the existing multi-process
partial-file batching. A cron-driven management command
(`run_compliance_schedules`, added to puppet cron) enqueues scheduled runs, due
delivery retries, and bundle-expiry. Delivery attempts are rows with `next_attempt_at`
and exponential backoff (e.g. 1m, 5m, 30m, 2h, 12h; max 5), ending in `DELIVERED` or
`DELIVERY_FAILED`. Alternative rejected: in-worker sleep-based retry (blocks workers,
lost on restart).

**R-7 Scheduled exports.** Watermark by `Message.id` (monotonic) rather than time:
each run exports `id > last_exported_message_id AND id <= max id at run start`, and
advances the watermark only when the run succeeded. This gives no gaps/duplicates
(FR-026). Edits to previously exported messages are out of scope for incremental
runs (documented limitation; edit history is included whenever the message is first
exported). Reversible.

**R-8 Destination safety (SSRF).** Webhook URLs must be `https`. For both webhook
and S3 endpoints: resolve DNS, reject loopback/link-local/private/metadata ranges
unless the exact `host:port` is in `settings.COMPLIANCE_APPROVED_INTERNAL_ENDPOINTS`;
re-validate at delivery time and pin the resolved IP for the connection (defeats DNS
rebinding); no redirects followed. Webhook requests go through the existing outgoing
proxy (Smokescreen) settings where configured; S3 uses boto3 with explicit
`endpoint_url`/region/credentials and `addressing_style=path` for on-premises stores.
Credentials are encrypted at rest with a key derived from a new
`compliance_encryption_key` secret (`cryptography.fernet`), decrypted only inside the
delivery worker, and never passed to logging; error messages from boto3 are scrubbed.

**R-9 Bundle encryption, download and expiry.** Bundles are stored in the export
bucket with S3 server-side encryption enforced on upload; for local-uploads
deployments (dev/test) the file is written with mode 0600 and documented as
not-for-production. This is a conscious interpretation of "encrypted at rest" —
an alternative is application-level chunked AES-GCM so that all backends are
encrypted; flagged for maintainer decision in R-13. Download returns a presigned URL
(15 min default, `COMPLIANCE_DOWNLOAD_LINK_TTL`), obtained only via an authorized
API call. Webhook notices carry only job id/status/size/checksum and a fetch location
that is the same authorized download endpoint (not a bearer link). Retention window
`COMPLIANCE_BUNDLE_RETENTION_DAYS = 30`, enforced by the cron command regardless of
delivery.

**R-10 Tokens.** New `ComplianceToken` model (hashed secret, realm, owner user,
expiry, `revoked_at`, label). Authenticated by a new `compliance_api_view` decorator
using HTTP Basic (email: token) that accepts *only* compliance endpoints and
re-checks operator-group membership and `is_active` on every request. Mint/use/revoke
write audit entries with `via_token=True`; tokens are shown in activity/session
listings (a new `UserActivity` row with a client name per FR-033) and the audit
endpoint supports `exclude_routine=true` / `group_by` filters over a
`routine` flag set for read-only status polling. Alternative rejected: reuse bot API
keys — cannot be scoped or expired.

**R-11 Audit.** New `ComplianceAuditEntry` table (not `RealmAuditLog`): plain integer
ids for realm/actor/job/hold plus snapshots (actor email, matter id), JSON scope and
destination (credential-free by construction: a dedicated serializer
`destination_for_audit`). Immutability: no update/delete code path, no Django admin,
and a Postgres trigger raising on `UPDATE`/`DELETE`/`TRUNCATE` created in the
migration. Denials are recorded in the permission helper. Read via an operator-only
API with cursor pagination and `format=json|csv`. Help center: a new admin article
under `starlight_help/src/content/docs/` plus `docs/production/` operator settings
documentation; no web-app UI (spec is API-oriented), noted as a decision.

**R-12 Commit sequence.** (1) realm group setting + server flag + permission helper;
(2) audit table + trigger; (3) hold models/actions + retention/deletion enforcement
with tests; (4) account-deletion block; (5) scope + compliance export type; (6) jobs
API, workers, download; (7) destinations + delivery + schedules; (8) tokens;
(9) audit read API; (10) OpenAPI/changelog/help docs. Each independently green.

**R-13 Items needing maintainer review before implementation** (security-sensitive,
migration, API design per AGENTS.md): bundle encryption approach on local storage;
the audit trigger approach; new queues/cron in puppet; the decision to keep token
activity visible (spec Assumptions); whether to add web-app UI in a follow-up.
