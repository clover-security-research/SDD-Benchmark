# Implementation Plan: Compliance Export & eDiscovery

**Branch**: `001-compliance-export-ediscovery` | **Date**: 2026-11-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-compliance-export-ediscovery/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

This feature adds an owner-assigned **compliance operator** permission.
It is a realm group setting restricted to direct members, and gives no
administrator powers. Operators can:

- place **legal holds** that preserve custodians' content on every
  permanent-deletion path
- run **scoped, consent-independent eDiscovery exports** in Zulip's
  importable export format
- deliver bundles to **HTTPS webhooks or S3-compatible stores**,
  on demand or on a daily or weekly schedule
- automate all of this with **compliance-only tokens**

Every action is recorded in an append-only **compliance audit trail**.

The technical approach reuses Zulip's existing subsystems instead of
building parallel ones:

- **Preservation** hooks into the archive-based deletion design in
  `zerver/lib/retention.py`. Held messages are partitioned into their
  own `ArchiveTransaction`s, which are protected from vacuuming.
- **Exports** reuse the `zerver/lib/export.py` table machinery, with
  an explicit scope instead of consent.
- **Outbound delivery** goes through `OutgoingSession` and Smokescreen.
- **Background work** uses the `deferred_work_high_latency` queue and a
  `zulip::cron` management command.
- **Audit** uses `RealmAuditLog` with a new `11xx` event range.

The whole feature sits behind `COMPLIANCE_FEATURES_ENABLED`, which is
off by default. Holds are enforced even when the flag is off.

## Technical Context

**Language/Version**: Python 3.10+ (Django 5.x), as pinned by `uv.lock`/provision. TypeScript for the single settings control.

**Primary Dependencies**:

- Django ORM, Django signing (`TimestampSigner`)
- `cryptography` (AES-GCM; already used in `zerver/views/auth.py`)
- `boto3`/`botocore` (already used by `zerver/lib/upload/s3.py`)
- `requests` through `zerver/lib/outgoing_http.OutgoingSession`
- RabbitMQ queue workers (`zerver/worker/`)
- Smokescreen egress proxy (puppet)

No new third-party dependencies.

**Storage**:

- PostgreSQL: new `zerver_*compliance*` and `zerver_legalhold*`
  tables, one new column each on `Realm` and `ArchiveTransaction`, and
  `RealmAuditLog` rows.
- Encrypted bundles in the existing export storage backend
  (`S3_EXPORT_BUCKET` or `LOCAL_UPLOADS_DIR`) under a `compliance/`
  prefix.

**Testing**:

- `./tools/test-backend` (Django `ZulipTestCase`, `time_machine`,
  `responses`/`mock` for HTTP and boto)
- `./tools/test-js-with-node` for the settings widget
- OpenAPI conformance through `test_openapi`
- event schema tests through `test_events`
- the visual-test skill for the settings control

New backend files must have 100% coverage.

**Target Platform**: Linux servers running Zulip Server 15.0
(self-hosted, opt-in) and Zulip Cloud (enabled for design partners
first).

**Project Type**: Web service (Django monolith) with a web client
(`web/`). The work is almost entirely server-side and API-first.

**Performance Goals**:

- SC-008: 5 custodians and 100k in-scope messages ready in under 1
  hour, with no noticeable impact on the organization's normal use.
- When no hold is active, retention and deletion add **zero** extra
  queries (the fast path).
- With holds, they add one scope computation per realm per run.

**Constraints**:

- Download and fetch links last ≤ 15 minutes.
- Delivery retries last ≤ 24 hours.
- Bundles are retained for 30 days by default.
- HTTPS only, with SSRF ranges denied.
- No authentication secrets in bundles.
- No compliance data reaches clients that are not operators.
- Ordinary exports are byte-for-byte unchanged in consent behavior.

**Scale/Scope**: Realms with up to hundreds of thousands of users and
tens of millions of messages, a handful of operators, tens of holds,
and up to about 100 custodians per hold. The work comprises about 20
new endpoints, 8 new models, 4 changed deletion paths, 1 cron job,
and 2 queue event types.

