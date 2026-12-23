# Research: Compliance Export & eDiscovery API

This research resolves implementation choices left open by the specification using Zulip's current code and repository conventions. Since no project-specific Spec Kit principles have been ratified, the repository guidance and the feature's explicit least-privilege and completeness requirements are the design gates.

## Permission and feature gate

**Decision**: Represent the compliance operator as a separate realm-scoped membership associated with a `UserProfile`, not as a `UserProfile.role` value. Add an owner-only grant/revoke action and a compliance authorization helper used by every endpoint. Add a deployment setting such as `ENABLE_COMPLIANCE_EXPORTS = False`; gate API and worker entry points. When disabled, keep active preservation enforcement in place and make compliance operations inaccessible until re-enabled.

**Rationale**: `zerver/models/users.py` documents that role values form an ordered hierarchy where each role inherits permissions from higher roles. Adding a role would violate the requirement that compliance access not grant org administration. `zerver/decorator.py` has `require_realm_admin` and `require_realm_owner`, but neither expresses this separate capability. `zerver/context_processors.py::is_realm_import_enabled` demonstrates deployment-level feature gating.

**Alternatives considered**: Reuse administrator role (too broad); add a new ordered user role (inherits unintended permissions); use a configurable user group (more flexible than the single fixed grant required and risks exposing ordinary group-policy semantics).

## Message holds and retention

**Decision**: Model holds and hold-custodian membership independently of messages. Treat the presence of one or more active holds on a custodian as a preservation reference for all of their live or archived messages. Apply that reference at archive vacuum time to individual message rows and all related archive rows/attachments, rather than protecting an entire archive transaction. Releasing a hold removes only its reference; normal vacuum/deletion may resume on later cleanup. Keep a stable custodian identity record while a held member is deactivated or deleted. A hold cannot recover content already permanently vacuumed before placement; the API must communicate that boundary rather than claim recovered history.

**Rationale**: `zerver/lib/retention.py` uses `move_rows` and `run_archiving` to transactionally move messages and related objects into archive tables before a separate vacuum removes archived transactions. Manual deletions in `zerver/actions/message_delete.py` and retention expiry converge on this machinery. `ArchiveTransaction.protect_from_deletion` protects a whole transaction, which is too broad for per-custodian and overlapping holds. Attachment cleanup has separate paths and must be included. Existing archived-but-not-vacuumed content is still recoverable and must be covered when a hold is placed.

**Alternatives considered**: Block normal message deletion (changes user-visible deletion semantics and is not necessary to preserve evidence); protect whole archive transactions (can retain unrelated messages and cannot release overlapping holds independently); preserve only messages live at hold creation (does not cover recently archived content).

**Implementation boundary**: Explicitly audit hard user deletion and realm teardown paths. While a hold is active, keep an internal custodian tombstone and stable sender identity even if normal profile details are scrubbed. Do not silently release a hold when a user is deactivated or deleted. Held records that were vacuumed before hold placement cannot be reconstructed, so expose this limitation in hold/export results and audit.

## Export scope, format, and work processing

**Decision**: Create compliance-specific export job and artifact records with immutable custodian/channel/date scope and a recorded content boundary. Use the Zulip high-latency queue for export processing and existing logical-export serializers when compatible, but produce a versioned custodian-scoped archive with an importer/clean-instance review path. Include direct messages involving custodians regardless of selected channel filters, as required by the specification. Apply inclusive organization-local date bounds by converting them to UTC instants when accepting the request. Track the source categories processed and any inaccessible records; only mark the export complete when all requested categories are covered. Preserve the existing export safety rule that passwords, API keys, and destination secrets are excluded.

**Rationale**: `zerver/views/realm_export.py::export_realm` creates a `RealmExport` and queues work through `queue_event_on_commit`; `zerver/actions/realm_export.py::handle_realm_export_event` is the existing worker pattern. `zerver/lib/export.py` and `zerver/lib/import_realm.py` implement a logical realm-wide archive, but `docs/production/export-and-import.md` distinguishes that from compliance exports and the existing full export applies whole-realm scope and consent rules. `EXCLUDED_USER_PROFILE_FIELDS` in `zerver/lib/export.py` excludes API keys and passwords. `RealmExport` in `zerver/models/realms.py` does not represent scoped jobs, delivery, schedules, expiry, or incomplete results.

**Alternatives considered**: Reuse realm-export rows and filter at serialization time (risks incomplete relations/import incompatibility and mixes lifecycles); export only messages as JSON (fails the requirement for edits, reactions, attachments, custodian records, associated configuration, and clean-instance review); make exports synchronous (risks request timeouts and large-memory work).

**Content boundary choice**: Snapshot requested scope and source high-water marks when the worker starts, then materialize the selected records and related data before packaging. Store the timestamp and high-water marks on the run. This makes concurrent hold release or later message changes unable to change the recorded scope silently. Incomplete source traversal is a distinct terminal state. Establish batch/corpus limits with load tests; do not invent an unsupported numeric product limit.

## Jobs, schedules, and retries

**Decision**: Keep schedule configuration separate from export run records. A weekly dispatcher creates one run per due schedule; the run records its predecessor successful complete run. Move the schedule cursor only after full success. Queue delivery separately from export generation and keep delivery status/retries independent from export completeness. Use capped exponential backoff with jitter for transient failures; permanent credential or destination errors become visible failures without retrying indefinitely.

