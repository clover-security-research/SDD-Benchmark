# Implementation Plan: Compliance Export & eDiscovery API

**Branch**: `001-compliance-export-ediscovery` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-compliance-export-ediscovery/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a compliance subsystem to the Zulip server: an owner-assigned compliance
operator role, legal holds on custodians, scoped eDiscovery exports that
include private channels and direct messages, bundle download through
short-lived links, delivery to a customer bucket or HTTPS notice address,
recurring schedules, a token restricted to export job management, and a
complete audit trail.

Technical approach, in one paragraph: the role is a new realm group permission
setting (`can_manage_compliance_group`) restricted to a directly listed set of
users. Holds are enforced at the points where Zulip permanently removes
content (the archive vacuum in `zerver/lib/retention.py` and the attachment
deletion paths), so end-user deletion and retention behave as today and held
rows simply outlive the vacuum. Exports reuse the organization export pipeline
in `zerver/lib/export.py` with a scope object and an allowlisted table set, so
bundles load with the existing `manage.py import`. Jobs run on the existing
high-latency deferred work queue; an hourly cron command drives schedules,
delivery retries, and expiry. Outbound delivery goes through the Smokescreen
proxy via `OutgoingSession` and a proxied `boto3` client, plus an
application-level destination check. Every action writes `RealmAuditLog` rows
with new `AuditLogEventType` values. Details and alternatives are in
[research.md](./research.md).

## Technical Context

**Language/Version**: Python (`requires-python >= 3.10`, per `pyproject.toml`) for the server; TypeScript for the one web app settings change.

**Primary Dependencies**: Django; `boto3` (already a dependency, used by `zerver/lib/upload/s3.py`); `requests` through `zerver.lib.outgoing_http.OutgoingSession`; `pynacl` (already a dependency) for bundle and credential encryption; RabbitMQ queue workers (`zerver/worker/`); Redis rate limiter (`zerver/lib/rate_limiter.py`). No new third-party dependency.

**Storage**: PostgreSQL (six new models plus their relation tables, two changed models, migrations in `zerver/migrations/`); bundle ciphertext in the private upload storage (`S3_AUTH_UPLOADS_BUCKET` or `LOCAL_FILES_DIR`), never in the public avatar/export location that `RealmExport` uses.

**Testing**: `./tools/test-backend` (Django test classes in `zerver/tests/`), `./tools/lint` (ruff, mypy), `./tools/test-js-with-node` for the settings change, `zerver/tests/test_openapi.py` validation of documented endpoints, the `responses` library and `moto`-style S3 mocks already used by upload tests for outbound calls.

**Target Platform**: Linux server (Zulip Server 15.0 self-hosted and Zulip Cloud).

**Project Type**: Web service (Django backend with a TypeScript web client). This feature is backend/API-only apart from one permission setting in the existing organization permissions panel.

**Performance Goals**: Export runs must not noticeably slow other users (SC-011): one compliance export at a time per organization, single-process export in the queue worker, and the same size ceiling the API-triggered organization export applies. Status polling every few minutes by automation must cost one indexed read and no audit write.

**Constraints**: Download links valid at most 5 minutes; tokens at most 365 days, 90 by default; schedules no more frequent than daily; bundle retention 30 days by default; all outbound requests through the outgoing proxy; no credentials in bundles, audit rows, logs, or error messages; no behavior change for users who are not under a hold; hold existence invisible outside the compliance role and owners.

**Scale/Scope**: Per organization: tens of holds, tens of custodians per hold, a handful of concurrent matters, exports up to the existing API export ceiling (250,000 messages, 20 GB of uploads; larger ones are refused with the existing "contact support" style message). Code scope: roughly 17 new endpoints, 6 new models, 1 new management command, changes to the retention vacuum, attachment deletion, export library, REST dispatch, and realm settings.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it
defines no principles, so it yields no gates. Rather than treat that as "no
constraints", this plan takes its gates from the repository's own binding
contributor rules in `AGENTS.md` and `.claude/rules/`. This substitution is a
decision made without a reviewer; if a real constitution is ratified later,
re-run this check against it.

