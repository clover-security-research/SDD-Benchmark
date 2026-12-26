# Implementation Plan: Vault workspace export, backup and migration

**Branch**: Spec Kit feature `001-workspace-vault` (detached checkout) | **Date**: 2026-12-26 | **Spec**: [Workspace Vault](spec.md)

## Summary

Build Vault alongside Plane’s issue report exporter. A Django endpoint accepts a workspace operation, PostgreSQL records its ownership and progress, and Celery builds or restores a private, versioned bundle. The web settings page reads the durable job state. A schedule uses the same archive builder and adds independently retryable delivery. Restore shares one validation and staging pipeline across clone and migration.

## Technical Context

| Area | Design |
| --- | --- |
| Language and runtime | Python 3.12, Django 5.2.17, DRF, Celery 5.5.3 and django-celery-beat. React and strict TypeScript in the web workspace, managed by pnpm 11.10. |
| Persistence and services | PostgreSQL for lifecycle, constraints, audit and staging metadata. Existing broker and workers for asynchronous operations. Private object storage for staged bytes and retained bundles. Managed key service and trusted instance registry for archive keys and signatures. |
| Deployment | Plane self-managed and Cloud. Keep customer egress separate from trusted instance storage and key-service configuration. An operator configures trust and the on-premises storage exception. |
| Verification | pytest-django unit, contract and smoke suites against PostgreSQL and S3-compatible storage, web package checks and fixture-based two-instance restore. |
| Capacity | Time submission through downloadable publication for 100,000 issues, target under 20 minutes. Bound query batches, archive buffers and temporary disk. Limit restore input, expanded files, rows, execution time and transform work before allocation. |
| Operational measures | Record queue wait, rows and bytes processed, phase durations, stale leases, delivery and cleanup lag. Compute 90-day adoption from distinct eligible enterprise workspaces with enabled schedules over all eligible enterprise workspaces. Target at least 60%. Exclude URLs, identity data and credentials from metric dimensions. |

## Constitution Check

**Before research** — Pass. The constitution in this checkout contains unratified template placeholders. The applicable repository guide requires typed web changes, package conventions, feature unit tests, generated Django migrations and their lockfile, and copyright headers.

**After design** — Pass. The design extends the existing API, workers and web app. Generate the migration and lockfile together with the pinned uv version. Declare and lock any new backend libraries together. Use the existing Propel and Plane components, source new copy in English, synchronize all locale keys and test the four journeys. No constitutional exception is required.

## Project Structure

| Repository location | Planned responsibility |
| --- | --- |
| `apps/api/plane/app/{urls,views,serializers,permissions}/` | Workspace-scoped operations, typed request validation, current authority and masked audit context |
| `apps/api/plane/db/{models,migrations}/`, `apps/api/migrations_lockfile.txt` | Vault persistence, ownership and database invariants |
| `apps/api/plane/utils/vault/` (new), `apps/api/plane/utils/url_security.py` | Entity registry, archive format and restore policy, ordered transforms, key and destination adapters |
| `apps/api/plane/bgtasks/`, `apps/api/plane/celery.py` | Worker leases, snapshot, delivery, preflight, commit, expiry and reconciliation |
| `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/`, `apps/web/components/exporter/` | Vault entry point, member history and download, admin schedule and delivery state. Expose clone from workspace creation, migration from target settings. |
| `packages/{services,types,i18n}/`, `apps/web/store/` | API client, job and capability types, translations and workspace-scoped MobX state |
| `apps/api/plane/tests/{unit,contract,smoke}/` | Registry coverage, archive fixtures, authorization, concurrency and full journeys |

Design artifacts in `specs/001-workspace-vault/` are [research](research.md), [data model](data-model.md), [API](contracts/api.md), [archive](contracts/archive.md) and [quickstart](quickstart.md).

## Implementation and release sequence

Gate the API, settings UI, schedule dispatch and worker entry points on server-owned `FEATURE_VAULT` and cumulative capability stage. Recheck authority and availability before publishing. Keep expiry and cleanup running when a capability is disabled.

1. **Encrypted export** (FR-001–003, FR-014). Start with an explicit inventory of workspace-owned models, relations, through tables, asset references and approved identity projections. Classify new models in a coverage test. Stream a consistent PostgreSQL snapshot in stable registry/primary-key order to isolated staging. Pin referenced object versions or use immutable object keys and verify byte lengths and digests. Fail a run on missing or changed content. A fenced publish makes the completed bundle visible.
2. **Member download and audit** (FR-004–005). Scope history and object lookup through live membership. Serialize link issuance per archive. Return the same encrypted-at-rest cached URL until expiry. Presign only GET with range support and cap validity at remaining retention. Persist a completion event transactionally and retry delivery with a stable event identifier.
3. **Nightly backup and delivery** (FR-006–008). Dispatch due UTC occurrences under a schedule lock. Snapshot retention and destination revision for each occurrence. Use a stable delivery key and receiver idempotency contract, with distinct hosted and delivery states. Deny access at the expiry timestamp and retry object deletion until confirmed.
4. **Validated import and transforms** (FR-012–013). Authenticate and inventory a bounded upload in quarantine. Verify all bytes and the entity digest before evaluating a typed, resource-bounded transform program. Preserve golden archives and expected logical records for every supported version.
5. **Clone and migration** (FR-009–011). Precompute ID maps, target policy decisions, invitations and attachment associations. Reserve the clone target atomically. Recheck target authority, uniqueness and identity resolution under transaction locks. Publish records, roles, grants and invitation intents together. Stage asset bytes before commit and reap unreferenced staging on failure. Send invitation notifications after commit using durable deduplication.
6. **URL restore and cross-instance migration** (FR-008–009, FR-014–015). Meter starts and active fetches before network access. Enforce destination policy through the final socket, including redirects. Require an explicit source trust entry and audited, service-to-service key recovery. Disable activation for installations missing required key, identity or Grants capabilities.

Release these stages to enterprise design partners, then self-managed 1.11, then Cloud general availability. The approved Cloud target is 2026-08-18. Actual release readiness depends on the acceptance and performance evidence in the quickstart.
