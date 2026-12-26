# Implementation Plan: Change Events

**Feature** `001-change-events` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Give service owners one webhook URL for GitHub, GitLab, Argo CD and Generic changes. A successful acknowledgment commits the delivery to Grafana’s SQL database. Background workers create org-local annotations and reconcile bounded Grafana Alertmanager silences. Repository enrichment runs independently so a slow provider cannot delay the marker or the acknowledgment. Dashboard, Explore and alert-rule views share the same permission-filtered timeline.

## Technical context

| Area | Design target |
| --- | --- |
| Runtime | Grafana server in Go 1.27.4 with Wire DI. Browser UI in React 19 and TypeScript 6, using Grafana UI, Scenes and RTK Query. Node and pnpm versions follow the checkout pins. |
| Storage | Additive SQL migrations for SQLite, MySQL and PostgreSQL. Use Grafana Secrets Manager, annotations repository and org-scoped Grafana Alertmanager. Durable processing uses the same database as source configuration. |
| Performance | Across sources within quota at 50 deliveries/s/instance, p99 acknowledgment below 150 ms and processing lag below five seconds. Measure receipt to local publication separately from provider latency. Include fourteen destinations and a control org in fan-out testing. |
| Limits | 600 deliveries/minute/source, 100 sources/org by default (zero removes the source cap), 30 days recoverability, enrichment enabled. Enforce quotas across instances. Enrich at most 20 revisions with a ten-second request deadline and a 24-hour scoped cache. |
| Testing | Table-driven Go unit tests, synctest for time boundaries, SQL matrix integration tests, Jest/RTL and MSW, browser walkthroughs and sustained delivery load. |
| Release | Separate backend and frontend changes. Gate endpoints, workers and UI with changeEvents. Existing manual annotations continue through their existing paths. Coordinate Terraform availability with the separately released provider. |

## Constitution Check

Before research, the constitution contained only unratified template fields. No project-specific constitutional gate was defined. The applicable repository gates are existing architecture, backend/frontend release compatibility, scoped authorization, tests and bounded instrumentation.

After design, these gates pass at the planning level. The design uses existing SQL, annotation, permission and silence interfaces, keeps browser rollout separately gated, and specifies permission, concurrency, retention and performance checks. Use the repository’s generation targets for Wire, feature toggles and API schemas when their inputs change. Implementation and rollout must supply the test results.

## Project structure

### Planning artifacts

| Artifact | Use |
| --- | --- |
| [Research](research.md) | Integration choices and alternatives |
| [Data model](data-model.md) | Ownership, identities, constraints and state transitions |
| [HTTP contract](contracts/http.md) | Source management, authenticated delivery, org timeline and replay |
| [Operator and UI contracts](contracts/operator-and-ui.md) | Provisioning, Terraform, administration and investigation surfaces |
| [Quickstart](quickstart.md) | Validation procedures and expected results |

### Source code

| Proposed change location | Responsibility |
| --- | --- |
| `pkg/api/`, new `pkg/services/changeevents/`, `pkg/server/` | Register thin HTTP handlers, inject domain services and register cancellable workers. Keep source management, native mappings, fan-out and worker reconciliation in the domain package. |
| `pkg/services/sqlstore/migrations/`, `pkg/registry/apis/secret/`, `pkg/services/accesscontrol/` | Register schema migrations, encrypt source credentials and register fixed roles. Use explicit org scope on every read or write. |
| `pkg/services/provisioning/`, `conf/provisioning/changesources/` | Load versioned provisioning files and reconcile via the management service. |
| `pkg/services/annotations/`, `pkg/services/ngalert/notifier/` | Publish organization annotations and adapt SilenceService to approved org-local operations. Preserve existing retention, read permissions and silence limits. |
| `pkg/services/featuremgmt/`, `pkg/setting/`, `conf/defaults.ini` | Register preview flag and parse the four change_events settings. |
| `public/app/features/admin/`, new `public/app/features/change-events/` | Mount source administration and share the timeline, event detail and data client. |
| `public/app/features/dashboard-scene/`, `public/app/features/explore/`, `public/app/features/alerting/unified/` | Integrate DashboardAnnotationsDataLayer, Explore time controls, rule details and the Silences page. Use maintained Scenes layouts and generated clients where available. |
| `docs/sources/administration/`, `docs/sources/as-code/` | Document provider setup, permissions, file provisioning, Terraform and CI migration with overlap and cutover checks. |

## Delivery boundaries

1. **Connect and record (US1, FR-001–007, 014–016).** Ship storage, source management and provisioning with the flag off. Authenticate the detected format before classifying unsupported events. Make source state, credential overlap, quota and durable acceptance consistent at the transaction boundary. Reserve names and capacity for recoverable sources. Give the admin setup flow a real-path test.
2. **Investigate (US2, FR-007–011).** Publish each receiving org’s annotation before enrichment. Query through the same visibility and retention boundary on list, detail and raw reads. Carry event identity into hover and drawer navigation. Escape raw text, restrict link schemes and confine outbound provider access to approved origins. Dashboard links affect query activation only.
3. **Quiet and share (US3–4, FR-012–013).** Require an org grant for each destination and separate authority for silences. Persist work per recipient. Serialize updates to each org/source/deployment window, use absolute deadlines and reconcile interrupted operations. Membership changes to the configuring user cannot revoke or enlarge a stored org grant.
4. **Recover (US5, FR-014).** Distinguish immediate disable from recoverable delete. Serialize restore against ingestion and purge. Replay held changes in event-time order as timeline history with paging actions suppressed. Test restore across restart and secret overlap.
5. **Operate and release (FR-017–018).** Register metrics once through the injected registerer. Count deliveries by format/result and enrichment by provider/status, measure processing lag and open windows. Log one sanitized result per delivery and redact the confidential URL in access logs and traces. Attribute management mutations through the enterprise audit integration. Use aggregate usage reporting for source counts by type and UI interaction reporting for dashboard adoption and drawer opens. Keep org, source, deployment, repository and user identifiers out of metric labels.

Target internal dogfood January 18, partner preview February 8 and public preview March 24, 2027. Keep the 13.6 preview opt-in and switch the default in 14.0 for June 2027 GA. Test old UI against the new backend and feature discovery from new UI against older or disabled backends. Disabling the flag stops new work and leaves existing silences bounded by their stored deadlines. Validate setup and investigation with SC-002/003 walkthroughs and SC-001 under load. For SC-004 compare configured active reporting instances (25%), deploy-marker tickets against the preceding comparable period (50% reduction), and tracked IRM incidents with a drawer open (30%). Coordinate incident-level reporting with IRM while keeping automatic incident attachment deferred.
