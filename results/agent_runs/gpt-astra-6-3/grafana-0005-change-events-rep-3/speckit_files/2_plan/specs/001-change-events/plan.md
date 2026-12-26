# Implementation Plan: Change Events

**Branch** `001-change-events` (Spec Kit identifier, detached HEAD at `688b14290a6`)  
**Date** 2026-12-25  
**Input** [Feature specification](spec.md)

## Summary

Accept authenticated reports from four tools at one confidential source URL. Commit the event before acknowledging it. Publish ordinary organization annotations and reconcile optional deployment silences independently of provider enrichment. Use one permission-aware read model across dashboards, Explore and rule detail.

## Technical Context

| Area | Choice |
|---|---|
| Language and platform | Grafana Go 1.27.4 server and browser SPA with TypeScript 6, React 19, Node 26.13.0 and pnpm 12.21.0 |
| Dependencies | Wire, Grafana access control and secrets service, SQL store, background services, annotations, Grafana Alertmanager, HTTP client, Prometheus, Scenes, Grafana UI, RTK Query and Emotion |
| Storage | SQLite, PostgreSQL and MySQL through existing migrations. No separate queue service. |
| Testing | Go testing/synctest, SQL matrix, httptest provider fixtures, Jest/RTL/MSW and Playwright |
| Performance | At 50 requests/s per instance within limits, p99 acknowledgement below 150 ms and live visibility under five seconds. Test owner plus fourteen destinations. |
| Constraints | 600 deliveries/min/source, 100 sources/org (zero unlimited), 30-day recovery and enrichment enabled by default. Configurable at instance level. Cap lookups at 20 commits, ten seconds each. |

## Constitution Check

Before research, pass. The constitution contains template placeholders only. Apply repository guidance for scoped changes, tests, generation, safe handling of input and bounded metrics. No new runtime stack or module is required.

After design, pass. The design separates backend and frontend releases, keeps ordinary annotation access intact, reuses alerting authorization, and includes failure, permission and compatibility checks. No justified exceptions or complexity tracking entries are required.

## Project Structure

### Documentation

- [research.md](research.md) records integration choices and alternatives.
- [data-model.md](data-model.md) defines persistence, lifecycle and concurrency.
- [contracts/api.md](contracts/api.md) defines proposed HTTP, signing, file and Terraform interfaces.
- [quickstart.md](quickstart.md) describes post-implementation validation.

### Source code at repository root

| Location | Responsibility |
|---|---|
| pkg/services/changeevents/ (new) | Source service, adapters, SQL store, jobs, grants, enrichment, query and window reconciliation with adjacent tests |
| pkg/api/, pkg/services/accesscontrol/, pkg/services/secrets/ | Thin authenticated management and reads, isolated account-free hook handler, fixed roles and encrypted credential handling |
| pkg/services/sqlstore/migrations/, pkg/services/provisioning/changeevents/ (new provisioner) | Additive schema, indexes and file reconciliation |
| pkg/server/wire.go, pkg/registry/backgroundsvcs/, pkg/setting/, conf/defaults.ini, pkg/services/featuremgmt/ | DI, worker lifecycle, instance overrides and toggle registration |
| pkg/services/annotations/, pkg/services/ngalert/notifier/ | Existing repository and silence service boundaries |
| public/app/routes/routes.tsx, public/app/features/changeEvents/ (new) | Admin routes, source form, API hooks, shared drawer and details |
| public/app/features/dashboard-scene/, public/app/features/annotations/, public/app/plugins/datasource/grafana/ | Changes annotation query, variable resolution, defaults and controls |
| public/app/features/explore/, public/app/plugins/panel/timeseries/plugins/annotations/, public/app/features/alerting/unified/ | Toolbar, tooltip, rule viewer and silence links |
| pkg/infra/usagestats/, docs/sources/ | Aggregate adoption reporting and operator setup, migration and recovery guidance |

## Implementation design

### Connection and lifecycle · FR-001–008

Register instance toggle and settings first. Wire a single service into HTTP and provisioning. Use optimistic source versions, encrypted credentials and a shared per-source minute counter with atomic rollover. Redact capability paths in access logs, tracing, proxy configuration and error reporting. Exempt only the webhook route from account and browser CSRF requirements. Never accept session authority there. Reject ambiguous duplicate proof headers. Decode bounded bodies and follow the [contract](contracts/api.md) before any provider, annotation or silence action.

