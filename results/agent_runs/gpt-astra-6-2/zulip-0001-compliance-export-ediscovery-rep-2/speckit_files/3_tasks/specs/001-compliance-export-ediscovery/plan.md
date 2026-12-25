# Implementation Plan: Compliance Export & eDiscovery API

**Feature** `001-compliance-export-ediscovery` · **Date** 2026-12-25 · **Checkout** detached HEAD · [Specification](spec.md)

## Summary

Give a designated operator access to matter-scoped holds and importable evidence, including private conversations. Preserve evidence before ordinary deletion, freeze each accepted job's scope, and advance scheduled coverage only after verified transfer. Keep organization portability and support-assisted search on their existing code paths.

## Technical Context

| Area | Implementation context |
|---|---|
| Runtime and platform | Zulip Linux server, Python ≥3.10 per pyproject.toml, Django 5.2 per uv.lock, PostgreSQL, RabbitMQ and the existing worker processes |
| Storage and transport | Django migrations, encrypted private staging and bundles, existing local and S3 upload readers, HTTPS callbacks and boto3 S3-compatible uploads |
| Scale | Multiple concurrent matters per realm, overlapping custodians, large message histories and files. Keyset-page source rows, stream blobs with bounded buffers, index scope and lease scans. Keep web requests independent of archive size. |
| Verification | Zulip backend, OpenAPI and import/export tests, PostgreSQL concurrency tests, local upload and MinIO integration, deployment rehearsal |
| Rollout targets | Three allowlisted Cloud partner realms in Q1 2027, then opt-in self-hosted availability in 15.0. Measure first-month partner count, completeness escalations and confirmed deliveries within each configured window. Deduplicate metrics by job. Targets are three partners, zero escalations and ≥99% timely delivery. |

## Constitution Check

Before research, the project constitution contained template placeholders and supplied no ratified principles. Applicable repository gates are tenant-safe authorization, reviewable schema changes, API double-entry documentation and regression testing. The design satisfies the planning gate by locating enforcement and specifying verification for each.

After design, [the model](data-model.md) covers migration, isolation and disposal. [The contracts](contracts/api.md) define owner and operator boundaries. [The validation guide](quickstart.md) exercises deletion races, failures, delivery and same-version import. No gate exception is needed. Runtime tests and security, migration and performance review belong to implementation before partner enablement.

## Project Structure

| Location | Planned change |
|---|---|
| specs/001-compliance-export-ediscovery/ | spec.md, plan.md, research.md, data-model.md, contracts/api.md, contracts/bundle.md and quickstart.md |
| zerver/models/, zerver/migrations/ | Realm authority setting, durable evidence, delivery state and audit event types. Stage additive tables/indexes and backfill empty authority for existing realms before enforcing required references. |
| zerver/actions/, zerver/lib/retention.py, zerver/lib/upload/ | Shared scope resolver, realm serialization, preservation hooks for edits, moves, reactions, subscription changes, deletions, retention, file GC and account removal |
| zerver/lib/export.py, zerver/lib/import_realm.py | Isolate reusable logical writers, implement scoped dependency closure, test import remapping. Explicitly exclude new confidential tables, events and authority from ordinary exports/imports. |
| zerver/views/, zproject/urls.py, zerver/decorator.py | Realm-filtered compliance routes, session/CSRF or authorized credentials, download streaming and owner-only grants |
| zerver/worker/, zerver/management/commands/, puppet/ | Background processing and recovery, periodic delivery/expiry, deployment-specific egress and storage configuration |
| zproject/, zerver/openapi/zulip.yaml, api_docs/, docs/production/, starlight_help/src/content/docs/ | Default-off settings, API examples and paired feature-level changelog via tools/create-api-changelog, deployment and operator instructions |
| zerver/tests/ | Access, retention, import parity, delivery and regression coverage through normal entry points |

## Integration sequence

1. Introduce schema, empty authority, feature gate and owner-only assignment. Use delegated bearer credentials only on compliance routes. Separate Cloud realm allowlisting from server enablement.
2. Integrate transactional capture and immutable files with all mutation paths. Enable holds only when capture and cleanup guards are active on every worker. Measure lock wait, baseline scan time, staging disk usage and database vacuum lag on a partner-sized fixture.
3. Add asynchronous scoped export, manifest reconciliation, mediated links and lifecycle audit. Require same-version clean import to reconcile the complete fixture before releasing downloads.
4. Enable versioned destinations and schedules. Use leases, durable retries and confirmation checks for delivery. Audit side effects and recover abandoned staging and multipart uploads.
5. Roll out by realm after tests and review. Disabling access prevents new operations, downloads and outbound retries, suspends schedules and preserves active holds and unconfirmed coverage. Keep preservation workers and encryption keys available during rollback. Resume from confirmed coverage after reauthorization.

[Research decisions and alternatives](research.md)
