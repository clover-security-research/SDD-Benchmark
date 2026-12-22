# Implementation Plan for Compliance Export & eDiscovery

**Feature identifier** — `001-compliance-export-ediscovery`  
**Checkout** — detached HEAD  
**Date** — 2026-11-30  
**Specification** — [spec.md](spec.md)

## Summary

Add a deployment-gated, realm-local compliance service with confidential holds, scoped logical exports, authenticated downloads, scheduled delivery, and durable audit. Reuse Zulip's deletion, worker, logical import/export, and audit infrastructure at their integration points. Preserve evidence before destructive changes and stage an immutable collection before generation or delivery leaves the database boundary.

## Technical Context

| Area | Design |
| --- | --- |
| Language and dependencies | Python 3.10+ and Django 5.2 as declared in `pyproject.toml`, PostgreSQL, existing RabbitMQ workers, boto3, local/S3 upload backends and existing cryptography dependency |
| Storage | Realm-scoped PostgreSQL metadata, encrypted private staging and bundle storage, immutable attachment references, deployment-managed encryption keys |
| Target | Zulip Cloud design-partner allowlist first, then opt-in on self-hosted Zulip Server 15.0 |
| Performance | Indexed keyset batches and bounded memory, one consistent relational snapshot per job, separate bounded delivery retries, cleanup of interrupted attempts |
| Constraints | Current authorization on every operation, no cross-realm data or destination access, fail closed on incomplete collection, preserve normal deletion and ordinary export consent |
| Scale | Three initial partners, then large self-hosted realms. Validate with collections exceeding several message and attachment batches |
| Testing | Targeted Django suites on PostgreSQL, both storage backends, offline destination simulations, real scheduler/worker lifecycle and clean instance import |

## Constitution Check

Before research, the constitution was an unfilled template. Apply the repository's actual contributor guidance as the design gate. Use existing boundaries, separate privilege from ordinary administration, document new APIs through OpenAPI and the double-entry changelog, and include migrations and regression tests with their owning changes.

After design, the gates pass for planning. The plan uses existing Django, worker and import conventions, includes backward-compatible schema additions and an offline verification path, and records design decisions in [research.md](research.md). Preservation locking, outbound authorization and import isolation require focused review and the checks in the quickstart before rollout.

## Project Structure

| Repository location | Intended change |
| --- | --- |
| `zproject/default_settings.py`, `zproject/urls.py`, `zerver/views/` | Deployment controls and realm-scoped REST handlers |
| `zerver/models/`, `zerver/migrations/`, `zerver/actions/` | Compliance records, transactional operations, audit and preservation entry points |
| `zerver/lib/retention.py`, `zerver/actions/users.py`, `zerver/actions/uploads.py` | Evidence capture and attachment lifetime integration |
| `zerver/lib/export.py`, `zerver/lib/import_realm.py`, `zerver/lib/upload/` | Logical record format, isolated import and private storage |
| `zerver/worker/`, `zerver/management/commands/`, `puppet/` | Existing queue dispatch plus durable due-work reconciliation and expiry |
| `zerver/openapi/zulip.yaml`, `api_docs/`, `docs/production/`, `starlight_help/src/content/docs/` | API, deployment, operator and review docs |
| `zerver/tests/` | Authorization, archival, storage, concurrency, delivery and round-trip coverage |

The first release exposes owner and operator workflows through REST. Existing generic organization groups and export screens carry no confidential compliance data.

## Implementation Order

1. Add additive migrations, a default-off deployment gate and realm allowlist, confidential owner membership endpoints, operator authorization and append-only audit writes. No enterprise role backfill.
2. Install preservation hooks before enabling holds. Serialize activation and release with destructive batches using realm-scoped transaction locks and a consistent lock order. Preserve original identities before anonymization and keep exact attachment versions pinned until all holds and collections release them.
3. Build scoped generation and strict import. Claim durable jobs, collect under a single PostgreSQL repeatable-read snapshot using bounded chunks, seal the staged inventory, validate the full import dependency graph, and publish only a complete encrypted bundle. Faults retire the current scratch generation and retry from a fresh collection boundary when permitted.
4. Add authenticated grants, deletion and expiry. Serialize publication, dispatch and revocation with job state. Reconcile object cleanup independently of logical revocation and retain lifecycle audits.
5. Add versioned destinations, an authenticated callback fetch audience, S3 delivery, schedules and export-only automation credentials. Use transactional enqueue on commit and a periodic due-work sweep to recover lost queue notifications. Advance schedules only after confirmed delivery.
6. Verify the round trip, authorization, isolation and races. Add the API changelog and operator documentation. Gate the Cloud pilot on all three design partners being configured, monitor first-month completeness escalations and reconcile accepted non-cancelled jobs against success and audit outcomes. Promote to self-hosted 15.0 after those checks.

The design artifacts are [research](research.md), [data model](data-model.md), [API contract](contracts/api.md), [bundle contract](contracts/bundle.md) and [quickstart](quickstart.md).

## Requirements Coverage

| Requirements | Design and verification |
| --- | --- |
| FR-001, FR-008 | Membership and token gates, REST contract, quickstart steps 1 and 6 |
| FR-002 | Hold and asset lifetime model, quickstart step 2 |
| FR-003, FR-004, FR-005 | Fenced collection, scope and bundle contracts, quickstart step 3 |
| FR-006 | Grant, hosted expiry and cleanup lifecycle, quickstart step 4 |
| FR-007 | Destination revisions, delivery state and cursor, quickstart step 5 |
| FR-009 | Dedicated audit records and consistent audit export, quickstart step 6 |
| FR-010, SC-001–SC-004 | Cloud allowlist and release sequence, rollout measurement in quickstart |

Pilot targets are scheduled exports at all three partners, zero first-month incompleteness escalations, full fixture reconciliation, at least 99% generation and configured delivery success within the retry window, and full reconciliation of sampled consequential audit actions.
