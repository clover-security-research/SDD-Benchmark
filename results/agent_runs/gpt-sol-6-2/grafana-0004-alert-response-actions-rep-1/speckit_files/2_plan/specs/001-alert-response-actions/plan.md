# Implementation Plan — Alert Response Actions

**Spec Kit branch** `001-alert-response-actions` | **Checkout** detached at `688b14290a6` | **Date** 2026-12-08 | [Specification](spec.md)

## Summary

Add an organization action library and rule attachments for Grafana-managed alerts. Use durable shared SQL state for firing and resolve deduplication, approvals, execution attempts and history. Execute constrained HTTP requests and typed Grafana operations. Add authenticated library, launch and approval workflows and account-free confirmation for routine notification responses.

## Technical Context

| Area | Repository baseline and design |
|---|---|
| Language | Go 1.27.4 per `go.mod`, TypeScript 6, React 19, Node 26.13.0 and pnpm 12.21.0 |
| Dependencies | Grafana ngalert, sqlstore, access control, secrets, notification delivery and Grafana operation services. React Hook Form, generated RTK Query, Grafana UI and OpenFeature. |
| Storage | Additive sqlstore migrations for SQLite, PostgreSQL and MySQL. Replicas must share a transactional store in HA. Rule attachments travel with the rule definition. |
| Testing | Go unit tests, SQL matrix integration tests, Jest/RTL and MSW, Playwright alerting scenarios, provider acceptance tests in the provider repository |
| Platform and scope | Grafana Cloud and self-managed, single-node and HA, Grafana-managed rules |
| Capacity and constraints | 60 attempts per rolling minute per org by default, 30 days of history, 4 KiB maximum response body preview, 10 s default and 60 s maximum HTTP timeout. Network work stays outside scheduler and database transactions. |

## Constitution Check

**Before research.** The constitution file is an unfilled template. Apply repository and alerting guidance as the operative checks. Use existing services and supported data stores, preserve org isolation and rule authorization, plan tests for new behavior and coordinate separate backend and frontend PRs.

**After design.** Pass. Design uses existing languages and dependencies, additive schemas with empty defaults, generated interfaces, scope checks at effect boundaries and targeted security and concurrency tests. Backend contract lands before frontend enablement. Attachment writes remain gated until all writers can round-trip them. No exception needs complexity tracking.

## Project Structure

```text
specs/001-alert-response-actions/
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   └── interfaces.md
└── quickstart.md

pkg/services/ngalert/
├── api/                 # Authenticated routes, DTOs and provisioning mappings
├── accesscontrol/       # Action grants and rule scope checks
├── models/              # Rule attachment schema
├── notifier/            # Link context, preview and delivery integration
├── responseactions/     # Proposed domain service, workers and operation adapters
├── schedule/            # Scheduled observation hook
└── store/               # SQL persistence
apps/alerting/rules/     # Rule API schema and conversions
pkg/services/sqlstore/migrations/ualert/
pkg/services/featuremgmt/
pkg/setting/
pkg/server/              # Wire lifecycle
packages/grafana-api-clients/
public/app/features/alerting/unified/
e2e-playwright/alerting-suite/
docs/sources/alerting/
```

## Implementation Design

1. **Persistence and policy (FR-001–005, FR-016–017).** Add org-scoped library CRUD, typed inputs, secret references and approval configuration. Define read/write/approve grants and operator destination policy. Register feature settings and make disabled behavior consistent in API, workers, evaluator, notifier and UI.
2. **Rules and lifecycle (FR-006–010).** Round-trip attachments through rule stores, schemas, provisioning and export. Create immutable run snapshots for tests, manual starts and automatic transitions. Use transactional episode and decision arbitration, leased execution, shared quota and cleanup. Use the same validation and approval path for every trigger.
3. **Notifications (FR-011–013).** Enrich eligible Grafana-managed alerts with request-scoped response link data. Render controls in Slack bot and webhook, Teams and HTML email and named links in webhook JSON. Coordinate missing renderer and template hooks with the pinned Grafana alerting library. Send approval links to configured eligible Slack/Teams destinations and support thread updates where the integration can post them. Validate and render custom helper calls in preview without minting usable links. Integrate acknowledgement into history and use the existing silence service.
4. **Run evidence and frontend (FR-014–016).** Expose one redacted projection with server-side filtering, cursor pagination and rule authorization before page construction. Use the unified alerting editor, list, instance and rule surfaces for attachments, confirmation, decisions and history. Add the org library and Runs views. Use generated clients, permission helpers, i18n and scoped cache invalidation or polling for changing run states.
5. **Delivery and verification (FR-017–019, SC-001–005).** Register bounded metrics by type, trigger, state, decision and operation with Grafana's supplied registerer. Put org/rule/action/run identifiers in structured summaries and use aggregate counters for usage reporting. Generate Wire, API clients and feature toggles where changed. Coordinate Terraform acceptance and document configuration, permissions, decisions, debugging and authorized AWX, Rundeck, Jenkins, GitHub and Kubernetes integrations. Keep the flag off for public preview 13.3 and coordinate the GA 13.5 default change with rollout validation.

## Design Artifacts

[Research](research.md) · [Data model](data-model.md) · [Interface contracts](contracts/interfaces.md) · [Validation guide](quickstart.md)
