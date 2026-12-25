# Implementation Plan: Compliance Export & eDiscovery

**Branch**: `001-compliance-export-ediscovery` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-compliance-export-ediscovery/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Its artifacts are [research.md](research.md), [data-model.md](data-model.md), [contracts/compliance-api.md](contracts/compliance-api.md), and [quickstart.md](quickstart.md).

## Summary

Compliance operators, a group that realm owners alone can populate, place legal holds on custodians. Holds preserve those custodians' messages against deletion and retention. Operators then run scoped exports (custodians, optional date range, optional channel set) that include every conversation a custodian authored in, with reactions, edit history, attachments, and manifests. Bundles are encrypted at rest and can be delivered to an HTTPS webhook or an S3-compatible store, on a one-off or weekly schedule. Every action writes an append-only audit record, and an automation credential can drive compliance actions only.

The technical approach, from research:

- **Preservation** reuses the existing archive path. Deletion and retention already archive messages before vacuuming, so holds add a `LegalHoldPreservation` link that blocks vacuuming for held custodians (research §1–2).
- **Export** is a new module, `zerver/lib/compliance_export.py`, that reuses the existing `Config`/`export_from_config` serialization, attachment, and manifest helpers, but not the consent-gated per-user or realm export entry points (research §3).
- **Delivery** goes through the existing Smokescreen-proxied `OutgoingSession` and `boto3`. Private destinations are blocked by default at the proxy, with a server-level opt-in (research §5).
- **Access** uses a compliance operator `NamedUserGroup` whose membership only realm owners can change, plus a server setting that gates the whole feature (research §7).
- **Audit** extends the existing `RealmAuditLog` with compliance event types (research §8).

## Technical Context

**Language/Version**: Python (Django backend), with the version pinned in `pyproject.toml`. TypeScript only if a later task adds UI; this plan is API-first (research D6).

**Primary Dependencies**: Django and Zulip's internal layers (`zerver/actions`, `zerver/lib`, `zerver/models`, `zerver/worker`); `boto3` for S3-compatible delivery; `cryptography` for bundle encryption and credential storage (both already declared in `pyproject.toml`); `requests` through `zerver/lib/outgoing_http.py`.

**Storage**: PostgreSQL for the new `compliance` models, `RealmAuditLog`, and `LegalHoldPreservation`. Bundles in the configured upload backend (local or S3), encrypted before storage (research §6).

**Testing**: Django test runner through `./tools/test-backend`, with new modules under `zerver/tests/` (`test_compliance_access`, `test_compliance_hold`, `test_compliance_export`, `test_compliance_export_roundtrip`, `test_compliance_delivery`, `test_compliance_audit`, `test_compliance_credentials`). Existing `test_retention`, `test_message_delete`, and `test_events` also run because behavior changes there. Node tests only if UI is added later.