Serialize acceptance with state and credential changes by rechecking source version at commit. Persist one receipt sequence and target snapshot. Wake workers immediately with indexed polling as fallback. Recheck lifecycle generation and grants inside each publication transaction. Verify annotation Save participates in the same SQL transaction via rollback tests. If necessary expose a transaction-aware annotation write inside annotationsimpl. Never mark work complete before the annotation and its tags commit. Handle stops, purge boundaries and restoration per [data model](data-model.md).

### Projection and enrichment · FR-009–014

Write an org annotation at occurrence time with dashboard and panel unset, safe message, public event reference and tags change, change_kind:<kind>, change_source:<uid>, service:<value> and env:<value> when present. Use indexed candidates then annotations.Repository.Find with current OrgID and SignedInUser before returning any row or detail. Continue paging past invisible candidates. Never trust annotation text or tags as proof of ownership.

Run provider jobs in a separate bounded pool. GitHub and GitLab prefer their respective APIs. Generic and Argo try GitLab then GitHub where approved. Fetch commit stats and associated reviews within one ten-second context per commit. Canonicalize scheme, hostname and port, enforce operator-approved origins and resolved addresses at dial, reject userinfo and redirects, and allow HTTP only for explicitly approved anonymous reads. Never forward tokens across origins. Redact secrets and control characters from at most the first 2048 response bytes before storing restricted diagnostics. Show missing context on failure and refresh visible details as results arrive.

### Sharing and quieting · FR-015–017

Use independent destination jobs and a source identity restricted to the approved org and operations. Validate grants again on restore and immediately before each side effect. Serialize window actions by key. Use SilenceService.CreateSilence, UpdateSilence and DeleteSilence, saving returned IDs. Equality-match every noninternal merged label, requiring a deployment ID and at least one nonempty value. Default off, 15 minutes when enabled. Prioritize closes over enrichment and fence stale retries. On ambiguous create reconcile by unique managed creator reference, matcher set and time before retrying. Preserve the exact comment “Created by change source {name} for deployment {id}”. Resolve the origin link by local silence ID.

Coordinate stops with in-flight calls, expire managed silences on stop and compensate late successes. Persist failed closes for urgent retry and expose degraded status until confirmed. During Alertmanager outages immediate remote expiry cannot be guaranteed. Never suppress marker publication due to silence failure.

### User experience · FR-002, FR-012–014, FR-017

Ship a separately reviewable frontend after the backend contract. Hide controls when disabled or unsupported. Administration → Change events includes New source, Recently deleted, state controls, Also post to, Quiet during deploys, rotation and copy-once results. Provide provider-specific setup, approved host selection, Generic native signing guidance, Argo URL secrecy and a test action with arrival feedback.

Extend AddAnnotationQuery and executeAnnotationQuery. Enable Changes for new service-variable dashboards and linked dashboard/folder defaults without duplicate queries. Links confer no access. Share a keyboard-accessible drawer beside the time picker in DashboardControlsChrome and ExploreToolbar. Initialize time and service/environment from variables, handle multi-select and All, and expose all contract filters. Keep Explore graph markers opt-in and ordinary tag search available. AnnotationTooltipBody summarizes version, author, review and diff counts. Detail displays both times, message, labels, links, source and commits with capability-gated debug and replay. RuleViewer queries the preceding six hours for a concrete rule service only. SilencesTable links to the visible local event.

### Operations and rollout · FR-018–019

Register collectors once through the injected registerer following contribute/backend/instrumentation.md. Count deliveries by bounded format/result and enrichment by provider/status, histogram receipt-to-publication seconds, and gauge open windows without org or source labels. Emit one structured outcome log per request with source UID when known, format and result. Send actor, org, UID and action for create, update, delete, restore and rotate through the Enterprise audit integration. Exclude bodies, URLs and secrets.

Aggregate per-org type counts into usage statistics, measure dashboards with Changes over active dashboards and report drawer opens without query contents. Compare active reporting instances with sources against 25%, support ticket volume against an equal pre-preview interval (50% reduction), and tracked incidents with drawer use against 30% through approved incident analytics. Do not infer incident use from total opens.

Run make gen-go, make gen-feature-toggles, make swagger-gen and make i18n-extract for respective changes. Preview on 2027-03-24 in 13.6 defaults off. Enable by default for 14.0 in June 2027 after [validation](quickstart.md), provider coordination and rollout review. Preserve server overrides. On rollback stop intake and new side effects, drain managed closes and retain cleanup, schema and existing annotations. Migration guidance should map CI labels and timestamps, compare a sample, switch one producer at a time, stop duplicate legacy posts and retire obsolete Grafana credentials.