| Gate (source: `AGENTS.md`) | Status before research | Status after design |
|---|---|---|
| Understand before coding: read existing code and docs for every touched area | PASS: research.md cites the code read for each decision | PASS |
| Consistency with existing patterns; no duplicated access-control logic | PASS: role uses group settings, jobs mirror `RealmExport`, delivery uses `OutgoingSession` | PASS: one authorization helper and one destination validator, each with a single call path |
| Minimal coherent commits; moves separated from changes | PASS: commit sequence planned in "Implementation sequence" below | PASS |
| Tests in the same commit as code; server coverage maintained | PASS: every phase lists its test module | PASS |
| API changes documented with the double-entry changelog (`zerver/openapi/zulip.yaml`, `api_docs/changelog.md`, `API_FEATURE_LEVEL`) | PASS: planned | PASS: contracts map 1:1 to OpenAPI entries |
| Help center and production docs updated for user-facing changes | PASS: planned | PASS |
| No silent design or UX decisions | PASS WITH NOTE: nobody was available; every decision is recorded in research.md with alternatives | PASS WITH NOTE |
| Pause and discuss for security-sensitive code, migrations, unspecified API or data model, unclear performance | **OPEN**: see "Review gates before implementation" | **OPEN**: unchanged; these are human reviews this plan cannot perform |

No gate is violated by the design. The open gate is not a design defect: the
repository rules and the spec's Dependencies section both require human review
(security review, Data & Retention working group) before implementation
starts. Planning proceeds; implementation should not merge until those reviews
happen.

### Review gates before implementation

These need a human decision. Each has a default this plan assumes so later
Spec Kit steps are not blocked.

1. **Security review of the whole design** (required by the spec). Focus:
   token authentication in `zerver/lib/rest.py`, the destination validator,
   the download endpoint, bundle content allowlist.
2. **Data & Retention working group review** of the hold mechanism and the
   new tables (required by the spec).
3. **PRD §6.5 request shapes.** The spec says those shapes are the intended
   interface, but the PRD text is not in this repository. The contracts in
   `contracts/` follow Zulip REST conventions and the spec's requirements;
   they must be reconciled with the PRD before the OpenAPI entries are
   written.
4. **Automation tokens audited and listed**, departing from PRD §6.6 (carried
   over from the spec; needs PM and legal confirmation).
5. **Role holders are visible to all users of the organization**, because
   realm permission settings are part of every client's `/register` state.
   The spec only forbids disclosing holds, so this plan accepts it. If
   operators' identities must be hidden, the role cannot be a realm group
   setting.
6. **Zulip Cloud plan gating.** Not specified; this plan gates only on the
   server setting.

## Project Structure

### Documentation (this feature)