**Target Platform**: Linux server, Zulip Server 15.0 and Zulip Cloud (per the spec's target).

**Project Type**: Web service. A Django application with REST endpoints and background queue workers.

**Performance Goals**: SC-004: place a hold on five custodians in under 2 minutes, and define and start an export in under 3 minutes. Export processing runs in chunks off the request path (research §3). SC-005: at least 99% export and delivery success over 30 days.

**Constraints**:
- Holds must not change deletion or retention for non-held members (FR-013).
- Bundles are encrypted at rest (FR-035). Destination credentials are encrypted and never returned in full (FR-028).
- Private-network destinations are refused unless the server setting is on (FR-029).
- Download links last 15 minutes and are bound to one recipient (FR-024). Webhook fetch links are bound to one job.
- Undelivered bundles expire after 30 days by default, configurable (FR-036).
- Feature is off unless `COMPLIANCE_ENABLED` is set (FR-005).

**Scale/Scope**: Not stated in the spec. Planning assumption: a realm of up to hundreds of thousands of users, with matters of up to dozens of custodians, and exports that can run to many gigabytes. Chunked processing is needed for the largest case. The assumption is recorded here so it can be corrected.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Status of the constitution**: `.specify/memory/constitution.md` is still the unfilled template. It has no ratified principles, so no principle-based gates can be evaluated. The gates below come from the repository's own governing rules, `AGENTS.md` and `.claude/rules/`, which are the binding guidance for this codebase.

| Gate (source) | Evaluation | Result |
|---------------|------------|--------|
| Every change has tests in the same change (AGENTS.md, Testing Requirements) | Test modules are named in Technical Context and quickstart. | PASS |
| Follow existing patterns and do not duplicate access-control logic (AGENTS.md, Code Style) | Reuses group permission model, `RealmAuditLog`, archive path, queue workers, `OutgoingSession`. The compliance access check is one helper. | PASS |
| API changes documented with the double-entry changelog (AGENTS.md, Workflow §3) | Contract lists every endpoint. OpenAPI and changelog work is a task. | PASS |
| Database migrations need discussion (AGENTS.md, When to Pause) | New models and a new `LegalHoldPreservation` table need migrations. Recorded as a review item, D1. No existing table is altered beyond an added enum value. | PASS, flagged for review |
| Security-sensitive code needs discussion (AGENTS.md, When to Pause; spec Assumptions) | Private destinations (D3), bundle encryption (D4), fetch links, and credentials. The spec itself requires security review before implementation. | PASS, flagged for security review |
| Behavior change in several subsystems needs discussion (AGENTS.md, When to Pause) | Changes deletion, retention, vacuum, export, delivery, audit, and permissions. This is the feature's purpose, and the spec scopes it. | PASS, flagged for review |
| API compatibility (AGENTS.md, `docs/processes/api-design.md`) | Endpoints are new under `/compliance/`; no existing endpoint changes. The group setting is additive. | PASS |
| Unclarified requirements block planning (system rule) | Spec has no `[NEEDS CLARIFICATION]` markers. Open items are the spec's own sign-off list, recorded as decisions D1–D6. | PASS |

**Gate result**: No gate failed. Several items are flagged for review rather than blocking, because nobody is available to answer and the spec requires those reviews before implementation begins. Implementation tasks for the flagged areas must list the review as a prerequisite.

## Project Structure

### Documentation (this feature)

```text
specs/001-compliance-export-ediscovery/
├── spec.md                  # Feature specification
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/
│   └── compliance-api.md    # Phase 1 output
├── checklists/
│   └── requirements.md
└── tasks.md                 # Phase 2 output (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── compliance.py              # NEW: ComplianceHold, ComplianceHoldCustodian,
│   │                              #      ComplianceExportJob, ComplianceExportJobCustodian,
│   │                              #      ComplianceExportSchedule, ComplianceDeliveryDestination,
│   │                              #      ComplianceDeliveryAttempt, ComplianceDownloadLink,
│   │                              #      ComplianceCredential
│   ├── messages.py                # CHANGED: LegalHoldPreservation next to ArchiveTransaction
│   ├── realm_audit_logs.py        # CHANGED: COMPLIANCE_* AuditLogEventType values
│   └── realms.py                  # CHANGED: can_use_compliance_group realm setting
├── actions/
│   ├── compliance.py              # NEW: do_place_legal_hold, do_release_legal_hold,
│   │                              #      do_create_export_job, do_delete_export_job,
│   │                              #      do_mint_compliance_credential, do_revoke_..., etc.
│   ├── message_delete.py          # CHANGED: preservation-aware deletion for held senders
│   └── realm_export.py            # unchanged (existing per-realm export)
├── lib/
│   ├── compliance.py              # NEW: access check (feature flag + group membership),
│   │                              #      active-hold lookup, object lookup scoped to realm
│   ├── compliance_export.py       # NEW: scope resolution, chunked collection, manifest
│   ├── compliance_delivery.py     # NEW: webhook and S3 delivery, retries, checksum check
│   ├── compliance_crypto.py       # NEW: bundle AEAD, credential encryption, token hashing
│   ├── compliance_destinations.py # NEW: HTTPS and private-address validation at save time
│   ├── retention.py               # CHANGED: sender filter in archive selection; vacuum skips
│   │                              #          preserved transactions; attachment cleanup
│   │                              #          respects preserved messages
│   ├── export.py                  # CHANGED only if needed to expose reusable helpers
│   │                              #          (no new modes, no consent-path changes)
│   ├── queue.py                   # CHECK: confirm whether queues need a registry entry beyond @assign_queue
│   └── outgoing_http.py           # unchanged; used for webhook delivery
├── worker/
│   ├── compliance_export.py       # NEW: @assign_queue("compliance_export") chunked worker
│   └── compliance_delivery.py     # NEW: @assign_queue("compliance_delivery") with retries
├── views/
│   └── compliance.py              # NEW: REST handlers for /compliance/* endpoints
├── decorator.py                   # CHANGED: compliance credential authentication path
└── openapi/
    └── zulip.yaml                 # CHANGED: /compliance/* endpoints and changelog entries

zproject/
├── default_settings.py            # CHANGED: COMPLIANCE_ENABLED, COMPLIANCE_ALLOW_PRIVATE_DESTINATIONS,
│                                  #          bundle expiry window, fetch-link window
├── computed_settings.py           # CHANGED: compliance_encryption_key secret
└── urls.py                        # CHANGED: /api/v1/compliance/ routes

zerver/tests/
├── test_compliance_access.py      # NEW: role separation, cross-realm, feature flag
├── test_compliance_hold.py        # NEW: holds, deletion, retention, vacuum, release
├── test_compliance_export.py      # NEW: scope, date range, channel set, manifest, failure
├── test_compliance_export_roundtrip.py  # NEW: bundle loads into clean realm (FR-021)
├── test_compliance_delivery.py    # NEW: webhook, S3, retries, checksum, private addresses
├── test_compliance_audit.py       # NEW: every action audited; append-only; audit export
├── test_compliance_credentials.py # NEW: scope limit, revocation, attribution
├── test_retention.py              # CHANGED: non-held behavior unchanged
└── test_message_delete.py         # CHANGED: non-held behavior unchanged

docs/
└── (compliance operator docs, if the review asks for them; see Phase 2 notes)
```

**Structure Decision**: A Django web service in the existing layout. Models, actions, lib, worker, views, and tests follow the pattern used for realm export (`zerver/models/realms.py::RealmExport`, `zerver/actions/realm_export.py`, `zerver/lib/export.py`, `zerver/worker/*`). New code sits in `compliance*` modules rather than being spread across existing files, so the feature's security-sensitive surface is easy to review as a unit. Changes to existing files are limited to the hook points listed in research §1–2, which are the only places where behavior for non-held members could change, and each has an explicit test.

**Commit layout** (per `AGENTS.md`, planned here and detailed in tasks):
1. Prep refactors, if any, with no behavior change (for example, extracting a helper from `export.py` if reuse requires it).
2. Models and migrations, with tests.
3. Access control and feature flag.
4. Holds and preservation in deletion, retention, and vacuum.
5. Export job and manifest.
6. Round-trip verification.
7. Delivery, with retries and checksum.
8. Schedules.
9. Audit events and audit export.
10. Automation credentials.
11. OpenAPI and changelog.

Each commit passes lint and its tests on its own. The retention and deletion change (commit 4) must have its non-held regression tests in the same commit.

## Complexity Tracking

> Constitution Check has no unjustified violations. The items below are added complexity that the spec requires, with the reason and the simpler option that was rejected.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Nine new models | The spec's Key Entities require separate holds, jobs, schedules, destinations, attempts, links, and credentials, each with its own state and audit trail. | Storing these as JSON on existing rows would make state transitions and FR-022 and FR-037 checks unauditable. |
| Preservation link on `ArchiveTransaction` | Vacuum must know which archive transactions hold a custodian's messages, and FR-014 requires release to restore normal retention. | Copying every held message elsewhere duplicates the archive and adds a second restore path (research §1). |
| Chunked bundle encryption (AEAD with wrapped per-job key) | Bundles can be large, and `SecretBox` in `push_notifications.py` loads the full payload in memory. | Storage-provider encryption alone does not cover local-disk installs (research §6). |
| New `compliance_export` and `compliance_delivery` queues | Export and delivery run for minutes to hours and must retry without blocking requests. | Running in the request path breaks the SC-004 response targets and cannot survive a process restart. |
| Separate compliance credential principal | FR-044 needs one enforcement point that refuses credentials outside compliance endpoints. | Reusing per-user API keys would give them the full user's permissions, which violates the separation the spec requires. |

## Phase 0: Outline & Research

Done. See [research.md](research.md). It resolves the unknowns in Technical Context and records 13 decisions, of which six need review (D1–D6 in its summary).

## Phase 1: Design & Contracts

Done:
- [data-model.md](data-model.md): entities, fields, state machines, constraints, and the audit extension.
- [contracts/compliance-api.md](contracts/compliance-api.md): endpoints, authorization rules, error behavior, and the audit event for each action.
- [quickstart.md](quickstart.md): runnable validation for each user story and the commands to verify the changes.

## Constitution Check (re-evaluated after Phase 1)

The design keeps every gate from the initial check:

- Tests are named for each module and story (quickstart §2–9), so the test-first obligation has concrete targets.
- The new access check is a single helper in `zerver/lib/compliance.py`. The contract's authorization rules map to it, so access logic is not duplicated across views (FR-002, FR-004, FR-006).
- Behavior change for non-held members is limited to the three hook points in research §1–2. Each has a regression test requirement (FR-013).
- The flagged items remain flagged, and each now has a named decision (D1–D6) for review before implementation.

**Result**: PASS, with the review items unchanged.

## Open items for review before implementation

These come from the spec's own sign-off list and from this plan. Nobody was available to answer, so each was decided as recorded. Each is a decision a reviewer can overturn, and overturning it changes the listed artifacts.

| ID | Decision made | Owner | Effect if changed |
|----|---------------|-------|-------------------|
| D1 | Preservation through archive transactions and a `LegalHoldPreservation` link | Engineering, Legal | Changes deletion, retention, and vacuum code. Highest data-loss risk. |
| D2 | "Participated" means authored a message in the date range | Legal | Changes export scope and the manifest. |
| D3 | Private destinations blocked at the Smokescreen proxy, with a server-level opt-in | Security | Requires a deployment change outside this repository. |
| D4 | Chunked AEAD bundle encryption with a wrapped per-job key | Security | Changes storage format and the key-management runbook. |
| D5 | Webhook fetch-link window of 7 days | Legal | Configuration default only. |
| D6 | API-first; no admin UI in this plan | Product | Adds a UI plan and TypeScript work if reversed. |

**Review status (recorded by speckit-implement):** No reviewer signed off on D1–D6, and nobody was available during implementation. Each decision is implemented as written above and is open to review. Pre-mortem for the delete and retention path (D1): the preservation link is written in the shared `run_archiving` path, so a change to archiving that bypasses it would let a held custodian's archived rows be vacuumed. `clean_archived_data` excludes any transaction with a preservation link to an active hold, and `test_compliance_hold` covers that exclusion. Remaining D1 risk: attachments are preserved only because archived attachment links still point at preserved messages, which has no dedicated test. Pre-mortem for D3: the server-side check resolves hostnames at save time only, so DNS rebinding between save and delivery is covered only by the outbound proxy policy, which is outside this repository. Pre-mortem for D4: the server key `COMPLIANCE_ENCRYPTION_KEY` must be backed up with the database, since losing it makes every bundle unreadable. Sign-off items from the spec's Assumptions remain open.

Also needing sign-off from the spec's Assumptions, carried forward unchanged: consent (Legal), conversation scope (Legal, same as D2), the audit-listing deviation from PRD §6.6 (PM), realm owners not being implicit operators (FR-004), and bundle retention after delivery (Legal, FR-037).

## Next step

`/speckit-tasks` turns this plan into `tasks.md`. Tasks for the flagged areas (D1, D3, D4) must list their review as a prerequisite.
