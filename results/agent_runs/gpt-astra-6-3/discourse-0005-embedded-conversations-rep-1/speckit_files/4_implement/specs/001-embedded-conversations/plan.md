# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` (Spec Kit identifier, detached HEAD) | **Date**: 2026-12-23 | **Spec**: [spec.md](spec.md)

## Summary

Extend Discourse core embedding with publisher identity, a permission-checked flat discussion and host-specific editorial tools. Establish durable article ownership before enabling delegation. Reuse forum posting, review and article import. Add scheduled discovery and privacy-limited reporting after the reader and editor flows work independently.

## Technical Context

- **Language/Version** — Ruby 4.0.x per Gemfile, repository-pinned Rails, JavaScript, Ember/Glimmer, SCSS and ERB.
- **Primary dependencies** — Guardian, NewPostManager, TopicEmbed, Sidekiq, jwt, Nokogiri, FinalDestination and the existing UI kit.
- **Storage** — PostgreSQL for ownership, links, feed backlog and activity. Redis for expiring credentials and coordination.
- **Testing** — RSpec request, service, job and browser specs, QUnit integration and acceptance tests, partner and load runs.
- **Target platform** — Discourse multisite web and worker processes, HTTPS publisher pages and modern browsers blocking third-party cookies.
- **Project type** — Core web application with an externally embedded iframe.
- **Performance goals** — 40,000 views/minute, display p95 below 300 ms, forum p95 increase at most 5%.
- **Constraints** — Default off, preserve legacy URLs and styling, enforce fresh read access, maximum public staleness 60 seconds. Bound feed input to 5 MB and new imports to 100 per check.
- **Scale/scope** — Four beta partners targeting 15 February 2027, GA target 29 March 2027. External integration checkbox ships separately. Exclude additional social controls, uploads, nesting, chat and new themes.

## Constitution Check

**Before research — pass.** The constitution is an unratified placeholder with no operative gates. Apply AGENTS.md conventions for core boundaries, Guardian, services, migrations, localized UI, network safety and tests.

**After design — pass.** Additive data changes, scoped services and explicit interface allowlists preserve those boundaries. No JSON:API Kit changes or new runtime framework. Load the relevant repository skills at implementation time. Validation criteria are in [quickstart.md](quickstart.md).

## Project Structure

### Documentation (this feature)

```text
specs/001-embedded-conversations/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── publisher.md
│   └── editor.md
└── quickstart.md
```

### Source Code (repository root)

```text
config/{routes.rb,site_settings.yml,locales/}
db/{migrate,post_migrate}/
app/controllers/{admin,embed}/
app/models/{embeddable_host.rb,topic_embed.rb}
app/services/embedded_conversations/
app/jobs/{scheduled,regular}/
app/views/embed/
lib/{guardian,final_destination}/
lib/{new_post_manager.rb,topic_retriever.rb}
public/javascripts/embed.js
frontend/discourse/admin/{components,templates}/
frontend/discourse/app/{components,routes,templates}/
frontend/discourse/tests/
spec/{models,requests,services,jobs,system}/
```

**Structure decision** — Keep the external loader small and the reader view within the existing embed layout. Use thin Rails controllers and Service::Base operations. Extend admin Embedding and provide separate authenticated member routes sharing FormKit and UI kit controls. Localize all labels and notices. Update corresponding Fields and type tests for changed model payloads.

## Integration sequence

1. **Foundation (FR-001–003, 011–012, 019)** — Add settings, schema and batched association backfill per [data model](data-model.md). Admin-only host lifecycle and team assignment stay in Admin::EmbeddableHostsController. Validate separate editor parameters. Gate every new route, job and UI entry. Keep legacy rendering for disabled and unconfigured sites. Disablement stops outstanding work and invalidates credentials. Retain data for recovery.
2. **Reader (FR-004–010, 020)** — Implement [publisher contract](contracts/publisher.md). Resolve site, host, article and identity afresh before any content lookup returned to the client. Scope the category exception to the specific embedded reply as described in [research](research.md). Refresh ordered comments after mutations. Exercise blocked-cookie continuation and identity conflicts before rollout.
3. **Delegation (FR-011–013, 019)** — Apply [editor contract](contracts/editor.md) to list queries, direct actions and review history. Union independent existing permissions with narrowly delegated rights. Test two desks sharing one category and membership revocation between requests.
4. **Discovery (FR-014–016)** — Schedule by site interval with per-host exclusion, parallel bounded imports and durable retries. Recheck policy at execution and before writes. Instrument queue delay, check duration, failures and backlog without URLs or credentials.
5. **Reporting and release (FR-017–020)** — Filter readable articles before grouping. Batch and stream public CSV fields. Publish tested Node, PHP and Python examples in developer guides. At GA send a once-per-site admin notice for existing hosts linking to Embedding team assignment. Monitor partner outcomes and latency. Roll back via the feature switch without removing articles or replies.

## Complexity Tracking

No gate exceptions.
