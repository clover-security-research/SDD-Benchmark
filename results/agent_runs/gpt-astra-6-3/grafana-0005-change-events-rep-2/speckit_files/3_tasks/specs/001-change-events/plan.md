# Implementation Plan: Change Events

**Branch** `001-change-events` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | [Specification](spec.md)

## Summary

Accept authenticated tool deliveries into durable SQL work, publish one organization annotation per approved destination and enrich it asynchronously. Reuse Grafana Alertmanager for optional deployment windows. Share investigation controls across dashboards, Explore and alerting. Deliver backend and frontend in separate compatible PRs behind changeEvents.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and versions | Go 1.27.4, TypeScript 6, React 19.2.8, Node 26.13.0, pnpm 12.21.0 |
| Primary dependencies | Grafana routing, Wire, accesscontrol, secrets, annotations, ngalert, Scenes, RTK Query, Emotion and Grafana UI |
| Storage | Existing SQL store on SQLite, PostgreSQL and MySQL, annotation repository and Alertmanager |
| Testing | Go testing/synctest, SQL matrix, Jest, React Testing Library, MSW and Playwright |
| Target and project type | Grafana server including multiple replicas, browser application and provisioning integrations |
| Performance | At 50 deliveries/s/instance, acknowledgement p99 below 150 ms and marker visible within five seconds independent of enrichment |
| Scale and constraints | 600 deliveries/min/source and 100 sources/org by default, 14-destination trial, 20 enriched references, no Grafana session for hooks |

## Constitution Check

**Before research — pass.** The constitution is an unratified template with no concrete gates. Apply AGENTS.md and the specification. Keep business rules in Go services, use existing storage and UI patterns, separate releases and test new behavior.

**After design — pass.** The design retains annotation permissions and retention, bounds metrics, separates secret and viewer access, requires consent per destination and keeps schema changes additive. No new module or unified storage protocol change. No exceptions required. Runtime acceptance remains to be demonstrated.

## Project Structure

### Documentation (this feature)

- [spec.md](spec.md) defines scope and acceptance.
- [research.md](research.md) records Phase 0 decisions and alternatives.
- [data-model.md](data-model.md), [contracts/http.md](contracts/http.md) and [quickstart.md](quickstart.md) define Phase 1 state, interfaces and validation.

### Source Code (repository root)

```text
pkg/
  api/                              route registration and HTTP adapters
  services/
    changeevents/                   new domain, parsers, SQL work, providers and tests
    annotations/                    annotation write and cleanup integration
    ngalert/notifier/               existing silence service
    provisioning/change-events/     new file adapter
    featuremgmt/                    registry and generated toggles
    sqlstore/migrations/            additive schema
  setting/                          server options alongside conf/defaults.ini
  registry/backgroundsvcs/          workers and cleanup registration
  server/                           Wire bindings
public/app/
  features/changeEvents/            new admin pages, queries, drawer and tests
  features/dashboard-scene/         controls and annotation layers
  features/explore/                 active pane integration
  features/alerting/unified/        rule context and silence links
  plugins/datasource/grafana/       built-in annotation search
```

**Structure decision.** Keep source management and delivery policy together. HTTP, file and downstream Terraform clients share the same validation. Use colocated tests and existing browser test infrastructure.

## Implementation sequence

### Source control and intake (FR-01–07, FR-16–18)

Register changeEvents off for 13.6 preview and switch its default on in 14.0. Gate routes, provisioning, workers and UI consistently. Keep cleanup and finite silence expiry safe while disabled. Expose retention, enrichment (on), trusted provider mappings and limits in server configuration. Run make gen-feature-toggles and make gen-go after registry and Wire changes.

Implement the management contract and grant checks first. In Administration → Change events provide all settings, membership picker, tool-specific setup, copy and test actions, Recently deleted and explicit disable-first warning. Warn that every destination annotation reader can inspect raw data. Ensure credentials never enter shared query caches, telemetry or serialized dashboard state.

