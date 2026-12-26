# Implementation Plan: Audit Log & Compliance Streaming

**Feature** `001-audit-compliance-streaming` · **Date** 2026-12-25 · **Release** Gitea 1.29 · [Specification](spec.md)

## Summary

Extend Gitea's audit pipeline so every successful privileged change leaves durable, redacted evidence. Capture denials at the authorization decision, preserve ownership as of the event and share one scoped query between the UI and NDJSON export. Use database-backed delivery and an independently administered witness for evidence that must survive local deletion.

## Technical Context

| Area | Design |
| --- | --- |
| Runtime | Existing Go module (Go 1.27, toolchain 1.27.4), chi routing, Gitea web contexts, Go HTML templates and English locale. |
| Persistence | XORM models on SQLite, MySQL, PostgreSQL and SQL Server. Use transaction contexts and portable conditional writes. Bound query pages, cleanup transactions and worker batches. |
| External interfaces | Session-authenticated administration, HTTPS NDJSON, TLS syslog, independently controlled witness. Use existing network policy and Go TLS libraries. |
| Release targets | Reconcile every supported privileged path, expose zero test secrets or cross-org IDs/counts, and complete the org review within five minutes. In the pilot, deliver 95% within one minute and recover every pending ID after a 15-minute outage and restart. |
| Validation | Go unit tests for schemas, rendering, framing and policy. Integration tests for transactions, auth, migration, workers and cleanup across database engines. Use a pilot with real collector receipts for timing. |

## Constitution Check

Before research, the repository constitution contained an unratified template with no defined principles. The applicable gates come from the feature specification and repository instructions. The design uses the existing stack, the repository guides and documented GitHub and GitLab prior art. Post-design review maps FR-001–014 and SC-001–005 below. No constitution exception is required. Runtime acceptance remains part of implementation.

## Project Structure

| Repository path | Planned responsibility |
| --- | --- |
| `modules/setting/audit.go`, `custom/conf/app.example.ini` | Bootstrap defaults, explicit operational settings and activation reconciliation. |
| `models/audit`, `models/user`, `modelmigration` | Evidence, sequence, subscriptions, policies and user classification. Verify additive schema on existing installations and version migrations where required. |
| `services/audit`, domain services, `routers/common`, `routers/api`, `routers/private`, `cmd` | Strict recording, authorization failures, attribution, durable external-side-effect handling and coverage instrumentation. |
| `modules/egress`, `services/cron`, `routers/init.go` | Checked connections, recoverable worker lifecycle and scheduled retention. |
| `routers/web`, `templates/admin/audit`, `templates/shared/audit`, `templates/org`, `options/locale/locale_en-US.json` | Scoped investigation, export, management and health. |
| `tests/integration`, model and service package tests | Release coverage matrix, upgrade checks and acceptance scenarios. |

## Implementation sequence

1. **Establish coverage and compatibility (FR-001–003, FR-013).** Inventory each privileged operation by domain, entry point, authorization decision, mutation owner, actor source and test. Start with the action registry and audit callers, then independently inspect routes, services, notifications, CLI, Git hooks, syncs, runners and cron for unrecorded paths. Include elevated reads, session/token issuance, denied operations, packages, Actions settings and both service-account transitions. Site admin alone changes the classification. Preserve actor type at event time. A single operation owner emits success once even when invoked through multiple adapters.
2. **Make evidence a prerequisite.** Propagate errors through the mutation's outer transaction. Record denials separately from rolled-back changes. Before a nontransactional filesystem, Git or remote side effect, commit a redacted intent with an operation ID, then finalize its observed outcome. On restart reconcile outstanding intents against the actual effect before any retry. Surface indeterminate outcomes to operators. Stage credential issuance before exposing usable credentials. Never log raw request data on failure. Write summaries only from sanitized structured fields.
3. **Implement scoped investigation (FR-004–006, FR-014).** Reuse route guards and list templates, with event-time organization predicates applied in SQL before aggregation or serialization. Restrict old audit views to their appropriate legacy dataset. Share the immutable event projection, filters and authorization with exports. Count usage without recursively recording reads of the dashboard.
4. **Protect and verify (FR-010–013).** Introduce the control history, independent receipts and hold-aware expiry before enabling compliance retention. Partition the existing delete-old-audit-events path so it cannot directly delete compliance records. Test concurrent hold changes and crash recovery on all supported database engines. Refuse destructive work when independent evidence is unavailable. Preserve history and pending deliveries across disable/re-enable boundaries.
5. **Deliver and measure (FR-007–009, FR-014).** Enqueue redacted projections transactionally for each matching destination. Drain each subscription independently. Run policy checks for save, probe and actual send, and expose receiver-specific health. Exercise both wire formats and compare collector IDs with scoped exports.

## Phase outputs

[Research decisions](research.md) · [Data model and evidence lifecycle](data-model.md) · [Administration contract](contracts/admin.md) · [Collector contract](contracts/delivery.md) · [Validation quickstart](quickstart.md)