**Rationale**: Zulip uses RabbitMQ queue processors for expensive asynchronous work (`docs/subsystems/queuing.md`) and Django management commands for periodic work (`docs/subsystems/management-commands.md`). `AbstractScheduledJob` is for scheduled messages/email and does not model recurring compliance scopes or run baselines.

**Alternatives considered**: Schedule export via external customer cron (does not meet recurring-export API requirement); put one recurring state machine inside a single job row (loses distinct run and failure history); advance the baseline after any run (could skip data after an incomplete/failed run).

## Destinations, artifact security, and download access

**Decision**: Keep destination configuration separate from jobs; never return stored secrets. Encrypt destination credentials and stored bundle artifacts at rest using envelope encryption with a per-artifact data key protected by deployment-managed key material. Use Zulip's `cryptography` dependency (`pyproject.toml`) for authenticated encryption. Use existing export storage abstractions for server-side artifacts. Require HTTPS; reject loopback, link-local, and cloud metadata addresses; disable redirects; re-resolve and validate destinations at delivery time. Permit private/on-premises addresses only through an explicit deployment allow-list. Webhook fetch links are signed, scoped to one bundle, and short-lived. S3-compatible delivery uses the configured endpoint, region, and customer credentials over TLS.

**Rationale**: `zerver/lib/upload/` provides local and S3 export storage abstractions, but they use deployment-wide settings and do not provide customer-specific destinations. The current `S3_ENDPOINT_URL` is global, not a per-customer destination. Arbitrary customer URLs introduce server-side request forgery and secret-handling risks; outright blocking private IP space would conflict with the explicit on-premises requirement, so private routing must require administrator configuration.

**Alternatives considered**: Use public export URLs (not short-lived and do not provide per-download auditing); reuse global S3 upload configuration (cannot target independent customer endpoints); accept arbitrary HTTP(S) endpoints (permits credential exposure/SSRF); reject every private endpoint (breaks self-hosted object stores).

## Automation credentials and audit records

**Decision**: Issue separate long-lived compliance credentials with high-entropy secrets stored as hashes, realm and issuer linkage, creation/revocation/last-used timestamps, and a fixed compliance-only permission set. Accept them only on compliance API routes through a dedicated auth path; do not create normal Django/Zulip active sessions. Attribute each action to the issuing operator and credential. Write append-only compliance audit records from action and worker transitions; include request scope, matter, destination reference, timestamp, outcome, and actor, but no secrets or signed URLs. Provide pagination and a machine-readable audit export.

**Rationale**: Existing `UserProfile.api_key` authenticates as the entire user, so it does not meet least privilege. The existing `RealmAuditLog` is appropriate for ordinary organization history, but its user references and cleanup semantics are not sufficient as the sole immutable evidence trail. `zerver/models/realm_audit_logs.py` and `zerver/actions/users.py` are useful patterns for event types and action-boundary auditing.

**Alternatives considered**: Reuse an operator API key (excess authority); create a bot account (inherits general Zulip API access and appears in normal identity/session workflows); use only `RealmAuditLog` (does not guarantee stable actor identity or compliance-specific retention/export semantics).

## API and repository conventions

**Decision**: Use typed Django endpoints registered with `rest_path` in `zproject/urls.py`, API documentation in `zerver/openapi/zulip.yaml` and `api_docs/`, and the Spec Kit OpenAPI contract in `contracts/compliance-api.yaml`. Organize work in `zerver/models`, `actions`, `views`, `lib`, `worker`, management commands, migrations, and `zerver/tests` as documented in `docs/subsystems/directory-structure.md`.

**Rationale**: The repository's existing realm export routes are registered at `zproject/urls.py` and implemented in `zerver/views/realm_export.py`. Zulip's API changelog rules require the public contract and API docs to change with implementation.

**Alternatives considered**: Introduce another service or frontend project (unnecessary for this API feature and contrary to the current single-project structure).

## Verification plan for implementation

Test owner-only grants and revocation; deny non-operators and disabled-feature access; prove compliance authority does not permit admin operations; hold multiple custodians and overlapping holds across live messages, archived messages, reactions, edits, user-message rows, and attachments; exercise manual delete, retention expiry, archive vacuum, deactivation, and account deletion; verify private-channel and DM scope plus date boundaries; import/review generated archives; force source and delivery failures; verify retry/baseline semantics, encryption, expiry, short-lived downloads, S3-compatible delivery, webhook destination validation, audit attribution/export, credential revocation, and exclusion from active sessions. Use existing tests as starting points: `zerver/tests/test_retention.py`, `zerver/tests/test_realm_export.py`, `zerver/tests/test_import_export.py`, `zerver/tests/test_upload_local.py`, and `zerver/tests/test_upload_s3.py`.

## Implementation constraint: request-time timezone

The current `Realm` model has no organization timezone field. To keep the date boundary explicit and reproducible without adding a new organization-wide setting, an export snapshots the requesting operator's configured timezone, falling back to Django's deployment `TIME_ZONE` when that profile has no timezone. The chosen IANA timezone is stored on the job and used to convert inclusive local dates to UTC.