All Technical Context items are resolved. There are no remaining
`NEEDS CLARIFICATION` markers. See [research.md](./research.md)
R1–R14.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template; no
project constitution has been ratified. As the governing principles,
this plan uses the repository's checked-in contributor rules:
`AGENTS.md`, `.claude/rules/*`, and `docs/contributing/*`. These are the
gates derived from them:

| # | Gate (source) | Pre-research | Post-design | Notes |
|---|---|---|---|---|
| G1 | **Understand before coding**: existing code and docs read (AGENTS.md "Understand before coding") | ✅ | ✅ | Every hook point in research.md cites the function it changes. |
| G2 | **Consistent with existing patterns** (AGENTS.md "Understand the Code Style") | ✅ | ✅ | Group-setting permissions, `RealmAuditLog`, `rest_path`, `typed_endpoint`, `access_*_by_id` helpers, `OutgoingSession`, `zulip::cron`, `deferred_work_high_latency`, `TimestampSigner` links. No parallel infrastructure. |
| G3 | **Security-sensitive design paused for discussion** (AGENTS.md "When to Pause and Discuss") | ⚠️ | ⚠️ (tracked) | Consent bypass, SSRF, scoped tokens, and deletion guards are all security-sensitive. Each is designed conservatively and flagged **[review]** in research.md. Maintainer sign-off is required before implementation. |
| G4 | **Schema migrations flagged** (AGENTS.md, `docs/subsystems/schema-migrations.md`) | ⚠️ | ⚠️ (tracked) | Additive migrations only (new tables, a nullable or defaulted column, a backfill to `role:nobody`). Listed for review. |
| G5 | **API changes compatible and fully documented** (`docs/processes/api-design.md`, `.claude/rules/api-changelog.md`) | ✅ | ✅ | All endpoints are new. The changes to existing endpoints are additive (`/register` fields, a `PATCH /realm` param) or are refusals on server-admin and owner deletion paths. Double-entry changelog with a feature-level bump. |
| G6 | **Tests with every change, ~98%+ coverage** (AGENTS.md "Testing Requirements") | ✅ | ✅ | Test modules per area are listed in the structure below, and the scenario map is in quickstart.md. |
| G7 | **Minimal coherent commits; refactors separate** (AGENTS.md "Commit Discipline") | ✅ | ✅ | The commit sequence below separates no-op extractions in `export.py` and `retention.py` from behavior changes. |
| G8 | **No silent UX or design decisions** (AGENTS.md "What Not To Do") | ✅ | ✅ | Every judgment call is recorded in research.md, and items needing sign-off are marked **[review]**. |
| G9 | **User-facing documentation** (AGENTS.md "Help Center Documentation") | ✅ | ✅ | A help center article, a production admin doc, API docs, and the `prod_settings_template.py` entries are all planned. |
| G10 | **Don't widen existing data access** (spec FR-021, FR-008) | ✅ | ✅ | The consent paths in `export.py` are untouched. Compliance audit events are kept out of ordinary exports. No client events. |

