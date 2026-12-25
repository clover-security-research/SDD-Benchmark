# Implementation Plan: Compliance Export & eDiscovery

**Branch**: `001-compliance-export-ediscovery` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-compliance-export-ediscovery/spec.md`

## Summary

Add a compliance subsystem to the Zulip server: a realm-level
`can_manage_compliance_group` operator group (empty by default, owner-assignable
only), legal holds enforced at the message-archiving choke point, a scoped
"full without consent" export built by extending `zerver/lib/export.py`
(`do_export_realm`) rather than forking it, background export and delivery
workers (webhook / S3-compatible) with SSRF policy, org-scoped job and download
APIs, scoped compliance tokens, and an immutable compliance audit table.
Everything is gated by a server setting. The surface is API-only (no new web-app
UI); owners assign the group through the existing group-setting API. Approach
details and rejected alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 (Django, mypy-checked); OpenAPI YAML for API docs; no TypeScript changes for the core scope

**Primary Dependencies**: Django, boto3 (existing S3 code), `cryptography` (already a dependency), existing RabbitMQ queue workers (`zerver/worker/`), existing Smokescreen outgoing proxy settings

**Storage**: PostgreSQL (new tables in a new `zerver/models/compliance.py`, one migration; plus a DB trigger for audit immutability); export bundles in the existing export bucket / local uploads via `zerver/lib/upload`

**Testing**: `./tools/test-backend` (Django test case style per `.claude/rules/testing.md`), `test_openapi`/API-docs tests, `./tools/lint` incl. mypy; 100% backend coverage expected

**Target Platform**: Linux Zulip server (self-hosted 15.0, then Zulip Cloud)

**Project Type**: Web service (Django backend; REST API; background workers)

**Performance Goals**: Exports chunked (message batches via existing `MESSAGE_BATCH_SIZE`-style batching and the existing multi-process partial-file export); hold check must add at most one indexed query per archive batch

**Constraints**: No change to deletion/retention behavior for non-held users (FR-008); no secrets in bundles/responses/logs/audit (FR-017, FR-024); uniform 404-style denial across orgs (FR-029); every commit passes tests independently

**Scale/Scope**: Orgs up to millions of messages; tens of custodians per hold; handful of operators

## Constitution Check

`.specify/memory/constitution.md` is the unfilled Spec Kit template; no
principles are ratified, so there are no project-specific gates to evaluate.
The binding de facto rules are `AGENTS.md` and `.claude/rules/*`. Gate result,
evaluated against those:

| Rule | Status |
|---|---|
| Understand existing code; reuse not fork (export, retention, queue, audit) | Pass — reuse `do_export_realm`, `move_messages_to_archive`, queue workers |
| Security-sensitive / migration / API change → pause and discuss | Flagged: this plan *is* the proposal; migrations, security design and API shape need maintainer review before implementation (recorded in research.md R-13) |
| Minimal coherent commits, tests with code | Pass — commit sequence in research.md R-12 |
| API changes via double-entry changelog (`api_docs/unmerged.d/ZF-*.md`, OpenAPI) | Planned |
| Help-center review for user-facing changes | Planned (admin article; see research.md R-11) |
| No silent design/UX decisions | Decisions are recorded in research.md with alternatives |

Post-design re-check (after Phase 1): still pass; no Complexity Tracking entries
needed beyond the new tables, which the spec's entities require.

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
zerver/models/compliance.py             # ComplianceHold, HoldCustodian, ComplianceExportJob,
                                        # ComplianceDestination, ComplianceToken, ComplianceAuditEntry
zerver/models/realms.py                 # can_manage_compliance_group (GroupPermissionSetting)
zerver/migrations/08xx_compliance_*.py  # tables, realm setting, audit immutability trigger
zerver/lib/compliance/
├── permissions.py                      # require_compliance_operator, uniform denial
├── holds.py                            # held-message query used by retention/deletion
├── audit.py                            # record_compliance_audit (incl. denials)
├── scope.py                            # scope validation + message selection
├── destinations.py                     # SSRF policy, credential encryption
├── delivery.py                         # webhook + S3-compatible delivery, backoff
└── tokens.py                           # mint/verify/revoke scoped tokens
zerver/actions/compliance.py            # do_create_hold, do_release_hold, do_create_export, ...
zerver/lib/export.py                    # extend: compliance export type + scope filter
zerver/lib/retention.py                 # exclude held messages (move_messages_to_archive,
                                        #   archive queries, clean_archived_data)
zerver/actions/users.py                 # block do_delete_user* for held custodians
zerver/views/compliance.py              # holds, exports, download, tokens, audit endpoints
zerver/worker/compliance_export.py      # export + delivery workers (new queues)
zerver/management/commands/run_compliance_schedules.py   # cron: scheduled exports, delivery retries, bundle expiry
zproject/default_settings.py            # ZULIP_COMPLIANCE_EXPORT_ENABLED, approved internal endpoints, retention
zproject/urls.py                        # routes
zerver/openapi/zulip.yaml, api_docs/unmerged.d/ZF-*.md
starlight_help/src/content/docs/        # admin article for compliance operators
docs/production/                        # server-operator settings and approved endpoints
zerver/tests/test_compliance_*.py       # holds, export, delivery, tokens, audit, permissions
```

**Structure Decision**: Single Django project, following existing layering:
models → `zerver/lib` → `zerver/actions` → `zerver/views`, workers in
`zerver/worker`. Compliance helpers are grouped in `zerver/lib/compliance/` to
keep security-sensitive code in one reviewable place.

## Complexity Tracking

No constitution violations. New tables are required by the spec's key entities.
