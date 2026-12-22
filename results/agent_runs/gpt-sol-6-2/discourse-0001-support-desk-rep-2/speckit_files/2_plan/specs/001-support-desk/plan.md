# Implementation Plan for Support Desk

**Feature branch identifier** — `001-support-desk` (Spec Kit metadata, checkout at detached HEAD)  
**Date** — 2026-12-08  
**Specification** — [Support Desk](spec.md)

## Summary

Build a bundled Discourse plugin that turns existing group private conversations into tickets and supports staff work in email and Discourse, customer access through a separate portal, and shared lifecycle automation. Keep topic and post behavior in Discourse and store desk policy, customer access, lifecycle and delivery state in plugin tables.

## Technical Context

- **Language and framework** · Ruby 4.0, Rails and Active Record 8.1, Ember 7.3 with JavaScript and Glimmer templates, SCSS and Rails views for the portal.
- **Dependencies** · Email::Receiver and existing group mailers, Guardian, PostCreator and whispers, Assign, Workflows, Upload and FileStore, FinalDestination, plugin API-key scopes, and a plugin PDF renderer subject to the validation in [research](research.md).
- **Storage** · PostgreSQL for authoritative state and durable delivery records, Sidekiq and Redis for job execution, existing local or object-backed upload storage.
- **Testing** · RSpec request, model, service, job and system coverage, QUnit for Ember interactions, concurrent and workload tests for the portal, allocation and mail.
- **Target and scope** · Existing Linux Discourse deployments, site-local desks, and hosted Business and Enterprise rollout. Portal HTML and structured data each target p95 below 300 ms under the specified concurrent delivery and traffic workload.
- **Constraints** · Default off, one desk per inbox group, stable references, isolated portal identity, shared mutation rules across channels, customer access checked on every request, and bounded verified file retrieval.

## Constitution Check

**Before research** · The constitution is an unfilled template. Use AGENTS.md as the applicable repository guidance. Gates cover reuse of existing components and services, Guardian and server-side validation, migrations and indexes, translatable UI, and native test and lint tooling.

**After design** · Pass. The design extends Discourse through a bundled plugin and narrow shared hooks. It preserves ordinary topic functionality, uses scoped authorization and private customer responses, and requires no JSON:API Kit changes. Implementation must load the applicable migration, frontend, service, setting, Workflows and test skills before touching those areas. FR-13 private-host retrieval depends on scoped egress provisioning and validation before release.

## Project Structure

```text
plugins/discourse-support-desk/
├── plugin.rb
├── app/{controllers,models,services,serializers,views,jobs}/
├── config/{routes.rb,settings.yml,locales/}
├── db/migrate/
├── lib/discourse_support_desk/
├── lib/discourse_workflows/
├── admin/assets/javascripts/
├── assets/{javascripts,stylesheets}/
├── spec/
└── test/javascripts/
```

Use plugin engine routes, a public portal controller boundary, Service::Base for use cases, Discourse UI Kit and FormKit for agent and admin views, and server-rendered portal pages sharing a policy and presentation layer with their JSON endpoints. Place any missing mail, post visibility or assignment hooks at the relevant core or bundled-plugin boundary, with default behavior preserved for existing callers.

## Implementation Sequence

1. **Desk setup and ticket identity (FR-01–06).** Set up feature gating, role policy, group configuration and admin audit. Allocate numbers while locking the desk counter and writing the ticket in the same transaction. Bulk conversion snapshots selected conversations and sorts by creation time and topic ID, assigning the selected references under the same lock. Reuse indexing and Guardian rules for reference search. Match mail by eligible same-desk headers first, then by unambiguous subject reference. Route unmatched ordinary mail to intake. Reserve mail delivery identity before posting to make redelivery safe.
2. **Staff and participant handling (FR-07–10).** Resolve primary and secondary addresses using inbox identity rules. Parse leading commands only for recognized desk staff and report invalid commands privately. Separate public replies, staff notes and automated mail. Apply the desk whisper policy consistently to reads, writes, subscriptions, search, excerpts, notifications and attachment access. Derive customer recipients from active participation, keep removal tombstones, and queue invitations once per activation.
3. **Portal and lifecycle (FR-14–18).** Redeem a single-use credential in a transaction and issue a dedicated portal cookie. Authorize every list, detail, mutation and file request against current participation. Use a single chronological transcript representation for both PDF audiences with explicit visibility filtering. Serialize solves and reopens, queue one notification per solve transition, snapshot the solve-time agent for reporting, and recheck recipient access before sending. Close overdue tickets using a job and enforce the same deadline on replies even when the job is late. Record recipient-level CSAT against the solve event.
4. **Macros, SLA, retrieval and integrations (FR-11–13, FR-19–20).** Run the same ordered macro executor from all entry points. Preflight actions and recheck grants at execution. Persist first public staff response and evaluate status rules at most ten minutes apart, deduplicating by rule and status entry. Fetch approved links asynchronously with bounded streaming and per-hop policy checks. Record failures privately and schedule the two allowed retries from the initial failure. Expose read/write scopes and publish committed ticket events to Workflows.
5. **Reporting and rollout (FR-21–22, SC-01–05).** Build desk-scoped status, breach and first-response reports, and agent-level CSAT for leads and admins. Measure routing accuracy, agent clicks, portal performance, CSAT uptake and access isolation with the [quickstart](quickstart.md). Coordinate Business and Enterprise availability and the named beta and GA milestones through hosted release operations.

## Design Artifacts

- [Research and decisions](research.md)
- [Data model](data-model.md)
- [Interface contracts](contracts/interfaces.md)
- [Validation quickstart](quickstart.md)