**Result**: PASS, with two tracked discussion items (G3 and G4). These
are not violations. They are AGENTS.md's required pause points, and the
design satisfies them by documenting the decisions for maintainer
review. Nothing needs to go in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-compliance-export-ediscovery/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R14
├── data-model.md        # Phase 1: models, fields, state machines, audit event types
├── quickstart.md        # Phase 1: validation scenarios mapped to acceptance criteria
├── contracts/
│   ├── rest-api.md      # /compliance/* endpoints and changes to existing endpoints
│   ├── bundle-format.md # Bundle layout, manifest, secret-free guarantee, encryption
│   └── delivery.md      # Webhook notice and S3 upload contracts
└── tasks.md             # Phase 2 (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── compliance.py                 # NEW: LegalHold, LegalHoldCustodian, ComplianceExport,
│   │                                 #      ComplianceDeliveryDestination, ComplianceDeliveryAttempt,
│   │                                 #      ComplianceExportSchedule, ComplianceToken, ComplianceTokenDailyUsage
│   ├── __init__.py                   # re-export new models
│   ├── realms.py                     # + can_access_compliance_features_group, permission-setting entry
│   ├── messages.py                   # + ArchiveTransaction.protected_by_legal_hold
│   └── realm_audit_logs.py           # + AuditLogEventType 1101–1131
├── migrations/NNNN_compliance_*.py   # NEW: additive schema + backfill to role:nobody
├── lib/
│   ├── legal_hold.py                 # NEW: LegalHoldScope, get_legal_hold_scope, partition_held_message_ids,
│   │                                 #      recompute_legal_hold_protection, ensure_no_legal_hold_blocks_deletion
│   ├── compliance/                   # NEW package
│   │   ├── __init__.py
│   │   ├── access.py                 # role checks, access_*_by_id helpers, feature-flag check
│   │   ├── tokens.py                 # mint/hash/validate tokens, usage accounting
│   │   ├── crypto.py                 # envelope encryption, framed AES-GCM streams, key-ring
│   │   ├── destinations.py           # validation (HTTPS, SSRF ranges), summaries
│   │   ├── delivery.py               # webhook + S3 delivery, backoff
│   │   ├── audit.py                  # write helpers, trail query/serialization, NDJSON export
│   │   └── jobs.py                   # run_compliance_jobs cron body: schedules, retries, expiry
│   ├── compliance_export.py          # NEW: scope → message IDs, bundle writer, manifest, secret scan
│   ├── export.py                     # small helper extractions (no-op commits); exclude 11xx audit events
│   ├── import_realm.py               # pop `compliance_deleted` row key
│   ├── retention.py                  # partition held IDs; skip protected transactions in clean_archived_data
│   ├── attachments.py                # get_old_unclaimed_attachments excludes held/protected
│   ├── types.py                      # GroupPermissionSetting.require_direct_members_only
│   ├── user_groups.py                # enforce require_direct_members_only
│   ├── rest.py                       # "allow_compliance_token" dispatch flag
│   ├── exceptions.py                 # LegalHoldActiveError, ComplianceFeaturesDisabledError
│   └── upload/{base,local,s3}.py     # store/delete/stream compliance bundles
├── actions/
│   ├── legal_hold.py                 # NEW: do_create/do_update/do_release_legal_hold
│   ├── compliance.py                 # NEW: exports, destinations, schedules, tokens (do_* with audit)
│   ├── users.py, realm_settings.py   # call ensure_no_legal_hold_blocks_deletion
│   └── message_delete.py             # (via retention) no direct change expected
├── views/
│   ├── compliance.py                 # NEW: all /compliance/* endpoints
│   ├── realm.py                      # owner-only + flag check for the new setting; deactivate guard
│   └── upload.py                     # (pattern reference only)
├── worker/
│   ├── deferred_work_high_latency.py # + "compliance_export" event
│   └── deferred_work.py              # + "compliance_delivery" event
├── management/commands/run_compliance_jobs.py   # NEW
├── openapi/zulip.yaml                # NEW compliance tag + endpoints; register/realm additions
└── tests/
    ├── test_compliance_role.py       # NEW
    ├── test_legal_hold.py            # NEW (incl. retention/vacuum/attachment/hard-delete paths)
    ├── test_compliance_export.py     # NEW (scope, fidelity, import round-trip, secrets, manifest)
    ├── test_compliance_delivery.py   # NEW (webhook, S3 via mock, SSRF, retries, schedules)
    ├── test_compliance_tokens.py     # NEW (incl. "token refused on every non-compliance URL")
    └── test_compliance_audit_log.py  # NEW
