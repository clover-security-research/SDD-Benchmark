# Implementation Plan: Vault workspace export, backup and migration

**Branch**: `001-workspace-vault` (Spec Kit identifier, detached HEAD) | **Date**: 2026-12-25 | **Spec**: [Vault](spec.md)

**Input**: specs/001-workspace-vault/spec.md

## Summary

Build Vault alongside the existing issue exporter. Start with encrypted workspace snapshots, member downloads and access history. Reuse that pipeline for recurring copies and use one validated importer for independent clones and identifier-preserving moves.

## Technical Context

- **Language/Version** — Python 3.12 and strict TypeScript at workspace catalog versions.
- **Primary Dependencies** — Django 5.2.17, DRF, Celery 5.5.3, cryptography 50, boto3, React, MobX and Propel. Add a cron parser and managed key provider bindings as needed through uv.
- **Storage** — PostgreSQL for coordination and staged mappings, private S3/MinIO for objects, managed keys for secrets.
- **Testing** — Docker pytest unit, contract and smoke suites, web component tests and browser walkthroughs.
- **Target Platform** — Linux API, workers and Beat on self-managed Plane and Cloud, browser settings UI.
- **Project Type** — Existing monorepo web application.
- **Performance Goals** — Under 20 minutes from request through download readiness for 100,000 issues.
- **Constraints** — Stream in bounded chunks, preserve tenant isolation, publish atomically and keep credentials out of telemetry.
- **Scale/Scope** — All portable workspace entities and assets, concurrent tenants, independent manual and recurring jobs. No billing, replication or personal-data export changes.

## Constitution Check

Before research, PASS. The constitution contains only template placeholders and imposes no ratified gates. Apply AGENTS.md conventions for dependencies, generated migrations and lockfile, copyright headers, unit tests, strict types, shared UI and locale parity.

After design, PASS. The design uses existing app boundaries and toolchains. New persistence requires generated db migrations and migration lockfile. Provider integrations require contract tests before enablement. No exceptions required.

## Project Structure

### Documentation (this feature)

- [Research](research.md)
- [Data model](data-model.md)
- [API](contracts/api.md) and [bundle](contracts/archive.md)
- [Validation guide](quickstart.md)

### Source Code (repository root)

```text
apps/api/plane/
  db/models/vault.py, db/migrations/
  app/permissions/, app/urls/, app/views/vault/, app/serializers/
  utils/vault/              inventory, bundle, keys, transport, restore, Grants
  bgtasks/, celery.py       workers, dispatch, schedules and cleanup
  tests/{unit,contract,smoke}/
apps/web/
  app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/
  components/vault/, services/, store/
packages/types/, packages/i18n/src/locales/
```

**Structure Decision** — Keep HTTP permissions and serialization in plane.app, database constraints in plane.db and reusable processing outside request handlers. Keep existing issue export routes compatible.

## Delivery design

1. **Portable copy (FR-001–008)**. Gate every entry point. Commit admission and dispatch together. Inventory live rows in stable keyset batches, then stream immutable asset versions, checking hashes and availability. Finalize multipart output privately before committing archive availability, usage and webhook outbox together. Abort unfinished uploads and reconcile abandoned objects. Provide a member-accessible Vault view even where settings navigation is admin-only. Show progress, retry guidance and download resume via HTTP Range. Restrict management controls and audit history to admins.
2. **Nightly protection (FR-009–011)**. Lock due schedules with skip-locked batches, advance from scheduled time and catch up missed occurrences in bounded passes. Snapshot destination revision and retention. Deliver committed bytes independently. Expose UTC preview, pause, replacement secrets, expiry and separate delivery history. Count actual stored bytes until deletion succeeds.
3. **Clone and migration (FR-012–020)**. Offer upload or URL, explicit mode, target and recovery selection. Validate trust, schema, conversions, identities, delegation and conflicts in isolation. Reserve fresh clone identifiers or preserve migration IDs. Publish through the transaction described in [data model](data-model.md). Show safe item errors and final counts. Extend invitation acceptance and permission evaluation to consume restored grants.
4. **Release**. Deploy additive schema and readers before producers. Provision managed keys, issuer trust, Grants and protected egress before enabling design partners, then self-managed 1.11 and Cloud. Gate expansion on [validation](quickstart.md). Disable admission and drain or cancel unpublished work on rollback. Preserve cleanup, audit, keys and compatible readers for retained copies.

## Complexity Tracking

No constitution violations.
