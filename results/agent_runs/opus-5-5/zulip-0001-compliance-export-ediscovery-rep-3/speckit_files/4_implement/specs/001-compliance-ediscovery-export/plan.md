# Implementation Plan: Compliance Export & eDiscovery

**Branch**: `001-compliance-ediscovery-export` | **Date**: 2026-11-27 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-compliance-ediscovery-export/spec.md`

## Summary

Add a compliance workflow to the Zulip server for regulated organizations. It has
seven parts:

1. An owner-managed `can_manage_compliance_group` realm permission. It defaults to
   the `role:nobody` group and is restricted to direct user members.
2. Legal holds that prevent permanent removal of custodians' content. Zulip already
   moves deleted and retention-expired messages into its archive tables
   (`ArchivedMessage` and related tables). Vacuuming that archive becomes hold-aware:
   held rows are moved into protected `ArchiveTransaction`s, so user-visible deletion
   and retention behavior do not change.
3. Scoped eDiscovery exports. These reuse the existing organization-export
   serializer (`zerver/lib/export.py`) in a new internal "compliance" mode that does
   not depend on member consent. The resulting bundle can be imported with the
   existing `manage.py import` command.
4. Bundle storage in a private location: the private uploads bucket, or local files
   served through `X-Accel-Redirect`. Downloads use short-lived signed links.
5. Webhook and S3-compatible delivery through Smokescreen, with retries and
   recurring schedules.
6. A dedicated, append-only `ComplianceAuditLog`.
7. Hashed compliance-scoped API tokens. They are accepted only by compliance
   endpoints.

The feature is API-first. The only web-app UI change is the owner-facing permission
setting. Help-center and API documentation are included.

## Technical Context

**Language/Version**: Python 3.10+ (Django 5.x) for the server; TypeScript for the small web-app settings change; Puppet for cron wiring

**Primary Dependencies**: Django ORM, PostgreSQL, RabbitMQ queue workers (`deferred_work_high_latency`), boto3 (S3 and S3-compatible), `requests` through `zerver/lib/outgoing_http.OutgoingSession` (Smokescreen), `cryptography` (AES-GCM for credential encryption), Django `TimestampSigner` (download links)

**Storage**: PostgreSQL (new `zerver_compliance*` tables; one new column on `zerver_archivetransaction`; one new realm group-setting FK); bundle tarballs in the private uploads backend (`S3_AUTH_UPLOADS_BUCKET` or an optional `S3_COMPLIANCE_EXPORT_BUCKET`, or `LOCAL_FILES_DIR/compliance_exports/`)

**Testing**: `./tools/test-backend` (Django `ZulipTestCase`), `./tools/test-js-with-node`, `./tools/lint` (including mypy), OpenAPI validation via `zerver/openapi/test_curl_examples.py` and the `test_openapi` schema checks

**Target Platform**: Linux server (Zulip production install and Zulip Cloud)

**Project Type**: Web service. This is a feature inside the existing Zulip Django monolith (`zerver/`, `zproject/`, `web/`, `puppet/`).

**Performance Goals**: An export for one custodian with 100,000 messages finishes in ≤1 hour (SC-009). Read-only compliance endpoints follow normal API latency. Vacuuming adds one indexed query per `ArchiveTransaction` batch per realm with active holds.

**Constraints**: No user-visible behavior change for content outside a hold, or that would reveal a hold (FR-012, FR-013). Every outbound delivery goes through Smokescreen (FR-028). Secrets are never serialized (FR-018, FR-029). Requests are authorized against the caller's organization on every operation (FR-021, FR-035).

**Scale/Scope**: Organizations up to tens of thousands of users and tens of millions of messages. Holds typically cover fewer than 100 custodians each. About 15 REST endpoints, 7 new models, and 3 periodic jobs.

All "NEEDS CLARIFICATION" items were resolved in [research.md](./research.md) (R1–R20).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so no ratified
principles exist. The project's binding engineering rules are in `AGENTS.md` and
`docs/contributing/*`. They are used as the constitution:

| # | Gate (source) | Status | How the design satisfies it |
|---|---------------|--------|-----------------------------|
| G1 | Understand before coding; reuse existing patterns (AGENTS.md "Understand the Code Style") | PASS | Reuses: the group-permission settings (`Realm.REALM_PERMISSION_GROUP_SETTINGS`), the archive tables and `ArchiveTransaction.protect_from_deletion`, the `export.py` `Config` engine and consent-export mirror-dummy logic, `OutgoingSession` and Smokescreen, `TimestampSigner` signed URLs, `deferred_work_high_latency`, `zulip::cron`, `RateLimitedUser` domains, and `tools/create-api-changelog`. |
| G2 | Minimal, coherent commits; moves separate from changes (commit-discipline) | PASS (planned) | The commit sequence is in "Implementation sequencing" below. Each step is deployable, and the feature stays behind `COMPLIANCE_FEATURES_ENABLED=False` until the final docs commit. |
| G3 | ~98% backend test coverage; tests in the same commit (Testing Requirements) | PASS (planned) | Every action, view, and lib module gets `ZulipTestCase` tests. The retention, export, and import suites are extended. See quickstart.md. |
| G4 | API changes are documented in `zerver/openapi/zulip.yaml` with the double-entry changelog (api-changelog rule) | PASS (planned) | All endpoints are in [contracts/rest-api.md](./contracts/rest-api.md). The OpenAPI entries use `New in Zulip 14.0 (feature level ZF-xxxxxx)`. |
| G5 | Help-center docs for user-facing changes (helpcenter.md) | PASS (planned) | Adds a new help-center article and updates the roles, permissions, and export articles (FR-048). |
| G6 | Security-sensitive design, migrations, and multi-subsystem changes → "pause and discuss" (AGENTS.md "When to Pause") | **FLAGGED** | All three triggers apply. Nobody was available to consult, so each decision is recorded with its rationale in research.md. The PR must ask maintainers to review R1, R3, R5, R8, and R11 before merge. This is a process flag, not a design violation. |
| G7 | Don't make silent UX/design decisions (AGENTS.md "What Not To Do") | PASS w/ record | UI scope (R16), permission shape (R1), and hold/retention semantics (R3–R5) are explicit, recorded decisions. |
| G8 | No `Any` without justification; no SQL string formatting; no N+1 queries (python rule) | PASS (planned) | Scope queries use `psycopg2.sql` composition like `retention.py` and set-based ORM filters. Rehoming is batched. |

**Post-design re-check (after Phase 1)**: All gates still pass. G6 stays flagged for
maintainer discussion. Two items in Complexity Tracking need justification: a new
authentication path, and a new column on an existing core table.

## Project Structure

### Documentation (this feature)

```text
specs/001-compliance-ediscovery-export/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R20
├── data-model.md        # Phase 1: models, fields, state machines
├── quickstart.md        # Phase 1: validation scenarios
├── contracts/
│   ├── rest-api.md      # REST endpoints (/json + /api/v1)
│   ├── webhook.md       # Outbound webhook completion notice
│   ├── bundle-format.md # Export tarball layout + manifest schema
│   └── server-settings.md # Server-admin settings / zulip.conf / secrets
└── tasks.md             # Phase 2 (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── compliance.py              # NEW: LegalHold, LegalHoldCustodian, ComplianceExportJob,
│   │                              #      ComplianceDeliveryDestination, ComplianceDeliveryAttempt,
│   │                              #      ComplianceExportSchedule, ComplianceAPIToken,
│   │                              #      ComplianceAuditLog, CompliancePreservedFile
│   ├── __init__.py                # re-export new models
│   ├── messages.py                # ArchiveTransaction.LEGAL_HOLD type + preserved_from_type
│   └── realms.py                  # can_manage_compliance_group FK + GroupPermissionSetting
├── migrations/
│   ├── 0819_compliance_models.py
│   ├── 0820_realm_can_manage_compliance_group.py   # add nullable FK
│   ├── 0821_set_can_manage_compliance_group.py     # backfill role:nobody (RunPython)
│   └── 0822_alter_realm_can_manage_compliance_group.py  # non-null
├── lib/
│   ├── compliance.py              # NEW: feature switch, access checks, operator lookup,
│   │                              #      realm-scoped access_* helpers, credential context
│   ├── legal_holds.py             # NEW: active-custodian queries, held-message predicates,
│   │                              #      rehome/unprotect of archive rows, preserved files
│   ├── compliance_export.py       # NEW: scope → message-id computation, manifest,
│   │                              #      driving export.py in compliance mode
│   ├── compliance_delivery.py     # NEW: webhook + S3-compatible delivery via proxy,
│   │                              #      retry schedule, credential encryption
│   ├── retention.py               # clean_archived_data(): hold-aware vacuuming
│   ├── export.py                  # EXPORT_COMPLIANCE internal mode; NON_EXPORTED_TABLES
│   ├── attachments.py             # remove_attachment(): preserve held files
│   ├── rate_limiter.py / types    # new rule domains
│   ├── upload/{base,local,s3}.py  # store/delete/serve compliance bundles privately
│   └── user_groups.py             # validate "direct members only" settings
├── actions/
│   ├── compliance.py              # NEW: do_create_legal_hold, do_release_legal_hold,
│   │                              #      do_create_compliance_export, do_delete_compliance_export,
│   │                              #      do_issue_compliance_download, schedules, audit writes
│   ├── compliance_tokens.py       # NEW: mint/revoke tokens
│   ├── realm_settings.py          # role-change hook → suspend schedules / revoke tokens;
│   │                              # do_scrub_realm/do_delete_realm warn on active holds
│   ├── users.py                   # do_delete_user*: refuse while held; deactivation hook
│   └── uploads.py                 # do_delete_old_unclaimed_attachments skips preserved files
├── views/
│   ├── compliance.py              # NEW: all compliance endpoints
│   └── realm.py                   # owner-only guard for can_manage_compliance_group
├── decorator.py                   # compliance-token Basic-auth path
├── lib/rest.py                    # "allow_compliance_token" view flag
├── worker/deferred_work_high_latency.py  # "compliance_export", "compliance_delivery" events
├── management/commands/
│   ├── run_compliance_tasks.py    # NEW: due schedules, delivery retries, bundle expiry
│   └── (delete_realm / scrub_realm warn when holds are active)
├── openapi/zulip.yaml             # new endpoints + realm setting
└── tests/
    ├── test_compliance_permission.py
    ├── test_legal_holds.py
    ├── test_compliance_export.py
    ├── test_compliance_delivery.py
    ├── test_compliance_tokens.py
    ├── test_compliance_audit_log.py
    ├── test_retention.py          # extended
    └── test_import_export.py      # extended (bundle import round-trip, no secrets)
zproject/
├── urls.py                        # rest_path("compliance/...") routes + signed download route
├── default_settings.py            # COMPLIANCE_* settings
├── computed_settings.py           # COMPLIANCE_CREDENTIALS_ENCRYPTION_KEY secret
└── dev_settings.py / test_settings.py  # enable in dev/test
scripts/setup/generate_secrets.py  # generate compliance_credentials_encryption_key
puppet/zulip/manifests/app_frontend_once.pp  # zulip::cron run-compliance-tasks (every 5 min)
web/src/                           # settings_config.ts / settings_org.ts / templates: owner-only
                                   # "Who can manage compliance" user-only picker
web/tests/                         # node tests for the setting
api_docs/unmerged.d/ZF-xxxxxx.md   # changelog entry
starlight_help/src/content/docs/
├── compliance-exports-and-legal-holds.mdx   # NEW (FR-048)
├── export-your-organization.mdx             # cross-link
└── manage-permissions / roles-and-permissions pages
docs/production/
├── system-configuration.md / deployment.md  # Smokescreen allowlist for on-prem destinations
└── settings documentation for COMPLIANCE_*
```

**Structure Decision**: The feature is built inside the existing Zulip monolith and
follows its layering. Models go in `zerver/models/`. Low-level helpers with no
side-effect events go in `zerver/lib/`. State-changing operations that write audit
entries go in `zerver/actions/`. Thin REST views go in `zerver/views/`. Background
work uses `zerver/worker/`, and periodic work uses a management command scheduled
by `zulip::cron`. No new top-level app is added: `zilencer`/`corporate` are scoped
to billing and push and do not fit.

## Implementation sequencing (commit plan)

Each step is a self-contained commit or small commit series with tests. Steps 1–3 can
ship on their own. Endpoints stay unreachable until `COMPLIANCE_FEATURES_ENABLED`.

1. **settings + feature switch**: `COMPLIANCE_*` settings and the
   `compliance_features_enabled(realm)` helper.
2. **permission**: add `can_manage_compliance_group` with three migrations, the
   "direct user members only" validation, the owner-only update guard, register and
   events data restricted to owners, the web-app picker, and tests.
3. **models + audit log**: compliance models, `ComplianceAuditLog` writer, and
   `NON_EXPORTED_TABLES` registration.
4. **legal holds**: hold actions and endpoints; hold-aware `clean_archived_data`;
   `ArchiveTransaction` changes; preserved files; refusing `do_delete_user*`;
   realm delete/scrub warnings.
5. **compliance auth + tokens**: the token model, the decorator path, the view flag,
   and revocation hooks on role loss or deactivation.
6. **scoped export**: scope computation, export.py compliance mode, private bundle
   storage, the job lifecycle, manifest, and import round-trip tests.
7. **download + job management**: signed links, delete, expiry in
   `run_compliance_tasks`.
8. **delivery**: credential encryption, webhook and S3 delivery through Smokescreen,
   retries.
9. **schedules**: CRUD, incremental cutoff, suspension and confirmation.
10. **audit trail endpoints**: filter and export.
11. **rate limits**, **OpenAPI + changelog**, **help center + production docs**,
    cron wiring.

## Complexity Tracking

| Violation / added complexity | Why Needed | Simpler Alternative Rejected Because |
|------------------------------|------------|--------------------------------------|
| New credential type and authentication path (compliance tokens) | FR-043–FR-046 require a credential that works *only* for compliance features and can be revoked independently of the user's API key | Reusing `UserProfile.api_key` would grant full account access (violates FR-044). A bot user with a special type would appear as a realm member and could be granted channel access. |
| New column `ArchiveTransaction.preserved_from_type` plus a new type value | Held rows must survive vacuuming without extending retention for unheld rows in the same transaction (FR-010, FR-013) and keep their deletion reason and time for the export (FR-016) | Setting `protect_from_deletion` on whole mixed transactions would keep unheld content past its normal window (violates FR-013). A parallel archive copy would duplicate the whole archive schema. |
| Separate `ComplianceAuditLog` table instead of `RealmAuditLog` | `RealmAuditLog` rows are included in organization exports and in a user's own export (`custom_fetch_realm_audit_logs_for_user`), and they are visible to administrators. Writing hold events there would reveal holds (FR-012). The audit log must also be immutable and filterable by matter. | A `RealmAuditLog` event type with export exclusions would need special cases at every place that reads `RealmAuditLog`, which is easy to get wrong later. |
| Restricting the permission to direct user members (new `GroupPermissionSetting` flag) | FR-002 requires that only owners can change who is a compliance operator | A named user group could be edited by anyone with `can_manage_group`/`can_add_members_group`. Role system groups would change membership on role changes and break FR-004's explicit-membership rule. |