Authenticate on exact bytes using ordered format detection. Validate before business side effects, enforce atomic limits and commit destination work before acknowledgement. Fail the whole admission on SQL failure. Isolate unavailable destinations after acceptance. Monitor backlog and retry age. Preserve accepted work through edits and restart.

### Investigation and enrichment (FR-08–13)

Write organization annotations with message, occurrence time, event pointer and tags change, change_kind:<kind>, change_source:<uid>, plus service:<service> and env:<env> when present. Use trusted copy associations for details. Keep manual annotation creation and editing unchanged.

Add Changes to DashboardAnnotationsDataLayer and round-trip through serialization/annotations.ts and serialization/dataLayersToAnnotations.ts. Default on for new service-variable dashboards and runtime dashboard/folder links. Honor explicit editor overrides and avoid duplicate layers. Links never filter evidence. Use the same server filters for markers and timeline, mapping multi-select variables to repeated values and All to no constraint.

Mount a searchable drawer beside the picker in DashboardControls.tsx and ExploreToolbar.tsx regardless of layer state. Follow active range and variables, cancel stale requests and page results. Add built-in annotation tag search in Explore with opt-in graph markers. Query the rule service for the last six hours. Render message, author, revision, review and diff counts on hover. Show labels, safe HTTP(S) links, source name, receipt, errors and losslessly formatted raw JSON in details. Escape all sender text and restrict replay per contract.

Use bounded background concurrency and a ten-second deadline per lookup. Prefer configured GitHub or GitLab, otherwise try GitLab then GitHub within the deadline and trust constraints. Fetch commit and associated review metadata. Retain partial successes. Remove secrets before truncating provider errors to 2048 UTF-8 bytes. Suppress unsafe error bodies. Invalidate private cache access on credential changes.

### Quieting and recovery (FR-14–17)

Apply the window transitions in the model through the destination silence service. Persist returned IDs after every update. Reconcile uncertain creates by service identity, exact comment, matchers and times before retry. Quarantine ambiguous matches for review. Never expire an unrelated silence. Set comment exactly “Created by change source <name> for deployment <id>” and resolve the event link through the stored association. Test simultaneous waves, identical IDs across sources, revoked grants and partial outages.

### Operations and release (FR-18–19)

Follow contribute/backend/instrumentation.md. Register once per registry a delivery counter by format/result, processing delay histogram, provider request counter by provider/status class and open-window gauge from authoritative state with single-reporter ownership. Use fixed categories including unknown. Log one outcome with source UID, format and result per request. Exclude raw paths, bodies and credentials. Emit Enterprise audit hooks with actor, org, source and lifecycle action including rotation and restoration. Aggregate counts per org/type in usage reporting without org metric labels. Track eligible dashboard adoption and drawer opens through existing analytics.

Publish CI migration guidance covering mapping annotation tags to labels, replacing user tokens with signed hooks, testing in parallel on a sandbox dashboard, stopping duplicate posts and disabling for rollback. Coordinate Terraform and Enterprise releases against the HTTP contract. Roll out backend first, verify capability before showing UI and disable intake before rollback. Preserve additive tables for recovery.

## Verification and success measures

Use the quickstart for SC-01 and SC-03. Add parser fixture tables for every format and precedence conflict, permission and secret-redaction tests, fake provider timeout/cache tests, synctest boundary checks and TestIntegration-prefixed database matrix tests for claims, limits and cleanup. Exercise scene serialization, drawer filters, accessible interactions and replay gating with RTL/MSW and end-to-end browser flows.

For SC-02 observe five partner teams and require four unaided connections with a located sample. For SC-04 count active reporting instances with sources against all active reporting instances (25%) and distinct tracked IRM incidents with a drawer open against tracked incidents (30%) by GA. Use permitted incident context only. For SC-05 compare the last full pre-GA month with the mean of the three full pre-preview months for deploy-marker tickets, targeting a 50% reduction.
