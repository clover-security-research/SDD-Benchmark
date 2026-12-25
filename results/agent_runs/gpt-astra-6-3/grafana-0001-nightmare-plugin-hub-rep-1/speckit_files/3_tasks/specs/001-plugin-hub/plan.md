# Implementation Plan: Plugin Hub

**Branch** `001-plugin-hub` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [Plugin Hub](spec.md)

## Summary

Build an account catalog and durable rollout coordinator with a stack-local verified loader. Bind each decision to immutable evidence. Make the stack executor the common enforcement point for manual installation, fleet delivery, updates and restart. Keep unmanaged plugins on their current path.

## Technical Context

- **Language/Version** Go 1.27.4, TypeScript 6, React 19.2.8.
- **Primary dependencies** Grafana Wire, licensing, feature management, access control, plugin manager, data source and secrets services, Prometheus, RTK Query, Emotion and Grafana UI.
- **Storage** Grafana SQL on SQLite, PostgreSQL and MySQL, account artifact storage and immutable per-stack directories outside ordinary discovery.
- **Testing** Go testing/synctest, SQL integration matrix, Jest with React Testing Library and Playwright.
- **Target platform and project type** Grafana server and web application for entitled Enterprise and Cloud accounts, including disconnected Enterprise.
- **Performance goals** Median fleet completion below ten minutes and p90 unpinned adoption below 48 hours including open work. Dispatch immediately on approval and reconcile hourly.
- **Constraints and scale** Five concurrent targets per account by default across replicas. Fail closed on unavailable authority. No external Hub traffic in isolation, public rehosting, runtime sandbox changes or local migration.

## Constitution Check

Before research the constitution contains only placeholder text and imposes no ratified gates. Repository review passed for service ownership, existing frameworks, test coverage planning and separate backend and frontend delivery. After design the same checks pass. The contracts preserve independent grants and local behavior, and the validation guide covers failure paths. No exceptions required.

## Project Structure

### Documentation (this feature)

Under `specs/001-plugin-hub/` see [research](research.md), [model](data-model.md), [interfaces](contracts/hub.md) and [validation](quickstart.md) alongside spec.md and plan.md.

### Source Code (repository root)

```text
pkg/api/                                  Hub routes and DTOs
pkg/services/pluginhub/                   new domain, SQL store, worker and deployment interfaces
pkg/services/sqlstore/migrations/          additive tables and indexes
pkg/services/featuremgmt/                 pluginHub toggle
pkg/server/                               Wire providers
pkg/services/pluginsintegration/           permissions, keys, sources and runtime adapters
pkg/plugins/manager/                       managed verification and activation hooks
public/app/features/plugins/admin/hub/    new pages, query endpoints and tests
public/app/features/plugins/routes.tsx    member entry point
devenv/                                   validation fixtures and dashboard provisioning
docs/                                     operator guide
```

**Structure decision** Keep account logic in the server module. Inject narrow verification and lifecycle interfaces into the plugin module to avoid reverse dependencies. Colocate tests. Regenerate toggles and Wire with make gen-feature-toggles and make gen-go. Ship additive backend changes first behind a disabled switch, then a separate frontend change tolerant of unavailable endpoints.

## Delivery design

### Publish and review (FR-001–007)

Resolve tenant and capabilities on each request. Partition every lookup and cache before filtering or pagination. Merge independently fetched listings with account decisions by full release identity. Fall back to private results with a public availability warning. Render text safely, proxy allowed images and avoid browser fetches to distributor URLs. Provide submission, evidence comparison, explicit approval and revocation, and account settings for sources, internal IDs and key lifecycle. Validate private inventory and plugin metadata before signing, verify the returned signature and persist only a complete immutable submission. Internal designation offers the same signing workflow. Public review captures verified upstream evidence without publishing a copy.

### Install and reload (FR-008–012, FR-017, FR-019)

Resolve only recorded locations. Require HTTPS and exact configured authorities, Grafana distribution hosts for public content and account store or registered hosts for private content. Validate every hop before dialing, including assets and cache hits. Reject userinfo, ambiguous paths and unapproved addresses. Bind connections to validated DNS results with TLS hostname checks. Permit private network ranges only for explicitly configured local stores. Bound time, redirects, bytes, file count and expanded size.

Stage under a fresh confined root. Reject absolute or escaping names, duplicates, links and special files. Verify signed inventory, separate assets, identity, version, origin and approval digest before exposing files. Lock the stack plugin slot, fence stale workers and revalidate current authority and policy at activation. Switch immutable directories via an atomic pointer and journal the transition. Require successful loader registration of the expected ID/version and backend readiness. Restore a reverified prior version on failure. Reconcile interrupted switches before startup discovery. Guard every managed load and asset serving path against fallback to ordinary discovery or unsigned settings. Refresh plugin metadata and browser caches on success. Preserve normal backend and query authorization.

### Provision and update (FR-013–016)

Approval commits a durable rollout intent with the eligible cohort at decision time. Dispatch independently under account leases. Recheck standing opt-in, membership, target authority and pin at execution. For existing slots select only higher approved stable SemVer within the same source, publisher and major. Exclude prereleases from automation by default. Require explicit selection for major changes. Pin edits alone do not deploy. Serialize edits with activation and re-evaluate queued work. Apply reviewed defaults on first provision or explicit reapplication only. Retry incomplete configuration separately. Show per-stack progress, retry controls and current, pinned and available versions.

### Operations (FR-018–020)

Write attributed audit events with decisions and each target transition. Expose bounded outcome counters and aggregate gauges for published entries, approvals, installs, pending age, lag and pin coverage. Ship dashboards and a guide covering enablement, source restrictions, signing, review, provisioning, rotation, recovery and pinning. In isolation disable public clients, remote refresh, tracking and external reporting and use locally supplied trust only. Validate in preview and complete security review before Enterprise GA, then phase Cloud enablement. Disable the account switch to halt work and hide Hub, retaining records and blocking managed reloads until eligible again. Never remove local plugins on rollback.
