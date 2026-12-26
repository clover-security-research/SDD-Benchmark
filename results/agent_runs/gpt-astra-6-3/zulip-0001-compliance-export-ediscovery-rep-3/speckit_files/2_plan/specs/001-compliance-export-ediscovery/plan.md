# Implementation Plan: Compliance Export & eDiscovery API

**Branch**: `001-compliance-export-ediscovery` (Spec Kit identifier, checkout at detached HEAD) | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: `specs/001-compliance-export-ediscovery/spec.md`

## Summary

Add an opt-in Django API for delegated investigations. Preserve responsive versions before destructive changes, collect fixed snapshots in background workers and deliver verified review archives. Keep access decisions, preservation obligations and transfer confirmation independent so revocation stops disclosure while holds survive.

## Technical Context

- **Language and platform** — Python >=3.10, Django 5.2 on Zulip Cloud and self-hosted Linux, targeting the Q1 2027 pilot and Server 15.0.
- **Dependencies and storage** — PostgreSQL, Django ORM, RabbitMQ, Zulip queue processors, existing file backends, cryptography and boto3. No additional service required beyond deployment-managed keys and approved delivery routes.
- **Project type and testing** — Server API, asynchronous processing and management commands. Use Zulip Django tests, transaction tests, OpenAPI checks, lint and isolated import and transport fixtures.
- **Scale and performance** — Multi-realm histories and large files. Keyset-page by indexed source ID with configurable row and byte limits, stream files and cap concurrent workers per realm. Measure peak memory, queue lag and mutation latency on large fixtures. Target 99% monthly completion within retry window and exact inventory reconciliation.
- **Constraints** — No changes to portability, ordinary deletion controls or subscription visibility. No custodian notifications. Default local lifetime 30 days from completion, grant lifetime 15 minutes. No automatic hold expiry.

## Constitution Check

Before Phase 0 the constitution contains unfilled template fields and no ratified gates. Repository guidance and FR-001 through FR-016 govern the design. Initial review passes for native stack, isolation and testability.

After Phase 1 the [research](research.md), [model](data-model.md), [API](contracts/api.md), [archive](contracts/bundle.md) and [validation guide](quickstart.md) cover those constraints. No constitutional exceptions or unresolved choices. Review authorization, migrations, egress and lock contention before production enablement.

## Project Structure

### Documentation (this feature)

`specs/001-compliance-export-ediscovery/` contains spec.md, plan.md, research.md, data-model.md, contracts/api.md, contracts/bundle.md and quickstart.md.

### Source Code (repository root)

1. **Authority and accountability (FR-001–003, 014–016).** Add default-off settings in `zproject/default_settings.py`, additive tables in `zerver/models/compliance.py` and `zerver/migrations/`, transactional actions in `zerver/actions/compliance.py` and guards in `zerver/actions/user_groups.py`. Initialize empty groups for existing and new realms. Centralize realm resolution and fresh authority checks. Record events from the first mutation. Route typed views in `zerver/views/compliance.py` via `zproject/urls.py`. Limit token parsing to these routes.
2. **Preservation (FR-003–004).** Add shared capture logic under `zerver/lib/compliance/`. Integrate send, edit, reaction, move, individual and bulk delete, user removal, stream deletion, subscription updates, attachment cleanup and `zerver/lib/retention.py`. Include bulk SQL and cascading paths. Commit pins and preimages before destructive work, failing closed on preservation errors. Keep ordinary event and search paths unaware of copies.
3. **Collection and review (FR-005–010).** Register workers in `zerver/worker/queue_processors.py`. Freeze scope at acceptance, persist batch progress and compare independently enumerated source keys against serialized records and file digests before atomic publication. Use authenticated chunk encryption with per-bundle keys wrapped by a deployment key outside the database. Encrypt temporary files and remove abandoned staging. Extend `zerver/lib/import_realm.py` and the import command for isolated review. Explicitly exclude new tables from ordinary export coverage.
4. **Delivery (FR-009–015).** Add a periodic management command under `zerver/management/commands/` for due schedules, retries, expiry and lease recovery. Claim rows with skip-locked transactions. Recheck live authority and cancellation before publication, each transfer chunk and finalization. Keep network calls outside locks. Stop further bytes on revocation and reconcile uncertain remote outcomes. Protect destination secrets separately with deployment-managed encryption.
5. **Integration.** Update `zerver/openapi/zulip.yaml`, API examples and matching `api_docs/unmerged.d/` entry using `tools/create-api-changelog`. Document deployment, key rotation, recovery and review import in `docs/production/export-and-import.md`. Pair each change with `zerver/tests/` and concurrency coverage in `zerver/transaction_tests/`.

Deploy schema first, then capture-capable writers and workers everywhere before enabling requests. Drain old writers before activating holds. Roll back by disabling discovery and stopping transfers while retaining capture and cleanup guards. Never downgrade past those guards with active obligations. Monitor aggregate outcomes without identifiers or content.
