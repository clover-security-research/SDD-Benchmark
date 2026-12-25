# Implementation Plan: Change Events

**Branch** `001-change-events` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Accept authenticated changes into a durable SQL queue. Publish one ordinary annotation per approved org, reconcile optional Grafana Alertmanager silences and enrich asynchronously. Share the same permission-filtered timeline across dashboards, Explore and alert details.

## Technical Context

- **Languages** Go 1.27.4, TypeScript 6, React 19.2.8, Node 26.13.0 and pnpm 12.21.0.
- **Dependencies** Grafana HTTP routing, Wire, access control, secrets, sqlstore, annotations, ngalert, Scenes, RTK Query, Emotion and Grafana UI.
- **Storage** SQLite, PostgreSQL and MySQL with additive migrations and existing annotation retention.
- **Testing** Go testing/synctest, SQL matrix, Jest, React Testing Library, MSW and Playwright.
- **Platform and scope** Grafana server including multiple replicas and browser clients. Four formats, 100 sources per org by default, fourteen additional orgs in distribution trial.
- **Performance** At 50 deliveries/s/instance target p99 below 150 ms to acknowledge and visibility within five seconds. Keep remote calls outside admission.
- **Constraints** Immediate lifecycle enforcement, destination consent, protected evidence and bounded suppression. External Terraform and Enterprise integration require coordinated releases.

## Constitution Check

Before research, pass. The constitution is an unfilled template with no ratified gates. Apply AGENTS.md conventions for service boundaries, tests, generation and separate backend/frontend PRs. After design, pass. Existing frameworks and permission checks remain in place, with additive storage and independently gated clients. No exceptions required.

## Project Structure

### Documentation (this feature)

- [Phase 0 decisions](research.md)
- [Phase 1 data model](data-model.md), [interface contracts](contracts/api.md) and [validation guide](quickstart.md)

### Source code (repository root)

| Area | Planned changes |
|---|---|
| pkg/services/changeevents/ | New domain service, provider adapters, SQL store, worker pool, cleanup and metrics |
| pkg/api/, pkg/server/wire.go, pkg/services/accesscontrol/ | HTTP bindings, service registration, fixed reader and writer roles, admin defaults |
| pkg/services/sqlstore/migrations/, pkg/services/provisioning/, pkg/setting/, conf/defaults.ini | Schema, reconciliation and instance configuration |
| pkg/services/annotations/annotationsimpl/, pkg/services/ngalert/notifier/ | Transaction propagation and silence adapter |
| pkg/services/featuremgmt/, public/app/core/ | Toggle, routes and navigation |
| public/app/features/changeEvents/ | New management forms, timeline, detail components and RTK Query endpoints |
| public/app/features/dashboard-scene/, public/app/features/explore/, public/app/features/alerting/unified/ | Layer, time picker actions, alert rule panel and Silences links |

Keep tests beside their packages. Use existing Go and pnpm workspaces. Deliver API and workers first, then UI in a separate PR tolerant of unavailable endpoints.

## Implementation sequence

1. **Control plane (FR-001–006, 020, 025–026).** Register changeEvents and [change_events] settings deliveries_per_minute=600, sources_per_org=100 (0 unlimited), deleted_retention_days=30 and enrichment_enabled=true. Centralize validation, role checks, quota locks, credential swaps, deletion and grants across all channels. Reread authoritative state on admission, including after signature verification. Audit actor, org, UID, operation and result for Enterprise lifecycle mutations including restore and rotation. Exclude secret fields.
2. **Admission and publication (FR-007–013, 021).** Follow the [contract](contracts/api.md). Exclude confidential paths from request logs, proxy logs, traces and analytics. Bound request reads and validate labels and annotation tag limits before commit. Atomically snapshot recipients, source version and normalized content. Use service-lifetime workers with fair per-org concurrency, bounded attempts per claim and independent retries. Recheck destination generation and lifecycle before side effects. Fence revocations against in-flight writes. Commit SQL Save, tags and mapping together, testing rollback. Require event-key deduplication for alternate writers before enabling them. Leave dashboard UID empty. Emit change, change_kind:value, change_source:name and applicable service:value and env:value tags. Keep safe source UID and event ID in annotation metadata.
3. **Investigation (FR-014–019).** Index projected search fields per org, parameterize literal searches and intersect results with live annotations. Fetch up to 20 distinct revisions per event with ten-second lookup deadlines. Use configured GitHub or GitLab provider, otherwise GitLab then GitHub. Allow public endpoints and admin-approved exact origins including ports. Build API paths from validated project components, enforce destination policy at dial time and disable redirects. Send tokens only to bound HTTPS origins. Explicit HTTP exceptions are anonymous. Extract allowlisted diagnostic fields from the first 2048 response bytes, redact secrets and fall back to a safe status. Update search context without delaying markers.
4. **Quiet windows (FR-022–024).** Use the [window transitions](data-model.md) independently of enrichment. Require enabled quiet mode, local authority, ID and at least one usable label. AND exact non-regex equality for all merged labels except change_* internal keys. Skip unsafe or empty matcher sets. Persist desired state before calling SilenceService. Serialize per key, reconcile uncertain creates by system creator correlation, save replacement IDs and expire by ID on terminal events. Never restart from stale intent. Render a local event link by silence ID and the exact comment “Created by change source &lt;name&gt; for deployment &lt;id&gt;”.
5. **Browser integration (FR-001–004, 014–017).** Administration → Change events provides one-form provider presets, native setup instructions, copy actions, test delivery, history, Also post to, grants, rotation and Recently deleted with replay warning. Add editor Changes layer and enable for linked dashboards/folders and new dashboards with a service variable. Avoid duplicate layers on save/load. Bind time and multi-value service/env variables. Place Changes beside every dashboard and Explore time picker, with opt-in Explore overlays and ordinary change tag search. Show six hours by alert service or explain missing service. Share hover summary, detail, raw JSON and copy controls. Escape text, allow only validated HTTP(S) links and local generated routes, and localize UI.
6. **Operations (FR-025–028).** Register once via promauto.With(reg) following contribute/backend/instrumentation.md. Count deliveries by bounded format/result, observe processing lag seconds, count enrichment by provider/outcome and gauge open windows. Log one structured info outcome per delivery with source UID when known and detected format. Never label metrics with IDs. Under reporting preferences aggregate per-org source counts by type, dashboard adoption and drawer opens without content. Coordinate tracked incident denominators with IRM.

## Rollout and rollback

Run make gen-go, make gen-feature-toggles, make swagger-gen and make i18n-extract for relevant changes. Preview 13.6 on 2027-03-24 defaults off. Gate GA 14.0 in June 2027 on validation, then default on. Off hides controls, rejects ingestion and pauses new side effects while existing deadlines remain bounded. Retain data for rollback and reconcile outstanding work against current permissions and deadlines on resume. Document migration by testing a source alongside CI, switching each producer once and leaving existing annotations untouched.

## Complexity Tracking

No constitution violations.
