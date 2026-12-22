# Implementation Plan — Audit Log & Compliance Streaming

**Feature** 001-audit-compliance-streaming  
**Checkout** Detached at `23836eb610`  
**Date** 2026-11-27  
**Specification** [spec.md](spec.md)

## Summary

Extend Gitea's existing audit stack with opt-in compliance capture, scoped investigation and export, durable SIEM streaming, and retention with legal holds and independently verifiable evidence.

## Technical Context

| Area | Design |
|---|---|
| Language | Go 1.27, repository toolchain go1.27.4, Go templates and existing TypeScript conventions |
| Dependencies | Existing Chi routing, XORM, request context, cron, graceful lifecycle and JSON helpers. Use Go TLS and HTTP libraries for transports |
| Storage | Existing SQLite, PostgreSQL, MySQL and MSSQL support. SQL holds policy and delivery state. An operator-managed witness holds integrity checkpoints |
| Testing | Go unit tests and Gitea database integration tests, with representative UI and pilot validation |
| Platform | Existing Gitea server deployments |
| Performance | At 100,000 events, at least 95% of representative searches return a first page in two seconds. At 10 events/sec, deliver 99% within 60 seconds to healthy receivers and clear a five-minute backlog within ten minutes of recovery |
| Constraints | Off by default. Capture fails closed for privileged changes. Scope, redaction and egress checks precede output. Delivery survives restart |
| Scope | Six release subsystems, three P1 stories, one destination per site or org, no historical backfill |

## Constitution Check

The constitution contains template placeholders and establishes no project-specific gates. Before research, the repository's existing architecture and feature requirements were used as the design constraints. The Phase 1 review confirms the design uses existing application layers and testing conventions and defines independent integrity custody, authorization boundaries, and auditable failure handling.

## Project Structure

| Path | Planned responsibility |
|---|---|
| `models/audit`, `modelmigration/v29` | Compliance envelope, selectors, outbox, holds, integrity state and upgrade coverage |
| `services/audit`, `services/cron` | Capture coordinator, query/export, transports, maintenance and verification |
| `services/auth`, `services/repository`, `services/org`, `services/packages`, `services/actions`, admin write paths | Inventory and instrument authoritative mutation and attempt boundaries |
| `modules/setting`, `custom/conf/app.example.ini` | Feature flag, operator policy and witness configuration |
| `routers/api/v1`, `routers/web/admin`, `routers/web/org/setting` | Scoped route and permission integration |
| `templates/admin/audit`, `templates/org/settings`, `templates/shared/audit`, `options/locale/locale_en-US.json` | Views, controls and status |
| `tests/integration/admin_audit_test.go` and companion coverage | Existing attribution/export regression tests and compliance scenarios |

Design artifacts live alongside this plan under `specs/001-audit-compliance-streaming`. See [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md).

## Implementation Design

1. **Capture and authorization (FR-001–007, FR-012).** Map each release action to a typed context schema and mutation boundary. Resolve actor, credential reference, source IP and scope from trusted application context. Authorize and query on stable org IDs before applying filters, pagination or aggregates. Reuse the same safe representation in query, export and delivery. Apply the compliance path once at the authoritative boundary to avoid duplicate capture from router and notifier hooks.
2. **Delivery (FR-008–010).** Insert event and delivery obligations atomically. Poll due rows through bounded leases and apply backoff independently per destination. Use the same operator policy for save, probe and delivery. Validate scheme, hostname, port and all resolved addresses against site policy, dial a validated address directly and verify the original TLS identity. Disable implicit proxies and redirects. Serialize sends with destination revision changes through a bounded in-flight lease and drain barrier. Report terminal disposition of old backlog before acknowledging a disable or replacement.
3. **Preservation (FR-011–012).** Share a database serialization boundary between hold and policy writes and cleanup eligibility decisions. Recheck age, holds and delivery state immediately before deleting. Include the purge evidence and deletion in the same SQL transaction. Compliance-off stops ordinary capture and new obligations. Keep evidence management available, retain active holds, and continue servicing existing delivery obligations. Record compliance transitions before activating a changed runtime state.
4. **Integrity and operations (FR-013–015).** Start verification enabled and require a configured witness on compliance enablement when verification is on. Hash canonical sanitized envelopes with sequence, epoch and previous digest. Validate trusted receipts and chain continuity to the authoritative witness head. Publish event volume, query and delivery counters, purge outcomes and hold coverage without raw event values. Separate pilot measurements from fast CI tests.

For a witnessed purge, snapshot the eligible set and submit a signed-receipt request for a purge authorization manifest. Reacquire the maintenance lock and recheck the entire set. Commit deletion and a matching purge journal entry only if eligibility is unchanged. Witness the committed journal entry and report an interrupted authorization or pending confirmation explicitly. A prepared manifest alone cannot account for missing evidence. Verify retained payload hashes, sequence coverage and committed purge journals against the witness, including the newest committed checkpoint. Flag unwitnessed ranges, disabled epochs and unavailable witness access separately from verified history.

## Release Gates

- Cover the full release inventory with attributable records or visible fail-closed outcomes. Exercise redaction, scope isolation and blocked destinations (SC-001–002).
- Measure query, usability and delivery targets in the pilot (SC-003–004).
- Demonstrate hold and pending-delivery protection and detect seeded edits, insertions, reorderings, truncations and deletions within witnessed history (SC-005).
