# Implementation Plan: Report Dashboards

**Branch** `001-report-dashboards` (Spec Kit identifier, Git HEAD detached) | **Date** 2026-12-24 | **Spec** [Report Dashboards](spec.md)

**Input** [Feature specification](spec.md)

## Summary

Extend the bundled Data Explorer plugin with one dashboard per eligible group. Build the authorized read path and background snapshots first. Reuse those snapshots for subscriptions, public links and embeds. Add transactional portability once tile retirement and authorization are shared across channels.

## Technical Context

- **Language/Version** Ruby 4.0, Rails 8.1 components, JavaScript/Glimmer on Ember 7.3, SCSS and localized YAML.
- **Primary dependencies** ActiveRecord, Guardian, Service::Base, QueryRunner, Jobs::Scheduled, Sidekiq, PostCreator, Email::Sender, EmbeddableHost, FormKit and Discourse UI kit. No new runtime dependencies.
- **Storage** Per-site PostgreSQL for configuration, snapshots, claims and history. Existing Redis-backed queues for IDs and generations.
- **Testing** Plugin RSpec model, service, request, job and browser system coverage plus QUnit integration and acceptance tests.
- **Target platform and project type** Discourse Rails/Ember web plugin on hosted and self-managed sites, responsive group pages and anonymous browser surfaces.
- **Performance goals** Under 400 ms p95 for 12 populated tiles through visible results, zero query runs on open. Batch authorization, fetch projected previews and cards without per-tile queries, defer full data to authorized downloads. Measure compressed payload and browser paint.
- **Constraints** Ten-second read-only execution, immediate revocation, site isolation, no SQL editing outside admin, no change to manual runs or recurring PM automation.
- **Scale/scope** Defaults of 24 tiles and 10 external recipients per subscription. Four-partner beta 25 January 2027, general availability target 16 March 2027 in 3.7.

## Constitution Check

Before research — Pass. The constitution is an unfilled template without ratified principles. Apply AGENTS.md and specification constraints. Existing plugin boundaries support the work without JSON:API Kit changes.

After design — Pass. [Research](research.md), [model](data-model.md) and [contracts](contracts/interfaces.md) preserve admin authority, live Guardian checks, transactional writes and existing framework conventions. [Validation](quickstart.md) covers regressions and release evidence. No exceptions or unresolved design choices.

## Project Structure

### Documentation (this feature)

    specs/001-report-dashboards/
      spec.md
      plan.md
      research.md
      data-model.md
      contracts/interfaces.md
      quickstart.md

### Source code (repository root)

    plugins/discourse-data-explorer/
      plugin.rb
      config/{settings.yml,routes.rb,locales/}
      db/migrate/
      app/{controllers,models,services,serializers}/discourse_data_explorer/
      app/jobs/{regular,scheduled}/
      app/{mailers,views}/
      lib/discourse_data_explorer/
      assets/javascripts/discourse/{group-reports-route-map.js,routes/group/,templates/group/,components/}
      assets/stylesheets/
      spec/{models,services,requests,jobs,system}/
      test/javascripts/{integration,acceptance}/

**Structure decision** Keep feature code and migrations in the plugin. Register Guardian extensions, group serializer availability and lifecycle integrations in plugin.rb. Use thin controllers, service contracts and policies for writes and one shared authorized snapshot reader for all consumers.

## Implementation sequence

1. **Group dashboard (FR-001–011)**. Add data_explorer_dashboards_enabled default false, data_explorer_dashboard_max_tiles default 24 and data_explorer_subscription_max_external_recipients default 10 under plugin settings. Localize descriptions and UI. Gate navigation, endpoints and workers. Establish lifecycle handling before exposing data. Implement the index and List routes, empty and pending states, manager appointments, catalog approval explanations, FormKit editor, keyboard alternatives to drag and resize, and shared chart and result components. Show relative success age and safe failure details.
2. **Refresh pipeline**. Enqueue after committed changes. Every 15 minutes select missing then oldest due authorized tiles via indexed batches. On hosted sites cap periodic selection at 200 per site per interval and spread jobs across the interval. Rotate attempted failures behind unattempted work to prevent starvation. Coalesce urgent and periodic jobs by tile generation. Run SQL outside locks and validate again on publication.
3. **Delivery (FR-012–016)**. Build recipient controls and five-minute due scanner. Resolve current ordered targets and request missing, failed or over-15-minute results before sending. Defer the whole occurrence on incomplete data. Skip only confirmed empty targets when selected, including wholly empty packs. Dispatch separately per recipient with the contract footer and occurrence safeguards.
4. **External access (FR-017–020)**. Build Sharing, independent link revocation, CSV and isolated embed responses. Exercise anonymous browser and host removal tests before rollout.
5. **Portability (FR-021–024)**. Add admin approval review and manager export, preview and confirmed import. Use the same validators as interactive edits. Verify rollback and capability retirement.
6. **Accountability (FR-025)**. Ship instrumentation with each slice. Record group history actor and action for tile and subscription creation/removal, share creation/revocation, embed changes and imports, including automatic retirement with cause. Attribute token actions to recipient references without exposing addresses. Keep PM and email delivery records. Capture baseline manual runs before enablement.

## Complexity Tracking

No gate violations.
