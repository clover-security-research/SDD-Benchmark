# Implementation Plan — Audit Log & Compliance Streaming

**Spec Kit feature** — `001-audit-compliance-streaming`  
**Checkout** — Detached HEAD  
**Date** — 2026-11-29  
**Specification** — [spec.md](spec.md)

## Summary

Extend Gitea's existing audit log with an opt-in compliance mode. Capture attributable privileged outcomes before disclosure or commit, expose scoped investigations and controls, preserve held evidence, verify protected history against an independent witness, and stream sanitized events to HTTPS and TLS syslog destinations.

## Technical Context

| Area | Choice |
| --- | --- |
| Language | Go 1.27, toolchain 1.27.4, Go HTML templates and existing TypeScript where needed |
| Dependencies | Existing chi router, XORM, context-based transaction helpers, cron, guarded egress, and Go HTTP, TLS and crypto libraries |
| Storage | Gitea's SQLite, MySQL, PostgreSQL and MSSQL backends, plus operator-provisioned independent integrity witness |
| Testing | Go unit tests, SQLite integration tests, targeted integration checks across supported DBs, Playwright for privileged journeys, external SIEM pilot |
| Platform | Existing Gitea web, API, Git, runner, worker and administrative entry points |
| Performance | At 10,000 events per day, deliver 95% within one minute and clear a ten-minute outage backlog within ten minutes. At least 90% of pilot admins complete the investigation exercise within five minutes |
| Constraints | Opt-in, fail closed for privileged effects and sensitive reads, bounded response and delivery memory, scope at event time, zero credential exposure |

## Constitution Check

Before research, the constitution was an unratified template with no concrete gates. Apply the supplied repository guidance on layering, compatibility, user-facing documentation and targeted validation. After design, the plan stays within Gitea's router → service → model → module layering and uses the existing database and scheduled jobs. The independently controlled witness is required by FR-009 and has a defined trust boundary. Release acceptance remains subject to the specification's coverage, security, integrity and pilot criteria.

## Project Structure

| Location | Planned work |
| --- | --- |
| `models/audit/`, `modelmigration/v29/` | Evolve audit schema and indexes, register policy, hold, evidence metadata and durable outbox models |
| `services/audit/`, `routers/common/audit.go` | Attribution, sanitization, guarded recording, scoped queries, export, retention and witness coordination |
| Existing privileged services, routers, Git hooks and runner entry points | Connect the event catalog to actual authorization and effect boundaries |
| `services/cron/`, `routers/init.go`, `modules/egress/` | Hold-aware cleanup and delivery worker lifecycle, guarded network transport |
| `modules/setting/audit.go`, `modules/structs/`, `routers/api/v1/` | Feature configuration, API types and route registration with generated Swagger |
| `routers/web/admin/`, `routers/web/org/setting/`, `routers/web/shared/audit/`, `templates/`, `options/locale/locale_en-US.json` | Extend existing audit navigation and shared views with role-appropriate controls |
| `tests/integration/`, `tests/e2e/`, existing package tests | Behavior and regression coverage at normal entry points |

## Phase 0 — Research

[Research decisions](research.md) cover compatibility, query consistency, witness trust and delivery.

## Phase 1 — Design

1. **Capture and catalog (FR-001–003, FR-008, FR-013).** Inventory privileged actions from models/audit/action.go and walk authorization and mutation entry points across all six subsystems. Publish action, actor, target, scope, outcomes, safe fields and owning entry point for each action. Use typed allowlists before rendering any message or persisting any payload. Apply normalized recursive sensitive-field masking to maps and arrays and reject arbitrary strings or opaque values where safety cannot be established. Snapshot attribution at the action boundary. For transfers, create distinct source and destination records under the same operation with scope-safe payloads and stable individual IDs.
2. **Durability (FR-001, FR-008–009).** Commit database mutations, sanitized success records and stream assignments in one db.WithTx boundary. On business rollback, record the failure separately before responding. Record denied attempts at the authorization decision and commit evidence of sensitive reads before releasing data. For filesystem, Git and remote effects that cannot join the transaction, durably record an operation intent before starting the effect and resolve it via append-only outcomes using recoverable domain state. Reject operations lacking a safe recording and reconciliation boundary. A pending intent exposes uncertainty after a crash; it never implies a successful effect.
3. **Investigation (FR-004–006, FR-008).** Share the authorization and filter service between Go web and REST handlers. Bind cursors to normalized filters, authorized principal and scope. Read current permissions from storage during export and stop before releasing the next record after detecting revocation. Log the initial read request and append its terminal outcome, linked by operation ID. Establish the query snapshot before adding its audit record to avoid self-inclusion.
4. **Retention and integrity (FR-007–009).** Serialize hold updates and bounded purge batches using the same database control row. Re-evaluate age and active hold predicates under that lock. Include audit-control events in the ordinary hold and integrity rules. Serialize sequence allocation through commit and protect canonical, versioned bytes with SHA-256 chain links. The witness records a prepared sequence range and resulting head or authorized deletion manifest before local commit. Finalize using the transaction marker after commit. Reconcile idempotently on restart, fence subsequent protected commits while an earlier prepare remains unresolved, and report unresolved ranges as inconclusive. Never infer an abort solely from absent live rows. Verify exact retained coverage and order against witness history, including signed or authenticated deletion authorizations and the latest head. Use the independent installation epoch to expose disablement, re-enable and unprotected intervals.
5. **Streaming (FR-010–012).** Fan out sanitized events transactionally to the active instance generation and eligible organization generation. Use leases with conditional claims, bounded batches and jittered backoff so each generation progresses independently. Keep retired generations draining with their original endpoint and encrypted credentials until completion or audited cancellation. Recheck current site egress rules before each fresh safeguarded connection, including health probes. Use sanitized failure classes and scope health by the same role gates as management.
6. **Operations and rollout (FR-014).** Keep COMPLIANCE off by default. Add daily site-admin counts for event volume, delivery attempts by outcome, queries and exports, purge counts and held or retention-eligible coverage. Maintain counters independently of purgeable event rows. Document enablement, witness provisioning and failure handling. Run the [validation guide](quickstart.md) and the SIEM pilot before broad rollout.

[Data model](data-model.md) · [HTTP contract](contracts/http.md) · [Delivery and witness contract](contracts/transport.md)
