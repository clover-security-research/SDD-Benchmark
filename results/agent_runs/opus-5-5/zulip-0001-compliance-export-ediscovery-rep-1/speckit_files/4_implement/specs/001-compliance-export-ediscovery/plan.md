# Implementation Plan: Compliance Export & eDiscovery

**Branch**: `001-compliance-export-ediscovery` | **Date**: 2026-11-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-compliance-export-ediscovery/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

This feature adds an eDiscovery capability to Zulip that is separate
from the existing organization export, which is owner-only, all-or-nothing,
and consent-gated. It has these parts:

- **An owner-controlled compliance permission.** It is a new realm group
  setting, `can_manage_compliance_group`, restricted to individually
  listed non-guest humans. Only owners can change it, so membership can
  never be changed through group management.
- **Legal holds.** Holds protect deleted and expired content at the few
  places where Zulip permanently removes data: the archive vacuum, the
  unclaimed-attachment cleanup, and the user and realm scrub paths.
  Deletion looks and behaves for users exactly as it does today.
- **Scoped exports.** A new allowlist-based exporter writes encrypted
  bundles in a Zulip-importable format, with a manifest that includes
  checksums and exceptions.
- **Delivery.** Bundles can go to S3-compatible storage or a signed
  webhook. All delivery goes through the existing Smokescreen proxy,
  with an application-level pre-check that uses the server
  administrator's allowlist.
- **Automation.** Compliance-only automation credentials, and daily or
  weekly incremental schedules.
- **Auditing.** A dedicated, immutable compliance audit log.

All of this is exposed through `/api/v1/compliance/*`. The web UI is
limited to assigning the permission and managing credentials. Technical
decisions and alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Python 3 (Django 5.x) for the backend. TypeScript
and Handlebars for the small web UI. Puppet for production
configuration. These are the repository's existing stack
(`ZULIP_VERSION 14.0-dev`).

**Primary Dependencies**: Django and the existing Zulip framework
(`@typed_endpoint`, `rest_path`, `GroupPermissionSetting`, the queue
workers, `zulip::cron`). Also `cryptography` (AES-GCM and HKDF, already
a dependency), `boto3`/`botocore` (already a dependency), `requests` via
`OutgoingSession`, and Smokescreen (already deployed). **No new
dependencies.**

**Storage**: PostgreSQL. Eight new tables in `zerver`, one new field on
`Realm`, and one `UPDATE`-blocking trigger. Encrypted bundles go in a
private local directory or a private S3 bucket or prefix.

**Testing**: `./tools/test-backend` (Django `ZulipTestCase`), with 100%
coverage of the new modules as `zerver` requires. Also
`./tools/test-js-with-node` for the UI, `test_openapi` for API docs
conformance, `./tools/lint` (including mypy), and the `visual-test`
skill for UI changes.

**Target Platform**: Linux servers running Zulip Server (self-hosted)
and Zulip Cloud.

**Project Type**: An addition to an existing Django monolith web
service, plus a small web-app UI change.

**Performance Goals**: One export of 5 custodians, 1 year, and 500,000
messages, including delivery, completes in under 2 hours (SC-004).
Export and delivery succeed at least 99% of the time (SC-005).

**Constraints**:
- No change to the deletion experience that end users see.
- No hold visibility (FR-014).
- No secrets in bundles, logs, or audit entries.
- Download links last at most 15 minutes.
- At least 24 hours of delivery retries.
- No outgoing connections to internal addresses unless the server
  administrator allowlists them.
- A long `REPEATABLE READ` snapshot during the read phase of an export.
  This is acceptable at the expected volumes; see research R8.

**Scale/Scope**: Typically 1 to 5 operators per realm, up to tens of
holds, up to 1,000 custodians per hold, up to 100 custodians per export,
and at most 3 jobs running at once per realm. The new code is about 8
modules, 1 worker, 3 management commands, about 20 endpoints, 2 small
UI surfaces, and the matching documentation.

