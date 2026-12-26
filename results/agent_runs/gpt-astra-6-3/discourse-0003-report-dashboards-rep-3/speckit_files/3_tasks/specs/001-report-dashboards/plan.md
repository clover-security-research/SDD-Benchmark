# Implementation Plan: Report dashboards

**Branch** `001-report-dashboards` (Spec Kit identifier, checkout detached at b69b9c02e63) | **Date** 2026-12-25 | **Spec** [Report dashboards](spec.md)

## Summary

Extend bundled Data Explorer with one group layout, background snapshots and independent distribution records. Make every output pass through the same authorization and snapshot selection service. Preserve existing manual execution and automation.

## Technical Context

- **Language/version** Ruby 4.0, Rails 8.1, JavaScript/Glimmer on Ember 7.3, SCSS and YAML.
- **Dependencies** ActiveRecord, Guardian, Service::Base, Jobs/Sidekiq, TZInfo, PostCreator, Email::Sender, FormKit and UI Kit. Use the core chart loader. No new runtime or JSON:API Kit change.
- **Storage** Site PostgreSQL for durable state, existing Redis job infrastructure.
- **Testing** Plugin RSpec including request, job, concurrency and browser specs, QUnit and partner measurements.
- **Target** Multisite Discourse web application, responsive group UI and cookie-independent public pages.
- **Performance** Under 400 ms p95 for 12 tiles, zero report runs on open. Batch grants, principals, previews and related records by type. Keep full rows out of layout queries. Measure SQL counts, payload and navigation-to-painted-results.
- **Scale** Default 24 tiles per group and 10 outside addresses per subscription. Bound scheduled refresh to 200 per site per quarter hour. Poll deliveries every five minutes.

## Constitution Check

Before research the constitution contained placeholders only. No ratified gates or exceptions apply. Repository checks pass for plugin scope, existing tools and unchanged framework ownership. After design the same checks pass. The contracts enforce server authorization, explicit writes and localized UI. Implementation must load applicable migration, service, settings, frontend and test skills before editing those files.

## Project Structure

### Documentation (this feature)

Under specs/001-report-dashboards see [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md). Task generation is separate.

### Source code (repository root)

Planned locations within the existing engine:

```text
plugins/discourse-data-explorer/
  plugin.rb
  config/{routes.rb,settings.yml,locales/}
  db/migrate/
  app/{controllers,models,serializers,services}/discourse_data_explorer/
  app/{jobs,mailers,views}/
  lib/discourse_data_explorer/
  assets/javascripts/discourse/{routes,templates,components,controllers}/
  assets/stylesheets/
  spec/{requests,services,models,jobs,system}/
  test/javascripts/
```

Keep domain logic in plugin services. Controllers scope IDs, require strong parameters and dispatch services. Register Guardian extensions, lifecycle observers and assets in plugin.rb.

## Implementation sequence

### Group view and refresh (FR-01–09)

Gate routes and workers on data_explorer_enabled and new client setting data_explorer_dashboards_enabled (false). Add server limits data_explorer_dashboard_tile_limit and data_explorer_dashboard_external_limit. Derive eligibility from Query.for_group and return a virtual empty layout until first write. Preserve report detail URLs. Build localized FormKit editors, grouped report picker, delegation and responsive grid with drag and keyboard movement, size controls and live age labels. Reuse result-type components only with audience-filtered data. Use escaped text for unknown cells.

Centralize checks described in the model. Cover membership, owner, admin, delegation and grant changes including bulk relationship replacement, SQL updates and destruction. Hook at mutation boundaries including bulk deletes that bypass callbacks. Persist invalidations in the same transaction. Recheck built-in definitions on lookup. Disablement pauses processing without deleting configuration. Resume from future occurrences without backlog.

Queue IDs and revisions after commit. Atomically claim one site cycle and select missing then oldest eligible results older than 15 minutes, breaking ties by oldest attempt then ID. Defer excess, back off failures and coalesce concurrent work via expiring tile leases. Manual requests atomically mark a shared 60-second window. Delivery and edit requests join existing refreshes. Execute outside locks and compare lease, revision, effective definition and authority before publishing. Never expose database errors publicly.

### Distribution (FR-10–16)

Implement recipient scheduling and occurrence transitions from the model. Build one ordered pack per eligible recipient, revalidate immediately before handoff and discard prepared bytes if authorization or layout changed. Use the existing mail pipeline and system PM creation separately from automation. Provide Sharing and personal controls per contract. Filter capability paths at proxy, Rails, analytics and error reporting, exclude third-party assets and prevent caching. Test rewritten URLs and frame policy in real browsers.

### Transfer and measurement (FR-17–20)

Add an admin-only destination approval screen under Data Explorer using existing admin navigation. Show exact definition and target before approval or withdrawal. Preview and confirm via one validator. Lock destination, approval and report records in stable order, serialize matching imports per site, rerun validation and commit report creation, grants, QueryTag.sync!, replacement and history together. Refresh only after commit.

Use GroupHistory change_group_setting with localized dashboard subject/action and safe IDs, acting user or system for anonymous recipient actions with opaque recipient ID. Record tile and subscription creation/removal, share issuance/revocation, embed changes and completed imports. Keep delivery logs separate. Instrument existing manual run entry points independently of background work. Collect baseline before enabling partner sites. Roll back via setting and verify queued work stops.

## Complexity Tracking

No constitutional violations.
