# Implementation Plan: Compliance Export & eDiscovery API

**Branch** `001-compliance-export-ediscovery` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [ZS-4907](spec.md)

## Summary

Add a default-off Django API for delegated preservation, scoped review exports and audited delivery. Keep ordinary realm export, deletion UX and consent unchanged. Separate the lifetime of protected evidence, job snapshots, recipient copies and historical records.

## Technical Context

- **Language/version** Python 3.10+ per pyproject.toml, typed Django server code and PostgreSQL migrations.
- **Primary dependencies** Zulip REST and validation helpers, RabbitMQ queue processors, orjson, PyNaCl, botocore and OutgoingSession.
- **Storage** PostgreSQL metadata and versions, private encrypted local or configured object storage, customer HTTPS/S3 endpoints.
- **Testing** ZulipTestCase, transaction/concurrency tests with independent connections, backend import/export fixtures and an isolated TLS MinIO instance.
- **Target platform and project type** Linux Zulip web service and workers, Cloud Q1 2027 pilot then self-hosted Server 15.0.
- **Performance goals** Indexed status reads independent of collection, bounded worker memory by page and stream buffer, ≥99% monthly confirmed delivery within retry budget.
- **Constraints and scale** One realm per operation, potentially realm-wide histories and large files. Start with 1,000 messages per page and 8 MiB file parts, adjust using peak memory and query plans. No cross-realm discovery or review UI.

## Constitution Check

Before research, pass. The constitution contains only unratified placeholders. Apply AGENTS.md scope, documentation, review and testing conventions. After design, pass. Existing server boundaries suffice. Require migration, privacy and outbound policy review before enabling the feature. No justified exceptions or unresolved gates.

## Project Structure

### Documentation (this feature)

`specs/001-compliance-export-ediscovery/` contains [spec](spec.md), this plan, [research](research.md), [data model](data-model.md), [API](contracts/api.md), [bundle and delivery](contracts/bundle.md) and [validation](quickstart.md).

### Source Code (repository root)

```text
zproject/urls.py, zproject/default_settings.py
zerver/
  models/compliance.py, models/__init__.py, migrations/
  decorator.py, lib/rest.py, views/compliance.py
  actions/compliance.py, actions/user_groups.py, actions/users.py
  actions/message_edit.py, actions/message_delete.py, actions/reactions.py
  lib/compliance/, lib/retention.py, lib/upload/, lib/import_realm.py
  worker/compliance.py, management/commands/, tests/, openapi/zulip.yaml
api_docs/, docs/production/, starlight_help/src/content/docs/
```

**Structure decision** — Keep policy and state transitions in shared actions, stream selection and transport in library modules and use thin views and workers. Register workers following `zerver/worker/base.py`. Install a periodic management command for due runs, expired leases, retries and cleanup using existing deployment scheduling.

## Design sequence

1. **Delegation and accountability (FR-001–002, 014–016)**. Add schema and an idempotent batched migration for existing realms plus new-realm initialization. Enforce [authority decisions](research.md) across group writes and ordinary permission settings. Bind each asynchronous operation to its initiating grant. Append audit rows atomically with mutations. Record denied local actions and failed attempts separately after rollback. Keep foreign references opaque.
2. **Preservation (FR-003–005)**. Deploy mutation hooks to all writers before activation. Cover send/import, edit and move, reaction changes, upload replacement, profile scrubbing, account removal, archive/restore and purge. Capture preimages before destructive operations, fail closed on capture errors and reconcile file pins before deleting originals. Never emit hold events to clients, notifications or normal activity. Continue protection while disabled.
3. **Collection and review (FR-006–010)**. Commit scope, epoch, audit and durable work together. Publish IDs on commit and sweep unclaimed work. Workers claim renewable leases, checkpoint ordered pages, independently reconcile source inventory against packaged IDs and file digests, then atomically publish a verified bundle. Discard incomplete staging after crashes and rebuild from the same snapshot. Integrate review import and regression-test ordinary portability separately.
4. **Automation (FR-011–013)**. Enable outbound operations only after egress validation. Serialize schedule advancement and cancellation with job transitions. Recheck authority before each attempt, part and download chunk. Keep network I/O outside database locks. Reconcile uncertain external outcomes before replay. See [delivery semantics](contracts/bundle.md).
5. **Release**. Document settings, retention implications, key rotation, private endpoint policy and recovery in production docs. Add OpenAPI schemas, fixtures, API examples and matching feature-level changelog entries in both repository locations per .claude/rules/api-changelog.md. Document owner delegation and reviewer import. Run [acceptance checks](quickstart.md) before opt-in. Roll back by suspending endpoints and delivery workers while keeping capture, audit, expiry and key access intact. Never downgrade past preservation hooks with active holds.

Track distinct accepted delivery jobs by acceptance month, including retries once and counting overdue unconfirmed jobs as misses. Use audit outcomes and a deadline fixed at acceptance. Monitor queue age, capture failures, storage and cleanup lag without evidence labels. Review first-month partner count (≥3), legal incompleteness escalations (zero) and SC-003–005 fixture results before expanding rollout.