All items that were initially NEEDS CLARIFICATION (permission model,
preservation mechanism, scope semantics, bundle format, credential
mechanism, audit storage, encryption, download links, SSRF, scheduling)
are resolved in [research.md](research.md) R1 to R19.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, with
no ratified principles. The gates below come from the project's binding
contributor guidance, `AGENTS.md` (loaded through `.claude/CLAUDE.md`),
and from `.claude/rules/*.md`. These act as the effective constitution.

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | **Understand before coding**: read the existing code and docs (AGENTS.md) | PASS | PASS | The research cites the specific functions it relies on: `retention.py`, `user_groups.py`, `export.py`, `outgoing_http.py`, `upload/s3.py`, `decorator.py`, `realm_settings.py`, and `corporate/views/support.py`. |
| G2 | **Consistency with existing patterns** (AGENTS.md "Code Style") | PASS | PASS | Uses `zerver/{models,lib,actions,views,worker}`, `GroupPermissionSetting`, `rest_path` plus `@typed_endpoint`, OpenAPI, `zulip::cron`, queue workers, and Smokescreen. Nothing new needs provisioning (R1, R16). |
| G3 | **Commit discipline**: minimal coherent commits, and refactors separate from behavior changes (AGENTS.md) | PASS | PASS | The commit sequence is under Project Structure below. Each commit has its own tests and passes lint. |
| G4 | **Testing**: about 98% coverage, tests in the same commit, and something to catch regressions on every FR-012 path (AGENTS.md, `.claude/rules/testing.md`) | PASS | PASS | The test modules are listed in [quickstart.md](quickstart.md). SC-002 is covered by one test per removal path. |
| G5 | **API changes documented**: OpenAPI plus a double-entry changelog, with `ZF-` placeholders (`.claude/rules/api-changelog.md`) | PASS | PASS | R16 and [contracts/rest-api.md](contracts/rest-api.md). `API_FEATURE_LEVEL` is not bumped by hand. |
| G6 | **User-facing docs**: help center and privacy statement (AGENTS.md "Help Center Documentation", FR-060) | PASS | PASS | R18. |
| G7 | **UI verification**: the visual-test skill, themes, and widths (AGENTS.md, `ui-testing.md`) | PASS | PASS | R17. The UI is deliberately minimal. |
| G8 | **No silent design or UX decisions**; raise tradeoffs (AGENTS.md "What Not To Do") | PASS (with flags) | PASS (with flags) | Nobody was available to answer, as the user's instructions say. Every decision is recorded in research.md, and the ones most worth checking are marked **[confirm]**. |
| G9 | **Pause and discuss** for security-sensitive code, migrations, and changes across several subsystems (AGENTS.md) | FLAG | FLAG | All three apply. This is **not a violation**, but before implementation is merged it needs a maintainer and security review of R3, R5, R10 to R14, and R19. See the Complexity Tracking table. |
| G10 | **Python rules**: no `Any` without a reason, no SQL built by string formatting, no N+1 queries (`.claude/rules/python.md`) | PASS | PASS | The R5 SQL uses `psycopg2.sql` composition, as `retention.py` does. The scope queries are set-based. |

**Result**: No gate failures. G9 is a required review checkpoint, not an
unjustified violation.

## Project Structure

### Documentation (this feature)

