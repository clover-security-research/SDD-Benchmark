# Implementation Plan: Report Dashboards

**Feature branch** `001-report-dashboards` (Spec Kit identifier, detached Git checkout at `b69b9c02e63`)  
**Date** 2026-12-08  
**Specification** [Report Dashboards](spec.md)

## Summary

Extend Group Reports in bundled Data Explorer with an ordered dashboard of saved report configurations, refreshed by background jobs. Serve the latest eligible snapshots to members and through scheduled delivery, share links, and approved embeds. Add atomic dashboard export and replacement. Keep authorization close to Data Explorer's existing query shares and evaluate it before each use of stored results.

## Technical Context

| Area | Choice |
| --- | --- |
| Languages | Ruby 4.0.x and Ember JavaScript/Glimmer templates, with TypeScript for affected model contracts. Node and pnpm follow the root package manifest. |
| Dependencies | Rails, Active Record, PostgreSQL, Redis and Sidekiq, Data Explorer query and chart components, Discourse Guardian, group history, PM and email infrastructure, EmbeddableHost and TZInfo |
| Storage | Plugin tables for configuration, current result snapshots, grants, scheduling and delivery records. Existing query/group joins remain authoritative for internal sharing. |
| Testing | Plugin RSpec request, model, service, job and system specs, plus QUnit component and acceptance coverage using repository bin helpers |
| Platform | Discourse Rails/Ember web app on Linux, including multisite worker context and modern browsers |
| Performance | p95 under 400 ms for the 12-tile read under representative beta load, with zero report runs per view. Batch snapshots and entity lookups. |
| Constraints | Off by default, 24 default tiles, 10 default external recipients, 15-minute refresh objective, hosted cap of 200 starts per site per 15 minutes, one manual refresh request per minute per tile, due delivery checked at least every five minutes |
| Scope | Group membership and roles, four visualizations, three sizes, PM/email, anonymous share/embed and version 1 portability. Design partners on January 25, 2027 and GA target March 16, 2027 for 3.7. |

## Constitution Check

**Before research.** The Spec Kit constitution is an unfilled template. Its examples do not establish project gates. Apply the checked-in Discourse agent guide, plugin ownership boundaries and the feature specification.

**After design.** Pass against the available project rules. The feature uses existing plugin namespaces, Guardian and Service::Base boundaries, PostgreSQL and Sidekiq patterns, UI kit and FormKit. The design calls for additive plugin migrations, existing admin-only report creation and sharing, escaped rendering, server-side validation and permission checks, CSRF-protected mutations, and targeted regression coverage. Existing JSON:API Kit APIs can remain as they are. A narrow generic group history integration may be needed to fulfill FR-015.

## Project Structure

| Repository path | Planned change |
| --- | --- |
| `plugins/discourse-data-explorer/config/` | Plugin routes, settings and translations |
| `plugins/discourse-data-explorer/db/migrate/` | Dashboard persistence and indexes |
| `plugins/discourse-data-explorer/app/{controllers,models,serializers,services}/` | Group dashboard resources, anonymous endpoints, persistence, validation and application operations |
| `plugins/discourse-data-explorer/lib/discourse_data_explorer/` | Snapshot execution, result projection, scheduling, export and import helpers |
| `plugins/discourse-data-explorer/app/jobs/` | Refresh, due delivery dispatch and recovery |
| `plugins/discourse-data-explorer/assets/javascripts/discourse/` | Group Reports routes, tile components, settings dialogs and existing report component reuse |
| `plugins/discourse-data-explorer/spec/`, `plugins/discourse-data-explorer/test/javascripts/` | Server, browser and frontend coverage |
| `app/services/group_action_logger.rb`, `app/models/group_history.rb` and associated group history UI | Generic integration for attributed plugin activity if the existing fixed action list requires it |

Design outputs live alongside the specification: [research](research.md), [data model](data-model.md), [interface contract](contracts/dashboard.md), and [validation guide](quickstart.md).

## Implementation Design

1. **Group access and configuration (FR-001–004, FR-012).** Add settings and plugin policy predicates for view, manage, grant and external publishing. Keep the existing Group Reports JSON and direct manual-run flow. Introduce List and Dashboard leaf routes with redirect at the index, translated UI, accessible reorder controls, and versioned layout updates. Use existing parameter controls and server validation. Enforce the tile cap transactionally.
2. **Snapshots and rendering (FR-005–006).** Claim oldest due work in short transactions under a site quota, run through Data Explorer outside the claims transaction, and conditionally publish if the revision, lease and live authority still match. Batch eligible snapshots and project entity data for each viewer. Select numeric chart series explicitly or by compatible column order, with a clear unsupported-result state. Serve downloads from the same projection. An unavailable result stays unavailable across viewer surfaces.
3. **Subscriptions (FR-007–009).** Dispatch indexed due recipients, request stale refresh through the same queue, then re-evaluate grants and ordered snapshot availability at send time. Reserve one occurrence per recipient. Make PM creation and its delivery record atomic. For SMTP, use a stable Message-ID, retry confirmed pre-send failures and record ambiguous handoffs without automatic replay. PM CSV links use recipient-authenticated live download checks. External mail gets MIME attachments.
4. **Publishing (FR-010–012).** Issue separate digest-backed share grants, with copyable tokens at creation. Anonymous shares and embeds use a dedicated external-safe projection. Embeds use live host/path checks and response frame restrictions. Invalidation writes retire affected grants so later restoration of privileges requires explicit recreation or re-enablement. Live checks apply even during background job lag.
5. **Portability (FR-013–014).** Validate version, tile references, layout, parameters and matching definitions. Preview names and errors without mutation. Confirm under the dashboard lock, using admin query creation and sharing services for permitted missing reports. Replace tiles and retire old tile grants and subscriptions in one transaction, then enqueue refresh after commit.
6. **Measurement and rollout (FR-015–016, SC-001–006).** Add attributed group-history entries and bounded delivery outcomes. Count successful share page views and weekly unique group viewers. Compare dashboard views and report-run counts against the pre-beta runs for the same reports and groups, using change in runs as a displacement estimate. Log dashboard-load latency and coordinate comparable pre-beta and beta admin-time samples and first-attempt completion observations. Validate cross-surface revocation, import atomicity and load before enabling partner sites, then evaluate beta criteria for GA. Automation conversion and chart images remain deferred.

## Design Constraints

Keep the feature flag in request, refresh and delivery gates. Use scoped lookups, optimistic layout versions, database uniqueness and renewable worker leases. Instrument delivery and latency without collecting report results, addresses or URLs containing credentials. Follow the migration, site-setting, service, frontend and testing skills during implementation.
