# Implementation Plan: Support Desk

**Feature identifier** `001-support-desk` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Feature specification](spec.md)

## Summary

Ship a disabled-by-default bundled plugin that turns an existing group private message into a support ticket. The topic and posts remain the conversation of record. Desk services own references, participant membership, lifecycle and delivery. Browser, email, integration and scheduled actions call the same services. Customers use a separate mailbox-authenticated portal.

## Technical Context

| Area | Design |
|---|---|
| Runtime and platform | Discourse web application and workers on Linux. Use Ruby ~> 4.0.0, Rails components 8.1.4.1, Ember ~7.3, Glimmer JS, SCSS, pnpm per the checkout. |
| Primary dependencies | Rails engines, Guardian, Service::Base, PostCreator, Discourse mail pipeline, Active Record, Sidekiq, UI kit/FormKit, Prawn for PDF output. Use optional adapters for Assign and Workflows. |
| Storage | PostgreSQL owns membership, transitions, counters and job deduplication. Redis backs jobs and throttling. Use protected local/object storage for large uploads, persistent database delivery intents for retry. |
| Testing | Request/service/job and mail RSpec, PDF inspection, UI QUnit and system specs, mixed-identity portal load validation. |
| Performance and scale | Portal list page of 30. Index both membership lookup directions and preload public summaries. Target p95 below 300 ms at 5,200 views over 20 minutes with 1,400 solved notifications. Stream files up to 250 MB. Batch background work by desk and primary key. |
| Distribution | Business and Enterprise hosted availability coordinated with deployment owners. Beta for Northwind, Kestrel, Tallis and Fernhill on 1 February 2027. GA target Discourse 3.7 on 16 March 2027. Keep licensing outside this plugin. |

## Constitution Check

**Before research — pass.** The repository constitution is an unratified template with no enforceable principles. Apply AGENTS.md as engineering guidance. Plan a plugin, retain existing PM identity and use the existing framework APIs. No JSON:API Kit changes are required.

**After design — pass.** Each mutation has a server-side policy and transactional owner. The design confines new core hooks to generic mail, visibility, upload and HTTP policy seams where the existing behavior cannot satisfy the spec. Existing callers retain their defaults. Use repository migration and test conventions during implementation, translate display strings and lint changed implementation files before handoff.

## Project Structure

### Documentation (this feature)

[Research](research.md) records decisions and alternatives. The [data model](data-model.md) defines persistence and transitions. The [interface contracts](contracts/interfaces.md) define callers, permissions, email and events. The [quickstart](quickstart.md) defines acceptance and release checks.

### Source code (planned paths relative to repository root)

~~~text
plugins/discourse-support-desk/
  plugin.rb                         # enabled setting, hooks, scopes, plugin registration
  config/{routes.rb,settings.yml,locales/}
  db/migrate/
  app/{models,services,controllers,serializers,views,mailers,jobs}/
  lib/discourse_support_desk/        # engine, audience policies and adapters
  assets/javascripts/discourse/     # group inbox, topic sidebar, composer, admin
  assets/stylesheets/
  spec/                             # request, service, jobs, mail and system coverage
  test/javascripts/
~~~

Track the bundled directory via the plugin allowlist in `.gitignore` and register official metadata in `config/official_plugins.json`. The bundle list derives from tracked plugin directories. Mount staff routes inside the engine and render the customer portal in its own Rails layout. Keep branding desk-scoped on detail pages and use site branding for an unscoped sign-in or mixed-desk list.

## Delivery design

1. **Desk and inbox (FR-001–013).** Add opt-in settings, scoped policies, transactional allocation, historical conversion and a single inbound dispatcher. Preserve ordinary group inbox behavior when disabled. Extend existing topic lists/search to resolve exact references within visible topics. Mount sidebar and composer controls on eligible PMs only. Integrate Assign through its supported operations when enabled, retaining existing assignments on conversion and synchronizing changes from either surface. Use a plugin assignee when Assign is unavailable. Enforce agent eligibility on new selections.
2. **Shared actions and automation (FR-014–017, FR-028–032).** Recheck desk role, enrollment grants and assignment eligibility inside every application. Validate the complete ordered action set before committing changes, post the personalized reply once and publish effects after commit. Derive first response and state-entry time from durable transitions. Expose configuration via admin routes for site admins and a desk-scoped settings page for leads. Scope dashboard queries before aggregation.
3. **File intake (FR-018–021).** Extract trusted URLs only after saving authorized customer mail. Queue independent streaming jobs with bounded time, redirects, bytes and disk usage. Protect private storage and record failures as staff-visible events. Details are in the interface contract.
4. **Customer portal and resolution (FR-022–027, FR-029).** Render HTML and JSON from one membership-scoped projection. Provide signed portal-only sessions, private delivery endpoints, solved-transition outbox entries, PDF variants and recipient-bound ratings. Recheck recipients just before sending each job and avoid duplicate core notifications. Record a cutoff for each solved transcript.
5. **Rollout (FR-033).** Install the additive schema with the feature off. Enable per pilot site, create desks explicitly and test a small conversion batch before wider use. Disable entry points and pending deliveries/fetches when the flag is off, preserving ticket data and restrictions on existing private content. Compare pilot outcomes and run the load and privacy checks before GA.
