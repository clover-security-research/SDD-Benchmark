# Phase 0 research

## Snapshot consistency and cost

- **Decision** — Keep project exports intact. Follow the DRF to Celery handoff in `apps/api/plane/app/views/exporter/base.py` with durable dispatch. Use one PostgreSQL read-only repeatable-read transaction per attempt, batched cursors and immutable object versions pinned through packaging.
- **Rationale** — `bgtasks/export_task.py` buffers output and ExporterHistory stores URLs. Neither supplies a consistent workspace graph or revocable access. Independent page reads can mix edits. Defer file streaming until after database extraction to bound transaction lifetime.
- **Alternatives considered** — Reject database dumps because they include unrelated tenants and secrets. Require version retention or coordinated deletion holds for FileAsset storage. Fail on missing pinned bytes.

## Trust and release

- **Decision** — Use managed envelope encryption, established cryptography primitives and an independently trusted signing registry. Require a source-approved release bound to digest, source, recipient instance, destination or clone reservation, operator and expiry. Exchange a rewrapped key through the trusted service.
- **Rationale** — Possession of a file or target admin rights cannot establish source consent. WorkspaceMember.role in `plane/db/models/workspace.py` alone cannot express custom Grants or delegation.
- **Alternatives considered** — Reject self-asserted archive keys and numeric role fallback. Gate deployment on configured Grants, identity, key, audit and release adapters. Keep recovery separate from migration consent.

## Scheduling and transport

- **Decision** — Use existing `plane/celery.py` Beat with a database due cursor and unique UTC occurrences. Use Celery crontab parsing with strict five-field validation and UTC next-match tests. Send all provider requests through one checked HTTPS transport. Disable redirects and implicit endpoint discovery.
- **Rationale** — Broker retries cannot ensure uniqueness. Provider defaults can open independent connections. Use deterministic object keys and conditional creation or a receiver supporting idempotency and receipt lookup.
- **Alternatives considered** — Reject worker timers and blind retries after ambiguous responses. Reconcile remote receipts before retry. Require deployment-defined positive byte, duration, member count, expansion and unpacked size ceilings. Disable features when required settings are absent.

## Restore and user experience

- **Decision** — Stage privately, validate a declarative conversion list and publish in one database transaction. Put Vault beside existing workspace exports with an account-level clone entry for operators without a local source workspace.
- **Rationale** — Independent object storage cannot roll back with PostgreSQL. Private immutable objects become readable only through committed target references. Separate delivery state preserves local backup visibility.
- **Alternatives considered** — Reject incremental live writes, executable migration scripts and browser-persisted links. Use authenticated range streaming and a server-side grant shared across sessions of one account.
