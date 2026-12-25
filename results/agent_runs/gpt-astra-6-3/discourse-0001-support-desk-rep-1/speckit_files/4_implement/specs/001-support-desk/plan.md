# Implementation Plan: Support Desk

**Branch** `001-support-desk` (Spec Kit identifier, detached checkout) | **Date** 2026-12-24 | **Spec** [Support Desk](spec.md)

## Summary

Extend group private messages with one desk ticket per topic. Keep posts, inboxes, search, bookmarks, review and delivery in Discourse. Route staff UI, authenticated integrations, inbound mail, portal actions and elapsed-time rules through shared authorization and mutation services. Serve customers an independent, public-history-only view.

## Technical Context

- **Language and versions** Ruby 4.0, Rails 8.1, JavaScript, Ember 7.3, Glimmer, SCSS and localized Rails views.
- **Dependencies** Discourse plugin engine, Guardian, Service::Base, PostCreator, group mail, uploads, Sidekiq 7.3, Redis, local Prawn PDF generation and optional Assign and Workflows adapters.
- **Storage** Site-local PostgreSQL tables and private Discourse upload storage. Redis holds jobs and throttles, never membership authority.
- **Testing** RSpec model, request, mail, job and browser specs, QUnit staff acceptance tests, PDF extraction and mixed-session load trials.
- **Platform and scale** Bundled web plugin for desktop and mobile, multiple desks per site. Validate 5,200 views in 20 minutes after 1,400 solve notifications. List and detail p95 including data requests must each stay below 300 ms with zero disclosures.
- **Constraints** Disabled by default, hosted Business and Enterprise rollout. No new outbound HTTP except linked files. Preserve unconfigured behavior and all FR-031 exclusions.

## Constitution Check

Before research, pass. The constitution is an unratified placeholder with no operative gates. Apply AGENTS.md and FR-001–031. Use repository tooling, scoped permissions, localized interfaces and existing service boundaries. No JSON:API Kit changes.

After design, pass. The [contracts](contracts/interfaces.md) separate staff and customer authority. The [model](data-model.md) defines concurrency and audience invariants. The [validation guide](quickstart.md) tests isolation, compatibility and performance. No unresolved planning decisions or exceptions.

## Project Structure

### Documentation

`specs/001-support-desk/` contains spec.md, plan.md, [research.md](research.md), data-model.md, contracts/interfaces.md and quickstart.md.

### Source code

```text
plugins/discourse-support-desk/
  plugin.rb
  config/{routes.rb,settings.yml,locales/}
  db/migrate/
  app/{models,controllers,services,serializers,mailers,views}/discourse_support_desk/
  app/jobs/{regular,scheduled}/
  lib/discourse_support_desk/
  assets/{javascripts/discourse,stylesheets}/
  spec/{models,services,requests,jobs,mailers,system}/
  test/javascripts/
```

Use plugin registration and existing extension points first. Add neutral core callbacks only where required in lib/email/receiver.rb, Guardian, post visibility queries, notification delivery and upload serving. Cover callback absence with core regression tests. Keep plugin fields in dedicated serializers. Index the stable reference in topic search and support exact reference lookup within authorized PM results.

## Delivery sequence and dependencies

1. **Foundation and intake (FR-001–009, 029)** Add additive schema, admin group selection, permission services, numbering, search and mail routing. Gate activation on passing isolation tests. Convert only explicitly selected history in resumable batches. Reconcile old and new PM group grants on group changes under a desk write lock, blocking reads through stale grants.
2. **Conversation and portal (FR-010–014, 023–025)** Enforce audience policy before adding staff sidebar, command parser, review flow, participant synchronization and isolated portal. Use UI-kit, FormKit, translated sentence case and BEM for Ember screens. Use native server forms with CSRF in the isolated portal. Filter search, excerpts, revisions, notifications, feeds and live updates at source.
3. **Resolution (FR-026–028)** Commit resolving post before snapshot, then enqueue per-recipient customer copies. Share the layout with staff export. Evaluate closure under the ticket lock on every reply and in scheduled sweeps.
4. **Procedures and reporting (FR-015–019, 029–030)** Reuse mutation services for macro preview/submission, scoped routes and ten-minute rule jobs. Publish committed events through DiscourseEvent with an optional Workflows trigger adapter. Aggregate indexed ticket and rating data with permission filters before grouping.
5. **Files (FR-020–022)** Queue trusted downloads after authorized customer post commit. Use bounded streaming, private storage and audience-aware attachment delivery. Validate provider redirects with controlled test fixtures.

Roll out behind the setting after [acceptance](quickstart.md). Target Northwind, Kestrel, Tallis and Fernhill on 1 February 2027 and release 3.7 on 16 March 2027 subject to results. On rollback pause jobs, portal and new routing, retain data and enforce existing ticket confidentiality even while disabled. Never downgrade protected notes or files to ordinary public content.
