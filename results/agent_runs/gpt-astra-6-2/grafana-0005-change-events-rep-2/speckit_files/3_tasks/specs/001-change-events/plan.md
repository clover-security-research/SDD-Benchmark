# Implementation Plan: Change Events

**Feature** `001-change-events` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Accept delivery-tool webhooks under a stable org-owned source and acknowledge after durable admission. Project each accepted change to one local annotation per authorized org. Use those annotations for dashboard markers, Explore and rule context. Enrich asynchronously and manage a separate, opt-in Alertmanager silence per deployment and org.

## Technical Context

| Area | Design |
| --- | --- |
| Languages and runtime | Go 1.27.4, TypeScript 6, React 19, Node 26.13.0 and pnpm 12.21.0, using the checkout's pinned workspace dependencies. |
| Platform | Grafana OSS/Enterprise server and browser UI. Multiple instances can share one database. Grafana Alertmanager is needed for quiet windows only. |
| Storage | Portable SQL migrations for SQLite, MySQL and PostgreSQL, existing annotation repository, Grafana encrypted secrets and per-org Alertmanager. |
| Testing | Go unit and database-matrix integration tests, synctest for expiry and rotation, frontend RTL/Jest/MSW, Playwright for cross-surface journeys. Exercise HA retries and migration-routed annotations. |
| Performance and scale | 50 deliveries/s/instance across sources under quota, p99 acknowledgment <150 ms and processing lag <5 s. Verify with owner plus 14 destinations. Isolate marker/window work from slow enrichment with separate bounded pools. |
| Configuration | Under change_events expose deliveries_per_minute=600, max_sources_per_org=100 (0 unlimited), deleted_retention_days=30, enrichment_enabled=true. Apply the rate budget per source across replicas and the source cap transactionally per owning org. |

## Constitution Check

Pre-research gate passed. The constitution file is an unratified template with no operative project principles. Apply the supplied repository instructions, including Go service boundaries, database-matrix tests, bounded metrics, scoped frontend guidance, separate frontend/backend PRs and human review before push.

Post-design gate passed. Management rules live in a shared service. The plan uses existing annotation read/retention and silence authorization paths and leaves unified storage interfaces intact. Backend contracts can ship behind the disabled flag before frontend adoption. Test strategy and operational gates are below. No exception requires complexity tracking.

## Project Structure

| Location | Planned change |
| --- | --- |
| `specs/001-change-events/` | [Research](research.md), [data model](data-model.md), [HTTP contract](contracts/http.md), [declarative contract](contracts/provisioning.md), [validation guide](quickstart.md). |
| `pkg/services/changeevents/` (new), `pkg/api/`, `pkg/server/` | Domain types, normalizers, source/grant authorization, credentials, admission, store, workers, API handlers and Wire/background service registration. |
| `pkg/services/sqlstore/migrations/`, `pkg/services/annotations/`, `pkg/services/ngalert/notifier/` | Add feature tables and portable indexes. Adapt existing annotation repository and SilenceService at the domain boundary. |
| `pkg/services/provisioning/`, `conf/provisioning/`, `pkg/setting/`, `conf/defaults.ini` | Source file reconciliation, configuration parser and defaults. |
| `pkg/services/featuremgmt/registry.go`, `pkg/services/navtree/`, `public/app/routes/routes.tsx` | Register changeEvents, management navigation and gated routes. |
| `public/app/features/change-events/` (new), `public/app/features/dashboard-scene/`, `public/app/plugins/datasource/grafana/`, `public/app/features/explore/`, `public/app/features/alerting/unified/` | Shared timeline drawer, source management, Changes annotation query, toolbar triggers, rule details and local silence links. |
| `docs/sources/` | During implementation, document migration from CI annotation calls, credential handling, provider setup, file/Terraform lifecycle and rollback. |

## Implementation design