```text
specs/001-compliance-export-ediscovery/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md
│   ├── completion-notice.md
│   ├── bundle-format.md
│   └── server-configuration.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── compliance.py                 # NEW: ComplianceLegalHold, ComplianceExportJob,
│   │                                 #      ComplianceExportSchedule, ComplianceExportDestination,
│   │                                 #      ComplianceToken, ComplianceHeldAttachment
│   ├── realms.py                     # can_manage_compliance_group setting
│   ├── messages.py                   # ArchiveTransaction.protected_for_legal_hold
│   ├── realm_audit_logs.py           # new AuditLogEventType values
│   └── __init__.py                   # exports
├── migrations/                       # schema migrations, plus backfill of the new realm setting
├── lib/
│   ├── compliance.py                 # NEW: authorization helper, scope validation, serializers
│   ├── compliance_holds.py           # NEW: held-content predicates used by retention and attachments
│   ├── compliance_export.py          # NEW: scoped export built on zerver/lib/export.py
│   ├── compliance_storage.py         # NEW: bundle encryption, private storage, download tokens
│   ├── compliance_delivery.py        # NEW: destination validation, S3 push, completion notice
│   ├── export.py                     # scope parameter, allowlist hooks (prep refactor first)
│   ├── retention.py                  # clean_archived_data keeps held rows
│   ├── attachments.py                # remove_attachment / old-unclaimed cleanup keep held files
│   ├── rest.py                       # allow_compliance_token view flag
│   ├── types.py, user_groups.py      # GroupPermissionSetting.require_direct_user_members
│   ├── exceptions.py                 # ComplianceOperatorRequiredError
│   └── upload/{base,local,s3}.py     # private bundle store/read/delete
├── actions/
│   ├── compliance.py                 # NEW: do_place_legal_hold, do_release_legal_hold,
│   │                                 #      do_create_compliance_export, handle_compliance_export_event, ...
│   └── realm_settings.py             # audit row for compliance role membership change
├── views/
│   ├── compliance.py                 # NEW: all endpoints in contracts/rest-api.md
│   └── realm.py                      # owner-only check for the new setting
├── worker/
│   ├── deferred_work.py              # dispatch compliance_export / compliance_export_delivery
│   └── deferred_work_high_latency.py # same
├── management/commands/
│   └── process_compliance_exports.py # NEW: schedules, delivery retries, expiry, token expiry
├── openapi/zulip.yaml                # endpoint documentation
└── tests/
    ├── test_compliance_role.py       # NEW
    ├── test_compliance_holds.py      # NEW
    ├── test_compliance_export.py     # NEW (scope, content, credential scan, import round trip)
    ├── test_compliance_jobs.py       # NEW (API, download, deletion, expiry, limits)
    ├── test_compliance_delivery.py   # NEW (destination validation, retries, schedules)
    ├── test_compliance_tokens.py     # NEW
    ├── test_compliance_audit.py      # NEW
    └── test_retention.py, test_attachments.py, test_import_export.py, test_realm.py  # extended

zproject/
├── urls.py                           # rest_path entries under compliance/
├── default_settings.py               # COMPLIANCE_EXPORT_* settings
├── computed_settings.py              # compliance_export_secret_key, rate limit domain
└── prod_settings_template.py         # documented settings

scripts/setup/generate_secrets.py     # compliance_export_secret_key
puppet/zulip/manifests/app_frontend_once.pp   # hourly cron for process_compliance_exports

web/src/                              # add the setting to the organization permissions panel
web/templates/settings/               # (group setting pill input restricted to users)
web/tests/                            # node tests for the settings change

api_docs/changelog.md, version.py     # feature level bump
docs/production/compliance-exports.md # NEW operator documentation
docs/production/export-and-import.md  # cross-reference
docs/subsystems/                      # retention docs note on holds
starlight_help/src/content/docs/      # NEW compliance-exports.mdx, legal-holds.mdx;
                                      # updates to message-retention-policy.mdx, user-roles.mdx
```

**Structure Decision**: Follow the existing Zulip server layout
(`docs/subsystems/directory-structure.md`): models in `zerver/models/`,
request-independent logic in `zerver/lib/`, state-changing `do_*` functions in
`zerver/actions/`, endpoints in `zerver/views/` registered with `rest_path` in
`zproject/urls.py`, tests in `zerver/tests/`. Compliance code lives in
`compliance*`-named modules so it is greppable and so the security review has
a bounded set of files. No new Django app: the tables need foreign keys to
`Realm`, `UserProfile`, and `Stream`, and `RealmExport` already sets the
precedent of export state living in `zerver`.

## Design overview

Each item states the mechanism and the requirements it satisfies. Rationale
and rejected alternatives are in [research.md](./research.md); fields are in
[data-model.md](./data-model.md); request and response shapes are in
[contracts/](./contracts/).

### Authorization (FR-001 to FR-007)

- New realm setting `can_manage_compliance_group` in
  `Realm.REALM_PERMISSION_GROUP_SETTINGS` with default `role:nobody`,
  `allow_everyone_group=False`, `allow_internet_group=False`, and a new
  `GroupPermissionSetting.require_direct_user_members=True` flag. With the
  flag, the only accepted values are the Nobody group or an anonymous group
  whose `direct_members` are active, non-guest, human users of the realm and
  whose `direct_subgroups` is empty. Named groups are rejected, because
  whoever can manage or join a named group could otherwise grant themselves
  the role (research R1).
- `PATCH /realm` requires an owner to change the setting, like the other
  owner-only settings in `zerver/views/realm.py`.
- One helper, `access_compliance_operator(request, user_profile)` in
  `zerver/lib/compliance.py`, is the only path to "is this request allowed":
  it checks `settings.COMPLIANCE_EXPORT_ENABLED`, then
  `user_profile.has_permission("can_manage_compliance_group")`. Every view
  calls it through a `require_compliance_operator` decorator; the worker and
  the cron command call the same underlying function at the start of every
  run. A separate `require_compliance_operator_or_owner` covers the audit
  trail, token listing, and token revocation.
