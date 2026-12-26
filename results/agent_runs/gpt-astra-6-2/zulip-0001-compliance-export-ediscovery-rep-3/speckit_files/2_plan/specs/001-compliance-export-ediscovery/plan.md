# Implementation Plan: Compliance export and eDiscovery API

**Spec Kit branch** `001-compliance-export-ediscovery` · **Checkout** detached HEAD · **Date** 2026-12-26 · [Feature specification](spec.md)

## Summary

Add a realm-scoped discovery API to the Django server. An owner delegates authority to individual operators. Operators preserve evidence for a matter, export a reproducible snapshot, and deliver it manually or on a schedule. Use the existing logical import format and keep the preservation store independent of ordinary message visibility. The owner portability API and its consent rules retain their existing behavior.

## Technical Context

| Area | Design |
| --- | --- |
| Language and runtime | Repository Python (pyproject floor 3.10), Django, Linux Zulip Cloud and self-hosted server |
| Storage | PostgreSQL for authority, scope, evidence versions, audit and worker state. Private local or S3-compatible storage for immutable evidence files and encrypted bundles |
| Dependencies | Existing queue workers and RabbitMQ, Django ORM, logical export/import serializers, boto3, outgoing HTTPS proxy |
| Performance | Index scans by realm and source ID/revision. Page baseline and closure traversal by keyset, stream file bytes, checkpoint each shard. Measure write-lock contention, peak worker RSS, queue lag and batch duration on a large pilot fixture before rollout. |
| Scale and outcome | One realm per job, potentially many custodians and years of history. Three Cloud design partners in Q1 2027, followed by self-hosted 15.0. Track jobs by original ID across retries for the 99% delivery goal. |
| Tests | Django backend tests, OpenAPI validation, clean-server import, controlled HTTPS and MinIO integration, ordinary portability/retention regression suites |

## Constitution Check

Before research, the repository constitution contained only unratified template placeholders. No constitutional gate or exception applies. The repository contribution rules require schema review, API documentation, tests and preservation of existing workflows. After design, the model calls for additive migrations, the contracts specify authorization and compatibility, and the validation guide exercises import, retention and delivery failures. Security, migration and load review belong before production enablement.

## Project Structure

| Repository path | Planned responsibility |
| --- | --- |
| `zproject/default_settings.py`, `zerver/models/`, `zerver/migrations/` | Disabled-by-default setting, retention configuration, group setting, evidence lifecycle tables and indexes. Stage nullable FK, populate the empty group for existing realms, then enforce constraints. Initialize new realms identically. |
| `zerver/views/`, `zproject/urls.py`, `zerver/decorator.py` | Thin typed views, realm-scoped lookup, live permission checks, automation authentication and owner-only delegation |
| `zerver/actions/`, `zerver/lib/retention.py`, `zerver/lib/upload/` | Coordinate evidence capture with send, edit, move, delete, reaction, membership, file disposal and account lifecycle operations. Suppress ordinary notifications about holds. |
| `zerver/lib/export.py`, `zerver/lib/import_realm.py` | Share format and ID remapping helpers. Add scoped serialization and evidence metadata import where the ordinary schema cannot express deletion or historical versions. |
| `zerver/worker/`, `zerver/management/commands/`, `puppet/zulip/` | Dedicated low-priority export/delivery worker, periodic dispatcher, lease recovery and expiry |
| `zerver/openapi/zulip.yaml`, `api_docs/`, `docs/production/` | Public schemas and examples, matching unmerged API changelog entry via tools/create-api-changelog, deployment and review-instance guidance |
| `zerver/tests/` | Permission, race, scope, import, transfer and audit tests through production entry points |

## Implementation sequence

1. Introduce the schema, realm feature gate, owner delegation, scoped tokens and durable audit events. Keep the flag off during migration. Use identity snapshots in audit records to survive account removal.
2. Install transactional mutation capture and file pins before accepting holds. Activate the scope at a serialized boundary before scanning existing live and still-recoverable archived records. Resume interrupted scans. Release references only after checking concurrent holds and snapshots.
3. Resolve and freeze a job, serialize the dependency closure in portions, then verify references, counts and bytes before publishing a bundle. Exercise consent and retention regression suites alongside clean-instance import.
4. Add mediated fetch, expiry and deletion. Then add versioned destinations, schedules and asynchronous transfer with persisted retry times. Reconcile committed jobs whose queue publication was interrupted.
5. Pilot behind the deployment flag. For the first month count distinct successful partners, successful requested deliveries over valid jobs and reviewer escalations. Compare known fixture inventories and exported audit rows to SC-003 through SC-005. Disable new operations on rollback while retaining capture for existing holds and ordinary secure cleanup.

## Design artifacts

[Research decisions](research.md), [data model](data-model.md), [API contract](contracts/api.md), [bundle and delivery contract](contracts/bundle.md), [validation guide](quickstart.md).
