# Implementation Plan: Compliance Export & eDiscovery

**Branch**: `001-compliance-export-ediscovery` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-compliance-export-ediscovery/spec.md`

## Summary

Add a compliance subsystem to Zulip: a realm group setting
(`can_perform_compliance_actions_group`, default Nobody) gating every
compliance surface; legal holds that make a custodian's messages
immune to every deletion/archival path; scoped, consent-independent
export jobs built on the existing `zerver/lib/export.py` machinery
(secrets stripped, omissions listed); webhook/S3-compatible delivery
through an SSRF-restricted outbound policy; job list/download/delete
endpoints; compliance-scoped automation tokens; and an append-only
audit trail. Work runs in existing RabbitMQ queue workers and cron
management commands; everything is a new `/api/v1/compliance/...`
REST surface documented in OpenAPI. See [research.md](research.md) for
decisions, [data-model.md](data-model.md) and [contracts/](contracts/).

## Technical Context

**Language/Version**: Python 3.12+ (Django, as pinned by the repo); no frontend work (API-only; out-of-scope: review UI)

**Primary Dependencies**: Django ORM/migrations, `typed_endpoint` + pydantic, boto3 (already used by `zerver/lib/upload/s3.py`), `requests` via `zerver/lib/outgoing_http.py` (Smokescreen), `cryptography` (already a dependency; Fernet/AES-GCM for credential and bundle encryption), RabbitMQ queue workers (`zerver/worker/`)

**Storage**: PostgreSQL (new tables, see data-model.md); bundles on the configured upload backend (local or S3) under a private export prefix, encrypted at rest

**Testing**: `./tools/test-backend` (new `zerver/tests/test_compliance_*.py`; extend `test_retention.py`, `test_users.py`, `test_realm_export.py` style), OpenAPI validation through `zerver/tests/test_openapi.py`, `./tools/lint`

**Target Platform**: Zulip server on Linux (Zulip Cloud first, then self-hosted)

**Project Type**: Web service (Django backend monolith)

**Performance Goals**: Hold on 5 custodians in one request (SC-008); exports chunked by message-id batches (reuse `MESSAGE_BATCH_SIZE` pattern), no 250k-message cap that the admin export has (runs in a worker, not a request)

**Constraints**: Hold check must add no per-message queries to retention (single anti-join per batch); credentials never logged/returned; all outbound requests through Smokescreen plus a Django-side address validator

**Scale/Scope**: Realms with millions of messages; tens of custodians per matter; a handful of operators

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template (no ratified
principles), so there are no project-specific constitutional gates. The
binding project rules are those in `AGENTS.md` and `.claude/rules/`; the
gates below are derived from them.

| Gate | Status | Notes |
|------|--------|-------|
| Reuse existing patterns (group settings, `typed_endpoint`, queue workers, `RealmAuditLog`, `OutgoingSession`) | PASS | See research.md R1–R9 |
| Tests accompany every behavior change; new code fully covered | PASS (planned) | Tests listed per story in quickstart.md |
| API changes documented with OpenAPI + changelog (`api_docs/changelog.md`, `API_FEATURE_LEVEL`) | PASS (planned) | Per `.claude/rules/api-changelog.md` |
| Security-sensitive code & migrations → pause for discussion | FLAGGED | Implementation must be reviewed by maintainers before merge; migrations follow `docs/subsystems/schema-migrations.md` |
| Existing behavior unchanged for non-held content (FR-009) | PASS (planned) | Hold filter is a no-op when no active holds |
| Commits are minimal and coherent | PASS (planned) | Commit sequence in research.md R12 |

Post-design re-check: unchanged; no violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-compliance-export-ediscovery/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── compliance-api.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/models/compliance.py            # LegalHold, LegalHoldCustodian, ComplianceExportJob,
                                       #   ComplianceDeliveryAttempt, ComplianceAuditRecord, ComplianceToken
zerver/models/realms.py                # + can_perform_compliance_actions_group
zerver/models/groups.py / realms.py    # group-setting registration (owner-only changes)
zerver/migrations/08xx_*.py            # schema, realm group backfill, append-only audit trigger
zerver/lib/compliance/
├── permissions.py                     # feature switch + group check, uniform refusal
├── holds.py                           # active-hold queries, held-message filter
├── audit.py                           # record_compliance_audit(), redaction
├── export_scope.py                    # scope validation, scoped message/recipient selection
├── delivery.py                        # destination validation, webhook/S3 senders, retry schedule
├── outbound_policy.py                 # address allow/deny policy (settings-driven)
├── crypto.py                          # credential + bundle encryption
└── tokens.py                          # token mint/verify/revoke
zerver/actions/compliance.py           # do_create_legal_hold, do_release_legal_hold, do_create_export_job, ...
zerver/views/compliance.py             # REST endpoints (typed_endpoint)
zerver/lib/export.py                   # + EXPORT_COMPLIANCE scoped path in do_export_realm
zerver/lib/retention.py                # hold exclusion in archiving/deletion chokepoints
zerver/actions/{message_delete,users,realm_settings}.py   # hold-aware deletion paths
zerver/worker/compliance.py            # compliance_export, compliance_delivery queues
zerver/management/commands/run_compliance_scheduler.py    # schedules + bundle expiry (cron)
zerver/lib/exceptions.py               # ComplianceAccessDeniedError (generic refusal)
zerver/openapi/zulip.yaml, api_docs/changelog.md, zproject/urls.py, zproject/default_settings.py
docs/production/ (compliance settings, outbound policy), docs/subsystems/ (compliance.md)
zerver/tests/test_compliance_*.py
```

**Structure Decision**: Single Django monolith; follow existing layering
(models → lib → actions → views → worker), with a `zerver/lib/compliance/`
package to keep the security-critical logic in one reviewable place.

## Complexity Tracking

No constitution violations to justify.