- Every object lookup filters by `realm_id=user_profile.realm_id` and raises
  one shared "not found" error for both "wrong organization" and "does not
  exist".

### Legal hold (FR-008 to FR-014)

- `ComplianceLegalHold` rows with a custodian through-table. A user is held
  while any hold naming them has `released_at IS NULL`.
- "Held content" predicate in `zerver/lib/compliance_holds.py`: archived
  messages whose sender is a held custodian, or whose recipient is a direct
  message conversation that includes a held custodian.
- Enforcement point 1, `clean_archived_data` in `zerver/lib/retention.py`:
  before deleting a batch of expired `ArchiveTransaction` rows, held
  `ArchivedMessage` rows in the batch are re-pointed to a new
  `ArchiveTransaction` in the same realm with `protect_from_deletion=True`
  and `protected_for_legal_hold=True`. The rest of the batch is deleted as
  today. Deletion, retention archiving, events, and what users see are
  untouched, which is what FR-010, FR-011, and FR-012 need.
- Enforcement point 2, attachment files: `remove_attachment` and the
  `delete_old_unclaimed_attachments` command keep the stored file and record
  a `ComplianceHeldAttachment` row when the file belongs to held content. The
  user-visible `Attachment` row is removed as today.
- Edit history needs no change: `Message.edit_history` already keeps prior
  versions regardless of the visibility policy, and it is archived with the
  message.
- Release: the hourly command clears `protect_from_deletion` on
  hold-protected transactions that no longer contain held content, and
  deletes `ComplianceHeldAttachment` files that are no longer held. The
  existing vacuum then removes them on its normal rules.
- Holds send no events and no notifications.

### Export (FR-015 to FR-023)

- `ComplianceExportScope` (custodian ids, optional date range, optional
  channel ids, include-direct-messages flag) is validated in the view against
  the requester's realm before a job row exists.
- `zerver/lib/compliance_export.py` computes the in-scope message id set from
  both `Message` and held `ArchivedMessage` rows, then drives the existing
  export pipeline with that set and with custodians as the "exportable"
  users. Non-custodian participants become the same minimal stub records the
  consent export already produces for non-consenting users.
- Tables are written from an allowlist (see `contracts/bundle-format.md`).
  Credential-bearing tables and columns never enter the bundle, and a final
  scan fails the job if a denylisted field name is present.
- The job's `result` records counts and everything requested but not
  included (out-of-scope channels, attachments whose file is missing).

### Jobs, storage, download (FR-024 to FR-030)

- `ComplianceExportJob` mirrors `RealmExport` with added scope, delivery, and
  expiry fields. Work is queued to `high_latency_queue_name()`.
- The tarball is encrypted with a per-bundle key (libsodium secretstream via
  `pynacl`), and the key is wrapped with `compliance_export_secret_key` from
  `zulip-secrets.conf`. Ciphertext goes to private storage.
- `POST /compliance/exports/{id}/download` returns a URL carrying a
  `TimestampSigner` token bound to the job id and the bundle's random nonce,
  valid 5 minutes. The download view re-reads the job on every request, so
  deletion and expiry revoke outstanding links.
- Limits: one running job per realm (setting), a daily request cap per realm,
  and the existing size ceiling.

### Delivery and schedules (FR-031 to FR-039)

- `validate_compliance_destination()` runs when a destination is saved and
  again before every attempt: HTTPS only, no credentials in the URL, every
  resolved address must be globally routable unless the operator allowed it
  under `[http_proxy]` in `zulip.conf`.
- Connections use the outgoing proxy (Smokescreen), which re-resolves and
  re-checks on every connection, including redirects. Completion notices do
  not follow redirects. If no outgoing proxy is configured in production,
  delivery fails closed.
- Failures are mapped to a fixed category enum; response bodies are never
  stored or logged.
- Completion notices are signed with HMAC-SHA256 using a per-destination
  secret shown once.
- Retries: first attempt right after the export, then from the hourly command
  with increasing delays, six attempts at most.
- `ComplianceExportSchedule` creates one job per run covering
  `(last_successful_run_end, now]`. The command suspends a schedule whose
  owner fails the authorization helper.