1. **Source setup and lifecycle (FR-001–005, 014–016).** Declare fixed:changesources:reader and fixed:changesources:writer with org-admin defaults, writer including reader actions. Gate navigation and handlers separately. List eligible memberships, then validate destination grants in each target org. Keep credentials encrypted through Grafana's secrets service. Recently deleted is a recoverable state independent of enabled. Use one shared lifecycle implementation for API, startup provisioning and the provider client.
2. **Admission and fan-out (FR-004–008, 016).** Bound request bytes, authenticate selected format, normalize, merge labels and snapshot source revision. Under a source lock, check lifecycle, rate budget and grants and commit all destination work before 202. Use the [HTTP contract](contracts/http.md) for ignored inputs and errors. Workers lease by org/event and pass scoped identities. Store opaque event correlation in annotation Data and an internal correlation tag for uncertain-create lookup. Persist the local annotation ID before marking work complete. Serialize reconciliation, adopting existing correlated effects on recovery. Test ambiguity and storage visibility delays before release.
3. **Enrichment (FR-010–011).** Queue up to 20 distinct commit references per event. Choose detected provider for GitHub/GitLab where applicable, use configured type preference for ambiguous references and GitLab then GitHub for Generic/Argo sources. Build requests from trusted origins and encoded repository components. Verify the effective destination on every request, disable redirects, enforce a ten-second deadline per request, bound bytes read and respect provider throttling. Partition cache by origin/repo/revision and authorization generation. Keep the marker visible on failure. Redact credentials and control characters, bound diagnostics to 2 KB and render as text.
4. **Quiet windows (FR-012–014).** Reconcile receipt-ordered transitions independently in each target org through SilenceService. Use equality matchers on all merged non-internal labels. Skip a start with missing ID or an empty matcher set, and reject label values that could turn a scoped quiet period into a catch-all. Persist intent and correlate ambiguous creates by the local event link. Show “Created by change source <name> for deployment <id>” with that link in Silences. Use Alertmanager expiry as the deadline even during an outage.
5. **Investigation surfaces (FR-008–010).** Add a named Changes query to the built-in Grafana annotation editor and evaluate it against the same service coverage rules as the timeline. Derive automatic query enablement from linked dashboard/folder UIDs at load. Seed it on new service-variable dashboards and deduplicate manual and automatic queries across save/reload. Preserve hand-built annotations and respect dashboard editor rights. Render the same React drawer beside the dashboard time picker and in the active Explore pane, driven by its range, service/environment options and search. Marker click opens local details. Explore supports a change-tag Annotations query and optional graph overlays. RuleDetails reads its service over now minus six hours. Use RTK Query, Grafana UI and useStyles2.
6. **Operations and rollout (FR-017–018).** Inject a Prometheus registerer once per service. Count deliveries by enumerated format/result and enrichment by provider/status, expose oldest pending age in seconds and a count of active windows. Keep org, UID, repo, labels and deployment IDs out of metric dimensions. Emit one structured informational log per ingest with source UID, format and outcome. Emit actor, org, source and mutation at committed create/update/delete/restore/rotation through an Enterprise auditing adapter. Aggregate source counts per org/type and dashboard adoption through usage stats, report drawer opens through UI interaction telemetry without event payloads. For SC-004 compare reporting instances with a source to all active reporting instances (25%), support ticket rates over equal pre-preview/GA periods (50% reduction), and distinct tracked IRM incidents with drawer opens to all tracked incidents (30%, subject to authorized telemetry linkage).
7. **Delivery sequence.** Ship additive migrations, API and workers first, then provisioning/provider integration and the UI in independently gated changes. Regenerate Wire and feature flags. Exercise dogfood January 18, design partners February 8 and public preview March 24, 2027. Default changeEvents off for 13.6 preview and on for 14.0 at June GA after validation. When gated off, stop admission, worker claiming and feature UI. Preserve queued work for re-enable, honor expiry on recovery and leave historical annotations readable through existing APIs. Migration guide should show a parallel trial, tag verification and removal of the old CI annotation step after cutover.
