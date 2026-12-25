# Implementation Plan: Support Desk

**Feature** `001-support-desk` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Add a default-off bundled plugin that gives an existing incoming group PM inbox a ticket lifecycle. Keep the topic as the conversation of record. Route each accepted email to a desk before resolving its thread. Use a separate mailbox-authenticated portal and a shared public conversation query for customer-facing output.

## Technical Context

| Area | Plan |
| --- | --- |
| Language and framework | Repository Ruby 4.0, Rails 8.1 components, Ember 7.3 with Glimmer JavaScript for staff UI, SCSS, Rails views for the standalone portal. |
| Storage and execution | PostgreSQL for records, transactions and durable work. Existing Redis/Sidekiq for jobs. Discourse local or object storage with protected file delivery. |
| Dependencies | Core group mail, staged users, Guardian, PostCreator, Assign, API scopes, staff history and optional Workflows. Add a local PDF writer. |
| Testing | Plugin RSpec service, request, mail, job and system specs, QUnit composer/sidebar tests and a concurrent HTTP acceptance run. Use bin helpers and pnpm. |
| Target and scale | Existing multisite Discourse web and worker processes. Per-site desk configuration. Four design partners on 1 February 2027, hosted Business and Enterprise GA targeted for 3.7 on 16 March 2027. |
| Performance and isolation | Measure p95 below 300 ms during 5,200 portal views in 20 minutes following 1,400 solved notices. Numbered pages of 30, indexed membership queries and batched author/file preloads. Generate PDFs and download files outside request transactions. |
| Constraints | Preserve existing PM features and non-desk behavior. Linked file ingestion is the only added outbound HTTP client. All displayed strings use translations. |

## Constitution Check

Before research, inspected `.specify/memory/constitution.md`. It contains an unratified template with no project-specific gates. The supplied repository guide applies. After design, checked the proposed boundaries against that guide: plugin-owned engine, native PMs, Guardian and scoped services, UI kit and FormKit on staff surfaces, authenticated access to files, TLS-verified outbound requests, focused tests and lint. No JSON:API Kit changes or governance exceptions are required.

## Project Structure

### Documentation (this feature)

[Research decisions](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md) accompany this plan under `specs/001-support-desk/`.

### Source code (proposed)

```text
plugins/discourse-support-desk/
  plugin.rb                         # setting, assets, scopes and plugin hooks
  config/{routes.rb,settings.yml,locales/}
  app/{models,services,controllers,serializers,mailers,views}/
  lib/discourse_support_desk/       # engine and adapters
  lib/discourse_workflows/          # optional versioned ticket trigger
  app/jobs/{regular,scheduled}/
  assets/{javascripts/discourse,stylesheets}/
  db/migrate/
  spec/{services,requests,jobs,system}/
  test/javascripts/
```

Follow existing plugin namespacing and the Solved plugin's initialization pattern. Keep neutral extension points in core only where existing behavior cannot be intercepted early enough, especially `lib/email/receiver.rb`, whisper checks and `lib/final_destination/`. Keep policy and domain behavior in the plugin. Use plugin serializers for staff data and update corresponding frontend model field types/tests when extending typed core responses.

## Delivery design

1. **Inbox foundation (FR-001–006).** An admin selects an incoming-mail group, a lead group and a unique prefix. Validate mail delivery and Assign configuration before activation. Coordinate online intake and historical conversion through a per-desk lock. An explicit conversion operation snapshots eligible PMs and reserves their numbers in creation order in one transaction. Process any follow-up work in batches. Expose exact-reference lookup scoped by existing topic visibility, including the agent list and search.
2. **Mail and agent workspace (FR-007–013).** Resolve identity before classifying commands or interpreting forwarded content. Persist receipt and effects together. Separate the staff stream from the public stream at query time, including attachment joins. Add sidebar fields, assignment, tags, participant controls, SLA deadline and Reply/Internal note composer modes. Ensure PM access for both worker groups, revoke removed customers' individual PM grants and suppress ticket previews, search excerpts and digests that would expose whispers. Test native topic JSON and post endpoints alongside the plugin surfaces.
3. **Portal and resolution (FR-022–028).** Mount dedicated Rails pages under /support. Exchange a one-use token for a scoped session, query through current memberships and submit all mutations through the same ticket services used by staff. Persist solve cycles and create recipient-specific notices after commit. Recheck recipients at dispatch. Record a first public human worker reply once. Reopen or create a linked successor under a ticket lock.
4. **Macros, rules, integrations and audit (FR-014–017, FR-028–031).** Apply substitutions as literal text, preflight every action and execute in order under a ticket lock. Use GroupMemberAdder with current destination-specific authority and allowed groups. Configure ten-minute rule and closure sweeps with indexed due times. Persist timeline events inside the mutation and dispatch internal workflow triggers after commit. Record desk settings diffs and use StaffActionLogger for creation/group changes. Aggregate dashboard results after desk and viewer filtering.
5. **File ingestion (FR-018–021).** Extract links only from verified customer mail. Check exact trusted host at each redirect and use a bounded streaming job with connection, read and overall deadlines. Apply the 250 MiB cap during transfer even without Content-Length. A private destination needs a desk entry within an admin-approved host, port and address range. Retain TLS hostname verification and connect only to validated addresses. Persist protected file bindings and fixed retry times. Keep the original URL visible even on failure.

## Acceptance and rollout

Enable one partner inbox at a time. Verify the mail, portal, privacy and load scenarios in the quickstart before expanding. Track unintended splits, clicks per solve, portal p95 and invitation-to-rating conversion against SC-001–005. Disabling the plugin stops routing, portal access, scheduled rules and pending desk deliveries. Preserve tickets and issued numbers for re-enable. Keep desk whispers and files fail-closed if the plugin is disabled, and verify this explicitly.
