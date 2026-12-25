# Implementation Plan: Support Center

**Branch** `001-support-center` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [Support Center](spec.md)

**Input** `specs/001-support-center/spec.md`

## Summary

Extend Grafana's support bundle service and React screens. Keep old instance downloads and scripts working while adding isolated organization evidence, signed-out sharing and signed diagnostics. Deliver backend contracts first and frontend changes separately behind the same switch.

## Technical Context

- **Language/version** Go 1.27.4, TypeScript 6 and React 19.2.8.
- **Primary dependencies** Grafana routing, access control, Wire, plugin health clients, HTTP transports, go-kit logging, existing archive encryption, Go crypto, RFC 8785 canonicalization, RTK Query, Grafana UI, Emotion and i18n.
- **Storage** Existing SQLite, PostgreSQL or MySQL through sqlstore, plus legacy KV reads. No external coordinator.
- **Testing** Go testing/synctest, SQL integration matrix, Jest, React Testing Library and Playwright.
- **Target and type** Grafana web application on single servers, HA and Cloud, including signed-out browsers.
- **Performance and scale** Stream archives above 25 MB. Aim for under 60 seconds in 19/20 five-source plus two-endpoint trials. Start with four concurrent checks per builder and bounded worker queues. Measure peak memory, SQL latency and queue time.
- **Constraints** Preserve 72-hour retention minimum, three active links, 168-hour default link TTL, 2,000 log lines, ten extra addresses, ten redirects and 15 seconds total per extra address. Scope and sanitization take priority over completeness.

## Constitution Check

**Before research — pass.** The repository constitution is an unratified placeholder with no enforceable principles. Apply AGENTS.md conventions for service boundaries, focused tests, security, metrics and separate backend/frontend delivery.

**After design — pass.** The design reuses repository services and SQL, isolates public access, preserves old routes and defines regression and deployment checks. No constitution exceptions. Publisher provisioning and plugin compatibility are release checks documented in [research](research.md).

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/support-center.md
└── quickstart.md
```

### Source code (repository root)

```text
conf/defaults.ini
pkg/
├── services/supportbundles/{bundleregistry,supportbundlesimpl}
├── services/sqlstore/migrations
├── services/featuremgmt
├── api/{dtos,frontendsettings}
├── infra/{httpclient/harcapture,log}
├── setting
└── server
public/app/
├── core/navtree/sections
├── features/support-bundles
├── routes
└── types
```

Keep policy, workers, storage and archive assembly in supportbundlesimpl. Extend the collector interface with scoped input and multi-file output through adapters for existing registrations. Keep handlers thin and tests beside each package.

## Phase 0 — Research

[Decisions and alternatives](research.md) cover KV compatibility, SQL coordination, transport visibility, logging and signatures. Use the proposed v1 format for fixtures pending publisher interoperability checks.

## Phase 1 — Design

### Access and storage (FR-001–005, 020)

Implement the [HTTP and UI contract](contracts/support-center.md) against the [transactional model](data-model.md). Preserve fixed reader and writer names and Enterprise team grants. Add support.bundles:share to writer and support.publishers:write to a separate publisher writer. Grant all three to Grafana admins and to org admins when org access is enabled. Preserve legacy instance grants when server_admin_only is false. Require independent instance eligibility for all-org reads and instance actions. Never infer instance rights from org grants. Editors and Viewers have no defaults. Scope list queries before pagination and verify every nested object.

Run collection from a service-owned loop independent of request cancellation. Reload actor and permissions for deferred actions. Keep instance-only settings, database and usage statistics selected by default, users, LDAP and OAuth optional. Default plugins, folder statistics and connectivity in both pickers. Always add safe basic and log evidence. Iterate permitted org contexts explicitly for instance collection. Merge legacy and new lists without loading new archive chunks.

### Evidence (FR-006–012)

Validate endpoint count, HTTP(S) syntax, absence of credentials and instance policy before enqueue. Revalidate each redirect and resolved dial destination with Grafana network restrictions and proxy configuration. Preserve operator-approved internal routes. Use one deadline across redirects, DNS and body reads. Instrument actual health transports and extra GETs with request-local recording and httptrace. Use plugin verdict or final 2xx respectively. Keep partial results and per-target diagnostics on failure.

Capture the building process's post-filter structured log ring once per event. Filter by trusted org attribution, exclude unsafe unattributed events and explain empty excerpts. Apply field allowlists and a common final disclosure check to every file before compression and existing encryption. Recursively mask settings matching password, secret, token or key case-insensitively with nine asterisks. Remove credentials, cookies, tokens, private keys and unsafe free text from errors, logs, bodies and replay. Omit unclassifiable content. Persist actual encryption state independent of later configuration.

### Sharing and recipes (FR-013–020)

Enforce grant limits, one-time delivery and expiry in SQL. Poll durable due work across replicas with fenced leases. On approval snapshot live boot IDs and publish ordered logger overrides. Poll changes every second, enforce local expiry with timers and restore baseline on shutdown or stale coordination. Never replay overrides into a new boot. Stop leaves scheduled work intact. Recheck original actor, scope and collector policy before collection, then share independently on completion. Record action failures on the run.

### Presentation and rollout (FR-021–022)

Expose effective settings through boot DTOs. Extend admin navigation and lazy routes while retaining Help and legacy create paths. Use scoped RTK Query keys and polling for metadata, clear state on org switch and isolate bearer and one-time responses from caches. Share inert React components across viewers.

Keep [support_bundles] enabled as master. Add org_enabled and sharing_enabled default true, max_endpoints, log_lines and share_ttl_hours with the defaults above. Disable public access immediately when sharing is off. With supportCenter off retain legacy behavior and grants, deny new routes, stop overrides and fail disabled due actions visibly on reconciliation. Deploy compatible binaries across replicas before enabling. Target off in 13.4 nightly, on in 13.5 preview across Cloud on 2027-02-23 and remove the feature flag in 13.6 GA on 2027-04-20. Retain operator controls.

Register Prometheus counters once for creations by scope, selections by bounded collector category, links, successful shared downloads and applications by publisher origin. Add collection duration histogram in seconds by scope. Follow contribute/backend/instrumentation.md. Emit one structured info event per creation, successful download, share, deletion and application with applicable UID, org, actor (anonymous for public) and sanitized label. Keep identifiers out of metric labels. Validate with the [quickstart](quickstart.md).