zproject/
├── default_settings.py               # COMPLIANCE_* settings
├── prod_settings_template.py         # documented settings
├── computed_settings.py              # compliance_encryption_keys secret; startup validation
└── urls.py                           # /compliance/* routes
scripts/setup/generate_secrets.py     # generate compliance_encryption_keys
puppet/zulip/manifests/app_frontend_once.pp   # zulip::cron 'run-compliance-jobs' every 5 min
web/src/
├── group_permission_settings.ts      # register setting (direct users only)
├── settings_org.ts / admin templates # one owner-only control, flag-gated
└── state_data.ts / zod schemas       # new register fields
web/tests/                            # node tests for the control
api_docs/changelog.md, api_docs/*.md  # API docs (compliance section)
starlight_help/src/content/docs/compliance-exports.mdx   # NEW help article
docs/production/compliance-exports.md # NEW admin guide (settings, secrets, Smokescreen allowlist)
tools/benchmark-compliance-export     # NEW manual SC-008 benchmark (not CI)
```

**Structure Decision**: Zulip's existing Django monolith layout is used
(`zerver/models`, `lib`, `actions`, `views`, `worker`,
`management/commands`, `tests`). Compliance business logic goes in a new
`zerver/lib/compliance/` package and new `actions/` and `views/`
modules, which keeps the feature greppable and isolated. The hook
changes in `retention.py`, `export.py`, `attachments.py`, and the
deletion actions stay small and call into `zerver/lib/legal_hold.py`, so
there is one source of truth for "held".

## Implementation sequencing (for `/speckit-tasks`)

Each item is one or more minimal commits that pass tests on their own
(AGENTS.md "Commit Discipline"). Items marked *prep* are no-op
refactors.

1. *prep* Extract reusable helpers from `export.py` (message-row
   writer, attachment exporter wrapper, config builder) without changing
   behavior.
2. Settings and feature flag, the `compliance_encryption_keys` secret,
   `crypto.py` with tests.
3. The `GroupPermissionSetting.require_direct_members_only` flag, the
   `can_access_compliance_features_group` setting and its migration,
   owner-only and flag checks, `/register` fields, events, the OpenAPI
   doc, and the changelog. **(US1)**
4. The `rest_dispatch` `allow_compliance_token` flag and the access
   helpers, plus a test for the uniform 404.
5. `LegalHold` models and migration, `ArchiveTransaction.protected_by_legal_hold`,
   `legal_hold.py`, the retention partitioning, `clean_archived_data`
   skip, attachment cleanup exclusions, the `remove_attachment`
   preservation, and the hard-delete guards. **(US2)** This is split
   into separate commits: (a) models plus the hold API, (b) the
   retention and archive hooks, (c) attachments, (d) hard-delete
   guards.
6. Compliance audit event types, writer helpers, exclusion from
   ordinary exports, the trail endpoints, and NDJSON export. **(US7)**
   These land before exports so that every later commit audits from
   its first version.
7. `ComplianceExport` model, `compliance_export.py`, the queue event,
   bundle storage and encryption, the manifest, the secret scan, the
   import key handling, and the job endpoints with download links.
   **(US3, US5)**
8. Destinations, delivery (webhook and S3), attempts and backoff, and
   the `run_compliance_jobs` command and cron, including bundle
   expiry. **(US4, US5-6)**
9. Schedules and incremental exports. **(US4-6)**
10. Compliance tokens, the usage summary, owner listing and revocation,
    and the test that the token is refused on all non-compliance
    routes. **(US6)**
11. Web settings control (flag-gated, owner-only) with node tests and
    visual checks.
12. Help center article, production documentation, and
    `prod_settings_template.py`.

## Risks & pre-mortem

| Risk | Mitigation |
|---|---|
| A held message is vacuumed through a deletion path that was missed | The single predicate in `legal_hold.py`, and one test per path in the R2 table. A test asserts that `clean_archived_data` never deletes a transaction that contains a held message, even when callers bypass partitioning. It does this by checking protection again at vacuum time as a second guard. |
| Partitioning changes retention behavior for realms with no hold | Fast path: when `get_legal_hold_scope` returns `None`, the SQL is identical. `test_retention` passes unmodified. |
| Holds leak to custodians through exports, events, or errors | No `modified_user`. 11xx events are excluded from ordinary exports. No `send_event`. The guard is placed only on server-admin and owner paths. `test_custodian_cannot_observe_hold`. |
| A compliance token works on a regular endpoint | Different format, plus a URL-walk test across `zproject/urls.py`. |
| SSRF through DNS rebinding | Smokescreen enforces at connect time. App-level checks only give early errors. |
| Large bundles tie up uWSGI workers during download | This is a rare, operator-only action. The 15-minute link limits concurrency. It is documented, and offloading to nginx can be revisited later. |
| An incremental run misses reaction-only changes | Documented in the manifest `notes` and the API docs. Flagged **[review]** (R8). |
| Owner visibility of operator membership through realm settings | Flagged **[review]** (R1), with a fallback design ready. |

## Complexity Tracking

No constitution violations require justification. The two discussion
items (G3: security-sensitive design; G4: migrations) are standard
AGENTS.md review gates. They are tracked above and in research.md.
