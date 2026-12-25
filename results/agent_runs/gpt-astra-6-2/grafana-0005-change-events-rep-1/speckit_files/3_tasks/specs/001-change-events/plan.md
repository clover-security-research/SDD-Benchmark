# Implementation Plan: Change Events

**Branch**: `001-change-events` (Spec Kit feature, detached Git checkout) | **Date**: 2026-12-24 | **Spec**: [Change Events](spec.md)

## Summary

Accept authenticated deployment and configuration changes at one URL per organization-owned source. Acknowledge after durable admission, then publish a searchable organization annotation in each authorized destination. Enrich asynchronously and drive ordinary Alertmanager silences from ordered deployment transitions. Ship the backend contract before enabling its React surfaces.

## Technical Context

| Area | Choice |
|---|---|
| Platform | Grafana Go 1.27.4 server and browser frontend, TypeScript 6, React 19, Node 26.13.0 and pnpm 12.21.0 |
| Dependencies | Existing SQL store, Secrets Manager, annotation migration repository, Grafana Alertmanager, accesscontrol fixed roles, Wire, Dashboard Scenes, RTK Query, Grafana UI |
| Storage | Portable SQL migrations, durable work rows, native annotations and native silences. See [data model](data-model.md). |
| Testing | Go unit tests with testing/synctest for clocks, SQL matrix integration suites, Jest/RTL with MSW, Playwright and paced intake load test |
| Capacity | 50 deliveries/s/instance, acknowledgement p99 below 150 ms, processing lag below 5 s. Validate fourteen additional destinations plus owner. |
| Limits | Default 600 deliveries/min/source, 100 sources/org (zero unlimited), 30-day deleted retention and enrichment enabled. Keep slow provider I/O outside receipt and publication. |

## Constitution Check

**Before research:** Pass. The repository constitution is an unratified template with no operative principles. Apply the supplied AGENTS.md conventions for colocated tests, modular Go services, scoped access, observability and separate backend/frontend PRs.

**After design:** Pass. The proposed worker uses Grafana's SQL deployment footprint, and the reader enforces existing annotation access. Integration tests cover mixed storage paths, replay, partial failure and org isolation. Changes to alerting UI follow its scoped guidance. Additive backend contracts allow independent frontend rollout. No gate exceptions.

## Project Structure

Planning artifacts are [research](research.md), [data model](data-model.md), [intake contract](contracts/intake.md), [management and query contracts](contracts/management-and-queries.md) and [quickstart](quickstart.md).

| Repository location | Planned change |
|---|---|
| pkg/services/changeevents/ (new), pkg/api/, pkg/server/ | Domain service, admission, normalization, durable worker, provider clients, thin HTTP handlers and Wire registration |
| pkg/services/sqlstore/migrations/, pkg/services/annotations/, pkg/services/ngalert/notifier/ | Source and work storage, idempotent org annotation projection and scoped silence reconciliation |
| pkg/services/accesscontrol/, pkg/services/provisioning/, conf/provisioning/ | Fixed roles, grant checks and YAML reconciliation through the same service |
| pkg/services/featuremgmt/registry.go, conf/defaults.ini, pkg/setting/ | Register changeEvents, parse and validate limits and retention. Regenerate toggles and Wire with make gen-feature-toggles and make gen-go. |
| public/app/features/change-events/ (new), public/app/routes/, pkg/services/navtree/ | Administration → Change events, Recently deleted, org picker, setup/copy/test controls and shared drawer/detail |
| public/app/features/dashboard-scene/, public/app/features/explore/, public/app/plugins/datasource/grafana/ | Scene annotation layer, time-picker controls, dashboard serialization and Explore search |
| public/app/features/alerting/unified/components/ | Six-hour service history on rule details, source comment and event link on Silences |
| pkg/infra/usagestats/, docs/sources/ | Aggregated adoption statistics, operator setup and annotation migration guide |

## Delivery design

1. **Connect sources (FR-001–007, 013–015).** Introduce migrations, protected credentials, source management, durable admission and YAML provisioning. Validate quotas atomically and bind grants to receiving organizations. Use the documented management contract as the downstream Terraform provider acceptance target. UI offers tool-specific setup independently of detected format.
2. **Investigate changes (FR-008–011).** Write a safe annotation per destination, retaining original bytes behind a separate owning-org check. Use provider repository/revision from each delivery, up to twenty distinct commits. Prefer the configured provider for GitHub/GitLab, try GitLab then GitHub for Generic/Argo. Set ten-second request deadlines, bounded concurrency, tenant-scoped 24-hour cache and redacted diagnostics capped at 2048 bytes. Render user/provider strings as text and validate link schemes.
3. **Dashboard and Explore.** Add Changes to the annotation layer for new dashboards with a service variable and for directly/folder-linked dashboards. Persist editor selection across both dashboard schemas, deduplicate the layer and respect explicit overrides. Evaluate folder membership at display time. Put the drawer beside the time picker on every dashboard and in Explore. Reuse service/env/kind/time/text filters, hover summary and detail with commit, PR/MR, diff, source, labels, links and receipt time. Explore graph markers are opt-in. Read alert-rule service labels for the six-hour query. Keep hand-authored annotations intact.
4. **Quiet rollouts (FR-012–013).** Apply the deploy-window state machine separately for every destination. Use the organization's grant after creator departure. Reconcile retries against the existing silence ID and absolute deadline. Validate matching and nonmatching alerts in the native notification path.
5. **Operate and release (FR-015–017).** Use promauto.With on an injected registerer for deliveries by format/result, receipt-to-projection lag, enrichment requests by provider/status class and current open windows. Bound all dimensions to enums, aggregate the gauge without double-counting worker replicas, and keep UIDs in structured logs only. Emit one credential-free admission log per delivery and enterprise audit events with actor for create/update/delete/restore/rotation. Count sources by type per org through usage reporting, report dashboard adoption and drawer opens via reportInteraction, subject to telemetry settings. Measure SC-004 against reporting active instances, equal-length ticket periods and distinct tracked IRM incidents with drawer opens.
6. **Rollout gates (2027).** Dogfood January 18 after lifecycle and isolation validation. Design-partner preview February 8 after fourteen-destination and replay checks. Ship 13.6 public preview March 24 default-off. Gate June 14.0 default-on on performance, provider compatibility, Terraform support and migration documentation. Track GA targets of 25% instance adoption, 50% fewer support tickets and drawer use in 30% of tracked incidents. Migration guide maps existing annotation fields to Generic payloads, verifies a test marker, then switches off the old CI step to avoid duplicates. Disabling ingestion preserves retained history for rollback.
