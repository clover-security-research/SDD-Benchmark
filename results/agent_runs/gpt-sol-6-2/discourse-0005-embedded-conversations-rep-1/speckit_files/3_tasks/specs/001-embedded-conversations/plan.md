# Implementation Plan for Embedded Conversations

**Branch** — `001-embedded-conversations` (Spec Kit feature name, detached checkout)  
**Date** — 2026-12-09  
**Spec** — [Embedded Conversations](spec.md)

## Summary

Extend core Embedding with publisher-signed identity, in-frame comments, restricted discussion access, host-scoped editor operations, scheduled imports and reporting. Keep the existing comments iframe and import pipeline. Add a cookie-independent reader session, stable article ownership and server-side checks at each action boundary.

## Technical Context

| Area | Design |
|---|---|
| Language and runtime | Ruby 4.0, Rails, JavaScript and Ember/Glimmer using the checkout's Bundler and pnpm tooling |
| Dependencies | Active Record, Guardian, existing post and review services, Sidekiq jobs, FinalDestination, existing embed script and Rails views, and Discourse UI kit and FormKit for host configuration |
| Storage | PostgreSQL for configuration, identities, attribution and measurement. Redis for short-lived credentials, continuation state, job coordination and cache coordination |
| Platform | Core Discourse on Linux, publisher-hosted pages, and browsers with third-party cookies blocked |
| Testing | RSpec model, service, request, job and browser specs, plus QUnit for frontend interactions |
| Performance | Below 300 ms p95 on representative public and signed-in traffic. With a warm public article at 40,000 views/minute, at most one origin render per minute |
| Constraints | The `embed_conversations_enabled` site flag and host commenting default off. Minimum embedded trust defaults to 0. Feed polling defaults to 15 minutes with a 5-minute minimum. Current read access governs every protected response. Publisher credentials and private forum fields stay out of public and delegated output |
| Scope | Five independently verifiable stories, three feed formats, four beta partners and one core release with publisher examples |

## Constitution Check

The constitution is an unfilled template. The pre-research gate uses AGENTS.md and the spec. Core Rails and Ember conventions, server-side Guardian checks, standard posting and review services, narrow outbound access and feature-off compatibility govern the design.

Post-design review passed against these constraints. The contracts require independent authorization for reader and team operations, private response handling, narrowly approved outbound origins and explicit publisher account proof. Existing JSON:API Kit APIs can be used where applicable. The design requires no changes to the Kit framework. Apply the repository migration, site-setting, frontend and test guidance during implementation.

## Project Structure

```text
specs/001-embedded-conversations/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── reader.md
    └── host.md

app/controllers/                     # Embed and host endpoints, existing review integration
app/models/                          # Host, topic embed and new host-scoped records
app/services/                        # Credentials, host configuration, writes and imports
app/jobs/                            # Due feed checks and processing
app/views/embed/                     # Existing lightweight comments surface
app/assets/stylesheets/embed.scss
config/                              # Routes, feature settings, strings
db/migrate/
lib/guardian/                        # Permission predicates
lib/final_destination/               # Existing outbound transport integration
frontend/discourse/scripts/js/       # Publisher and iframe script integration
frontend/discourse/app/              # User menu and host management UI
frontend/discourse/admin/            # Admin Embedding UI
frontend/discourse/tests/            # QUnit coverage
spec/                                # RSpec and browser coverage
docs/developer-guides/               # Publisher integration examples
```

## Implementation Design

1. Add guarded host settings, key lifecycle and article ownership. Backfill only unambiguous legacy mappings. Preserve read behavior and existing URL, CSS and embed mode options. Bind enabled conversations to the persisted host after canonical URL lookup.
2. Add publisher credential exchange, account linking and first-party continuation. Reuse forum activation, login eligibility and session lifecycle. Build the iframe composer around normal post permissions, with a narrowly scoped category-reply exception. Return the accepted post or its moderation state to the actor and refresh the authorized ordered list.
3. Add restricted visitor rendering and cache separation before enabling partners. Reuse the existing anonymous response cache where compatible, with public eligibility checked ahead of cache hits and single-flight refill. Measure signed-in calls separately and include the public peak in load acceptance.
4. Add admin and team host management, review visibility and scoped standard moderation. Apply the same host/topic test to list, detail and action paths. Audit administrative changes and downloads with allowlisted fields. Exercise reassignment, shared categories and topic moves.
5. Add due-host processing with bounded parsing, checked fetches and existing topic import behavior. Persist safe diagnostics and test simultaneous feed and article imports. Private-origin approval is a separate admin operation on self-hosted sites.
6. Add reporting and export, publisher integration docs and release validation. Establish the 30-day partner cohort before beta and track Embedding-tagged ticket baselines before GA. Coordinate the companion WordPress release with maintainers. Target beta on 15 February 2027 for Meridian, Northwind, Fieldnote and Larkspur with weekly check-ins. Target GA on 29 March 2027 for Discourse 3.7 with a host team setup notice for admins of sites with existing hosts.

See [research decisions](research.md), [data model](data-model.md), [reader contract](contracts/reader.md), [host contract](contracts/host.md) and [validation guide](quickstart.md).

## Complexity Tracking

No exceptions identified.