### Token (FR-040 to FR-044)

- `ComplianceToken` stores only a SHA-256 digest of the secret.
- `rest_dispatch` gains an `allow_compliance_token` view flag. A
  `Bearer zcx_…` credential is accepted only on views carrying the flag;
  everywhere else it fails authentication, so the default is deny.
- A token request runs as the minter through the same authorization helper,
  so losing the role or deactivation takes effect on the next request.

### Audit (FR-045 to FR-049)

- New `AuditLogEventType` values in the 1100 range; every `do_*` action
  writes its row in the same transaction as the change. Refusals are written
  before the error is raised, outside any transaction that would roll back.
- `GET /compliance/audit_log` returns only compliance event types, filtered
  and paginated. No endpoint updates or deletes `RealmAuditLog` rows, and job,
  hold, schedule, and token foreign keys are stored as ids inside
  `extra_data`, so deleting those objects cannot cascade into the log.

## Implementation sequence

Ordered so each commit is deployable and nothing is added and later moved.
`/speckit-tasks` breaks these down.

1. Prep refactors with no behavior change: extract the message-id selection
   and table-writing seams in `zerver/lib/export.py` that the scoped export
   needs; add private bundle storage methods to the upload backends.
2. Server setting, `compliance_export_secret_key`, `GroupPermissionSetting`
   flag, realm setting with migration, owner-only enforcement, role-change
   audit row, web settings UI, docs. (User Story 1)
3. Job model, scoped export, encrypted storage, job API, download link,
   deletion, expiry, limits, audit rows. (User Story 2)
4. Hold model and API, vacuum and attachment enforcement, release handling,
   archived content in exports. (User Story 3)
5. Destination model and validation, S3 push, completion notice, retries,
   schedules, cron entry. (User Story 4)
6. Audit trail endpoint and refusal records. (User Story 5)
7. Token model, REST dispatch flag, token API. (User Story 6)
8. OpenAPI and changelog entries land with each endpoint's commit; help
   center and production docs land with the story they describe.

## Risks and pre-mortem

| Risk | Consequence | Mitigation |
|---|---|---|
| A path that permanently removes content is missed | Held content is lost, silently | Enumerated paths in research R3; a test that deletes through every user-facing deletion route under hold and asserts exportability; `scrub_realm` and organization deletion are documented as out of scope per the spec |
| Bundle includes a credential column added by a future migration | Credential disclosure | Allowlist of tables, not a denylist; a test that fails when a new model or sensitive-looking field appears without an explicit decision, modeled on the existing `NON_EXPORTED_TABLES` completeness assertion |
| Scoped bundle fails to import | SC-004 fails | Round-trip test in `test_import_export.py` style for each scope shape |
| Decrypting large bundles in a Django worker exceeds request timeouts | Downloads fail for large bundles | Size ceiling as for organization exports; streaming response; called out for performance review (research R6) |
| Token accepted on an unflagged endpoint | Privilege escalation | Deny by default in `rest_dispatch`; a test that iterates all URL patterns and asserts the token is rejected everywhere except the listed job endpoints |
| DNS rebinding between validation and connection | SSRF | The proxy, not the application check, is the enforcement at connection time; fail closed without a proxy |
| Hold leaks through timing or storage accounting | FR-012 violated | No events; no response differences; held attachments excluded from `upload_space_used` the same way deleted ones are; tests compare API responses with and without a hold |
| Audit rows for refusals used to flood the log | Log noise, storage growth | Existing per-user API rate limit plus a dedicated rate-limit domain for refusal records |

## Complexity Tracking

No constitution violations to justify. The items below are additions beyond
the simplest possible design, recorded for reviewers.

| Addition | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| `GroupPermissionSetting.require_direct_user_members` | FR-002: only owners may change who holds the role | A normal group setting lets group managers and self-joiners change membership |
| Application-level bundle encryption | FR-029 on both storage backends | Bucket-side encryption does nothing for the local backend and cannot be verified by the server |
| `ComplianceHeldAttachment` table | Attachment files can be hard-deleted by their owner today | Blocking the deletion would reveal the hold (FR-012) |
| New bearer credential type | FR-040: token unusable outside job management | Reusing bot API keys would make the token valid for the whole API |
