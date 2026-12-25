# Implementation Plan: Compliance Export & eDiscovery API

**Branch** `001-compliance-export-ediscovery` (Spec Kit identifier, detached checkout) | **Date** 2026-12-25 | **Spec** [ZS-4907](spec.md)

**Input** `specs/001-compliance-export-ediscovery/spec.md`

## Summary

Build a server-side Zulip API for delegated discovery. Establish confidential preservation before enabling collection. Stage consistent, importable evidence and record access in the organization audit log. Add recurring customer delivery after manual retrieval and reconciliation work end to end.

## Technical Context

- **Language and dependencies** Python 3.10+ per pyproject.toml, repository-pinned Django ORM, PostgreSQL, RabbitMQ, requests, boto3 and cryptography.
- **Storage** PostgreSQL for control state, evidence metadata and audit. Private encrypted local or S3-compatible storage for evidence, staging and archives.
- **Testing** Zulip Django backend and transaction tests, OpenAPI checks, isolated import, TLS receiver and MinIO integration fixtures.
- **Platform and type** Linux Zulip Cloud and Server 15.0, REST API, queue workers and periodic maintenance. No web client or external review application.
- **Scale and performance** Process large realms in keyset batches and bounded file streams. Benchmark peak memory, database snapshot age, send and cleanup latency, storage growth and queue lag against a representative partner baseline. Target 99% of noncancelled jobs due each month collected and, where requested, delivered within 24 hours of due time. Count one result per logical job including retries.
- **Constraints** Zero unauthorized reads, unrelated messages or held losses. Preserve ordinary consent, retention and deletion behavior. Never expose hold activity through ordinary events or notifications.

## Constitution Check

**Before research — pass.** The repository constitution contains only template placeholders and defines no ratified gates. Apply AGENTS.md and FR-001–014. Use existing subsystems, plan tests and documentation with each change and identify security, schema and performance risks before implementation.

**After design — pass.** The [model](data-model.md) separates preservation from bundle expiry. The [API](contracts/api.md) and [archive](contracts/bundle.md) define access, failure and reconciliation boundaries. [Validation](quickstart.md) covers each story. Require security and migration review plus race and load results before deployment. No unresolved design questions or gate exceptions.

## Project Structure

### Documentation (this feature)

```text
specs/001-compliance-export-ediscovery/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── api.md
│   └── bundle.md
└── quickstart.md
```

### Source Code (repository root)

```text
zproject/urls.py, default_settings.py
zerver/
  models/compliance.py, models/realm_audit_logs.py, migrations/
  actions/compliance.py, actions/message_send.py, actions/users.py
  views/compliance.py, lib/rest.py
  lib/compliance/                  selection, preservation, storage, delivery
  lib/retention.py, lib/export.py, lib/import_realm.py
  worker/deferred_work_high_latency.py
  management/commands/             maintenance and review import
  openapi/zulip.yaml, tests/
api_docs/unmerged.d/
docs/production/
starlight_help/src/content/docs/
```

**Structure decision.** Keep request parsing in views, transactional mutations in actions and shared policy in server libraries. Follow [research decisions](research.md). Introduce no separate service.

## Implementation sequence and verification

1. **Delegate and audit (FR-001–002, 012–014).** Add default-off settings, additive migrations, empty membership, operator checks, scoped credentials and immutable events. Filter ordinary audit, session, billing, export and event consumers. Test owner-only writes, cross-realm access, revoked tokens and rollback. Include OpenAPI schemas, examples and matching ZF placeholders via tools/create-api-changelog with each API addition.
2. **Preserve (FR-003–004).** Deploy participant capture and destructive-path guards to every writer before enabling holds. Backfill historical participation resumably with indexed realm batches. Exercise edit, reaction, bulk delete, archive purge, upload cleanup and both account deletion paths under concurrent activation and overlapping releases.
3. **Collect and review (FR-005–009).** Add job lifecycle, staging, encrypted packaging, authenticated streaming and expiry. Reconcile a clean review import and verify ordinary export consent regressions. Exercise worker crashes, corruption, link revocation and empty results.
4. **Deliver (FR-010–011).** Add approved destinations, durable scheduling, retry and confirmation. Test duplicate dispatch, routing failures and interrupted downloads. Document configuration, key rotation, recovery and customer copy ownership in production docs. Explain the distinction from ordinary portability in help after reviewing docs/documentation/helpcenter.md.
5. **Release.** Start with three Cloud partners and verify three successful scheduled adopters in month one. Track the monthly target above, zero incomplete-export escalations in month one, exact fixture reconciliation and independent audit reconstruction. Alert on overdue jobs, failed preservation, stalled cleanup and reconciliation mismatches without evidence labels. Expand to Server 15.0 after acceptance. On rollback disable access and transfers, retain audit, keys and hold-aware writers, and drain incompatible workers. Never downgrade past preservation guards while holds exist.

## Complexity Tracking

No constitution violations. Dedicated evidence storage and delivery state address different retention and confirmation requirements.
