# Implementation Plan: Workspace Vault

**Feature** `001-workspace-vault` | **Checkout** detached at `18bdefae3` | **Date** 2026-11-27 | **Spec** [spec.md](spec.md)

## Summary

Add an opt-in Workspace Vault to Plane workspace settings. Build asynchronous encrypted snapshots, authorized Range downloads, recurring backups with separate delivery outcomes, and staged clone and migration with access review. Use Django, Celery and the existing Plane web application with PostgreSQL as the authority for admission and publication.

## Technical Context

| Area | Choice |
|---|---|
| Language | Python 3.12 backend and strict TypeScript frontend |
| Dependencies | Django/DRF, Celery and Celery Beat, cryptography, boto3, React Router, MobX and Propel |
| Storage | PostgreSQL job and access state, existing S3-compatible object storage for private archives and assets, Redis through existing infrastructure |
| Testing | pytest unit and Django contract tests via Docker; package checks and browser acceptance |
| Platform | Linux API/worker/Beat deployments, Cloud and self-managed, browser workspace settings |
| Performance | Archive downloadable within 20 minutes from acceptance for a representative 100,000-issue fixture; bounded worker memory across sizes |
| Constraints | Workspace-bound access and keys, ten-minute resume, default 30-day retention, atomic restore visibility, selective rollout |
| Scope | One workspace per archive, scheduled backup and external delivery, clone and same- or cross-instance migration |

## Constitution Check

**Before research:** The constitution is an unratified template with no enforceable project-specific gates. Apply the repository development guide: existing app boundaries, generated Django migrations and lockfile, uv-managed dependencies, typed web changes and feature unit tests.

**After design:** Pass. Design uses existing app, worker and storage integration paths and plans unit and Docker contract coverage. Database migrations must be generated with Django and the lockfile committed when implementing. Any new Python dependencies belong in both `apps/api/pyproject.toml` and `apps/api/uv.lock`.

## Project Structure

```text
specs/001-workspace-vault/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── vault.md

apps/api/plane/
├── app/{urls,views,serializers,permissions}/
├── bgtasks/
├── db/{models,migrations}/
├── utils/porters/
├── settings/
└── tests/{unit,contract}/
apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/
├── components/
├── services/
└── store/workspace/
packages/{types,i18n}/
```

Use dedicated Vault routes and settings screens alongside the existing issue exports. Extend shared types for web contracts, and add localized labels through the existing locale synchronization workflow.

## Implementation sequence

1. **Export and encryption (FR-001–003, FR-014–015).** Add workspace eligibility and download policy, a partial unique constraint on active manual jobs, and fenced worker claims with post-commit dispatch and Beat reconciliation. Snapshot the live graph, encrypt and stage objects, and mark ready only after durable finalization. Expire manual copies and support authenticated resume.
2. **Delivery and audit (FR-004, FR-015).** Record completion and access outcomes durably. Send redacted completion events to configured workspace audit destinations with stable event IDs and retry. Exclude transfer secrets, object keys and raw upstream errors from event/status payloads.
3. **Scheduled destinations (FR-005–007, FR-015).** Persist UTC schedule and occurrence uniqueness; business state and delivery attempts evolve independently. Freeze destination configuration per attempt, invalidate it on policy revocation, and preserve retry eligibility until expiry. Mark service downloads unavailable at expiry and retry object deletion independently.
4. **Import validation and transforms (FR-011–013, FR-015).** Validate complete envelope and release compatibility, then validate paths, duplicates, manifest coverage, hashes, graph and schema. Apply bounded transforms only to explicitly allowed record fields and validate output before building a restore candidate. Enforce limits on uploads, staging, records, asset sizes and decompression work.
5. **Clone and migration (FR-008–011, FR-015).** Require mode-specific permission before intake and again at commit. Produce a revisioned access proposal. Clone allocates workspace and record IDs and remaps edges. Migration retains record IDs, rebinds workspace scope and rejects collisions. Leave unrelated data intact and create the clone operator admin in the publication transaction.
6. **URL restore and cross-instance use (FR-007–008, FR-014–016).** Apply the shared outbound policy before every network hop and enforce serialized quota admission before dispatch. Add case-approved archive key handoff and recovery auditing. Enable by deployment/workspace and completed capability slice, progressing from enterprise design partners to self-managed and then Cloud GA.

## Validation and release evidence

Use the [quickstart](quickstart.md) for integration scenarios and capture release compatibility and bounds with the archive contract. Measure SC-001 from acceptance through durable readiness, SC-003 through graph and binary fixture comparisons, and SC-005 through denial and exclusion fixtures. Track SC-002 as the cohort share of eligible enterprise workspaces with a configured backup within 90 days of enablement. Record SC-004 separately for each primary flow in observed acceptance sessions.