```text
specs/001-compliance-export-ediscovery/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R19
├── data-model.md        # Phase 1: models, state machines, audit event types
├── quickstart.md        # Phase 1: validation scenarios
├── contracts/
│   ├── rest-api.md               # /api/v1/compliance/* + PATCH /realm change
│   ├── webhook-notice.md         # signed completion notice
│   ├── bundle-format.md          # tarball layout, manifest, import
│   └── server-configuration.md   # settings, secrets, zulip.conf, cron, commands
├── checklists/requirements.md    # (from /speckit-specify)
└── tasks.md             # Phase 2 output (/speckit-tasks; not created here)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── compliance.py            # NEW: LegalHold, LegalHoldCustodian, ComplianceCredential,
│   │                            #      ComplianceDestination, ComplianceExport, ComplianceDelivery,
│   │                            #      ComplianceExportSchedule, ComplianceAuditLog
│   ├── realms.py                # + can_manage_compliance_group, REALM_PERMISSION_GROUP_SETTINGS entry
│   └── __init__.py              # re-exports
├── lib/
│   ├── types.py                 # GroupPermissionSetting: allow_user_defined_groups,
│   │                            #   allow_anonymous_group_subgroups, allowed_member_roles
│   ├── user_groups.py           # enforce the new GroupPermissionSetting options
│   ├── retention.py             # clean_archived_data → holds.preserve_held_archived_messages
│   ├── attachments.py           # get_old_unclaimed_attachments excludes held owners
│   ├── export.py                # NON_EXPORTED_TABLES += compliance tables
│   ├── import_realm.py          # --compliance-review mode
│   ├── upload/{base,local,s3}.py  # store/open/delete compliance bundle (private)
│   └── compliance/              # NEW package
│       ├── access.py            # is_compliance_operator, access_compliance_* (realm-scoped lookup)
│       ├── context.py           # ComplianceRequestContext (user, credential_type, credential)
│       ├── audit.py             # log_compliance_event (only writer of ComplianceAuditLog)
│       ├── holds.py             # held user/recipient sets, preserve/split protected transactions
│       ├── scope.py             # in-scope message ID computation (live + archived)
│       ├── exporter.py          # allowlist-based bundle writer + manifest
│       ├── bundle_crypto.py     # HKDF keys, segmented AES-GCM stream encrypt/decrypt
│       ├── network.py           # check_delivery_url (allowlist from zulip.conf)
│       ├── delivery.py          # S3 + webhook delivery, retry/backoff, error-code mapping
│       └── credentials.py       # mint/verify compliance credentials
├── actions/
│   ├── compliance.py            # NEW: do_create_legal_hold, do_release_legal_hold, do_create_compliance_export, …
│   ├── realm_settings.py        # permission change → grant/revoke audit, revoke creds, suspend schedules;
│   │                            #   scrub/delete realm guards
│   ├── users.py                 # do_delete_user_core guard; role→guest / deactivate hooks
│   └── uploads.py               # (uses updated get_old_unclaimed_attachments)
├── views/
│   ├── compliance.py            # NEW: REST endpoints + /compliance/bundles/<token>
│   └── realm.py                 # owner-only check for can_manage_compliance_group
├── decorator.py                 # authenticated_compliance_view
├── worker/compliance_exports.py # NEW queue worker (run_export, deliver)
├── management/commands/
│   ├── process_compliance_exports.py   # NEW
│   ├── list_legal_holds.py             # NEW
│   ├── scrub_realm.py, delete_realm.py # --override-legal-holds
│   └── delete_user.py                  # refuses held custodians
├── migrations/NNNN_compliance_*.py     # tables; realm field (+ backfill); audit trigger
├── openapi/zulip.yaml           # compliance endpoints, realm setting
└── tests/
    ├── test_compliance_permission.py
    ├── test_compliance_holds.py
    ├── test_compliance_preservation.py   # one test per FR-012 removal path (SC-002)
    ├── test_compliance_export.py         # scope, completeness, secrets absent, manifest, import
    ├── test_compliance_delivery.py       # S3 (moto), webhook, SSRF, retries, secret hygiene
    ├── test_compliance_credentials.py
    ├── test_compliance_audit.py          # every FR-040 action × {session, credential} (SC-003)
    └── test_compliance_schedules.py
corporate/views/support.py       # scrub/delete-user actions surface the preservation refusal
zproject/
├── default_settings.py, prod_settings_template.py, dev_settings.py   # COMPLIANCE_* settings
├── computed_settings.py         # compliance_encryption_key secret
└── urls.py                      # rest_path("compliance/…")
scripts/setup/generate_secrets.py  # compliance_encryption_key
puppet/zulip/manifests/
├── app_frontend_base.pp         # compliance_exports queue
└── app_frontend_once.pp         # process-compliance-exports cron
web/
├── src/settings_org.ts, settings_config.ts, group_setting_pill.ts   # permission widget (users only)
├── src/settings_compliance.ts   # NEW: credentials table (create/revoke)
├── templates/settings/compliance_settings.hbs                        # NEW
└── tests/settings_compliance.test.cjs                                # NEW
starlight_help/src/content/docs/
├── compliance-exports.mdx, manage-compliance-permission.mdx          # NEW
└── export-your-organization.mdx      # updated: link + consent/privacy statement (FR-060)
docs/production/compliance-exports.md   # NEW
api_docs/unmerged.d/ZF-*.md             # API changelog
```

