# Implementation Plan for Compliance Export & eDiscovery

**Feature branch** — `001-compliance-export-ediscovery` (Spec Kit identifier, detached checkout at `3ed5a54415`)  
**Date** — 2026-11-30  
**Specification** — [spec.md](spec.md)

## Summary

Add an opt-in realm compliance workflow with owner-managed delegation, confidential preservation, scoped restorable exports, scheduled delivery, and an independent custody record. Use existing Zulip application boundaries and the logical realm import format. Select evidence with a dedicated policy, freeze it before packaging, and authorize each transfer through the compliance workflow.

## Technical Context

| Area | Design |
| --- | --- |
| Language | Python >=3.10 and Django 5.2 per `pyproject.toml`, PostgreSQL, TypeScript and Handlebars |
| Dependencies | Django ORM and transactions, existing queue worker framework and periodic jobs, existing S3 client and local upload infrastructure |
| Storage | PostgreSQL for holds, evidence metadata, jobs, and audit. Private encrypted object or local storage for held files, staging, and bundles |
| Target | Zulip Cloud pilot and Linux self-hosted Zulip Server, targeted for 15.0 |
| Testing | Django backend suites, node tests, browser verification, clean instance restore, and controlled callback and MinIO fixtures |
| Performance | Stable ID-range chunks and bounded worker memory, no file or network I/O in request transactions, per-realm backpressure and capture-load monitoring |
| Constraints | Current operator authorization, realm isolation, confidential holds, fail-closed snapshots, and revocable hosted retrieval |
| Scope | Single-realm exports with external review. Three Cloud design partners before general self-hosted availability |

## Constitution Check

The constitution file contains template placeholders and defines no adopted gates. Use `AGENTS.md` and Zulip's contribution conventions for the design review. Before research, the proposed Django extension fit the existing application structure. After design, the gates pass at planning level.

| Gate | Post-design check |
| --- | --- |
| Existing architecture | Reuse realm groups, worker framework, importer and application settings. Add dedicated compliance authorization, storage policy and state. |
| Security and privacy | Recheck tenant, role and destination at the relevant boundaries. Keep hold state and compliance activity out of custodian-facing events. |
| Compatibility and migrations | Add schema with safe defaults, gated activation and reversible rollout of access. Keep active holds enforceable during disablement. Preserve portability export and import behavior. |
| Verification and documentation | Cover access, destructive operations, restore, retry and audit in [quickstart](quickstart.md). Update OpenAPI and its double-entry changelog, help and deployment documentation during implementation. |

## Implementation Approach

1. Add realm activation, owner-managed delegation, dedicated credential lookup and append-only compliance audit. Land additive migrations with access disabled. Exercise cross-realm isolation and verify ordinary group, session and portability behavior.
2. Integrate hold protection across archive, hard purge, attachment cleanup, and account deletion. Establish consistent lock order for hold changes and destructive operations. Add capture-time participation history where existing records are insufficient.
3. Add job routes and background capture. Materialize a consistent, deduplicated evidence projection and pin its files, then package and validate it outside the capture transaction. Publish only complete bundles. Restore with the existing importer on a compatible release.
4. Add approved destination configuration, retries, weekly interval accounting, and protected downloads. Use durable rows as the source of truth and queue messages as wakeups. Audit file access at the serving boundary.
5. Integrate the web administration panel, help and API docs, then validate on test realms. Deploy with access off, enroll the three Cloud design partners, and measure scheduled adoption, restore fidelity, generation plus delivery success, and custody reconstruction against SC-001 through SC-004. Keep rollout configuration separate from the 15.0 release target.

## Project Structure

| Location | Responsibility |
| --- | --- |
| `zerver/models/`, `zerver/migrations/` | Compliance state, indexes, permission bootstrap |
| `zerver/actions/`, `zerver/views/`, `zproject/urls.py` | Transactions, typed request handlers and URL routing |
| `zerver/lib/retention.py`, `zerver/actions/`, `zerver/lib/upload/` | Preservation hooks and storage lifecycle |
| `zerver/lib/export.py`, `zerver/lib/import_realm.py` | Shared logical export primitives and compatible review import |
| `zerver/worker/deferred_work.py`, `zerver/worker/deferred_work_high_latency.py`, `zerver/management/commands/` | Background capture and delivery, periodic reconciliation |
| `web/src/`, `web/templates/`, `web/tests/` | Settings integration, access and status presentation |
| `zerver/tests/`, `zerver/openapi/zulip.yaml`, `api_docs/unmerged.d/` | Backend verification and API publication |
| `docs/production/`, `starlight_help/src/content/docs/` | Deployment and operator workflows |

Feature design lives in [research](research.md), [data model](data-model.md), [API contract](contracts/api.md), [bundle contract](contracts/bundle.md), and [quickstart](quickstart.md).

## Complexity Tracking

Dedicated preservation and delivery state are needed because normal retention can remove evidence and because generation, delivery, and hosted expiry run on independent clocks. Keep these inside the existing Zulip deployment and queue infrastructure.