**Structure Decision**: The feature goes into Zulip's existing Django
monolith, following its standard layout (`zerver/models`, `lib`,
`actions`, `views`, `worker`, `management/commands`) and the existing web
app under `web/`. The compliance logic is grouped in a new
`zerver/lib/compliance/` package, so the security-sensitive code is
together and easy to review. Changes to existing modules are small hooks
at permanent-removal points and permission checks.

### Planned commit/PR sequence (G3)

The work is split into several PRs. Each PR builds on the previous one,
and each commit passes lint and tests.

1. **Prep (no behavior change)**: Add `allow_user_defined_groups`,
   `allow_anonymous_group_subgroups`, and `allowed_member_roles` to
   `GroupPermissionSetting`, with defaults that keep current behavior,
   plus tests.
2. **Permission (US1)**: The setting, `COMPLIANCE_EXPORTS_ENABLED`, the
   migration and backfill, the owner-only check, the `ComplianceAuditLog`
   model, trigger, and helper, grant and revoke audit entries, OpenAPI,
   the help center page, and the settings widget.
3. **Holds (US2)**: Models, endpoints, and actions. Then **separate
   commits** for each preservation point: vacuum, attachments, user
   scrub guard, and realm scrub/delete guards plus the override flag.
   Each commit includes its SC-002 test.
4. **Export (US3)**: Scope, exporter, crypto, private storage, download
   links, worker, maintenance command, and the `--compliance-review`
   import.
5. **Audit export (US4)**: `GET /compliance/audit_log` and full SC-003
   coverage tests.
6. **Delivery (US5)**: Network check, destinations, S3 and webhook
   delivery, and retries.
7. **Credentials and schedules (US6)**: Credentials, the auth decorator,
   the settings panel, schedules, and suspension hooks.
8. **Docs**: Production documentation, final help-center work, and the
   privacy statement (this can be folded into each PR above where it
   belongs).

## Complexity Tracking

> There are no constitution violations. The rows below record G9
> review checkpoints and choices that add complexity beyond the simplest
> option, with the reason for each.

| Item | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Separate `ComplianceAuditLog` table instead of `RealmAuditLog` | It keeps matter IDs and custodian lists out of ordinary realm exports and push-bouncer uploads, and allows immutability enforced by the database | Reusing `RealmAuditLog` would leak confidential matter data through `export.py` (R11) |
| A separate exporter instead of reusing `do_export_realm` | It allowlists fields to guarantee FR-025, and computes scope by access period | Filtering a full realm export excludes secrets by blocklist and has no scoping (R8) |
| Application-level bundle encryption | Gives the same encryption at rest on local and S3 backends (FR-029) | Storage-backend encryption isn't available on local disk (R12) |
| New queue `compliance_exports` | Keeps exports that run for hours from delaying ordinary realm exports and Slack imports | Sharing `deferred_work_high_latency` delays existing jobs (R15) |
| New `GroupPermissionSetting` options | The only way to guarantee owner-only membership changes (FR-003) without patching every group-membership path | Allowing named groups lets non-owners grant compliance access (R3) |
| **G9: security-sensitive, migrations, cross-subsystem** | This is inherent to the feature: access to private DMs, retention changes, and outgoing network calls | Can't be avoided. Mitigated by the [confirm] flags, a dedicated security review (SC-008), and PRs split by story |

## Post-Design Constitution Re-check

After Phase 1 (data-model, contracts, quickstart), every gate G1 to G8
and G10 still passes. G9 remains a required discussion checkpoint. The
design added no new dependencies, and it keeps deletion behavior
unchanged for users. Every spec requirement maps to a design element:

| Requirements | Design |
|---|---|
| FR-001–007, FR-061 | R2, R3; data-model §1; rest-api "Permission setting" |
| FR-010–017 | R4–R6; data-model §2–4; rest-api "Legal holds"; server-configuration commands |
| FR-020–029 | R7–R9, R12, R13; data-model §7; bundle-format |
| FR-030–037 | R14, R15; data-model §6, §8, §9; webhook-notice |
| FR-038–039a | R13, R16; rest-api "Exports" |
| FR-040–044 | R11; data-model §10; rest-api "Audit trail" |
| FR-050–052 | R10; data-model §5; rest-api "Automation credentials" |
| FR-060 | R18 |
