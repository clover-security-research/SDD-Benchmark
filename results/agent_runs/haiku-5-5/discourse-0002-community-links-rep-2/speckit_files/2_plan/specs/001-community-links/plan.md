# Implementation Plan: Community Links — bridged categories between communities

**Branch**: `001-community-links` (spec directory name; no git branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-community-links/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Community Links is an optional, off-by-default Discourse capability that pairs two sites (a *link*), lets category bridge managers pair a category on each side (a *bridge*), and then mirrors topics, posts, edits, status changes, moderation actions and flags across the bridge. Authors are attributed either to a matched local user (one-way email fingerprint) or to a non-login *remote identity* per (link, partner user). Uploads are copied locally.

Technical approach (details in [research.md](research.md)):

- Ship as a **bundled plugin**, `plugins/discourse-community-links`, gated by a master site setting (`community_links_enabled`, default `false`) that also requires `enable_category_group_moderation`. Core changes are limited to one small, opt-in extension to `FinalDestination` (per-call private-host allowance) and nothing else.
- **Site-to-site transport** is signed JSON over HTTPS. Each link has a shared secret (current + previous for 24h after rotation). Outbound items are persisted as `delivery` rows first, then sent by a Sidekiq job. A per-minute scheduled poller retries due rows with the backoff in FR-022. Inbound requests are authenticated by signature only (no session, no CSRF), following the existing webhook-style controller pattern.
- **Ordering** is per (bridge, origin topic) via a monotonically increasing sequence assigned at enqueue time. Inbound application takes a `DistributedMutex` per topic key and parks out-of-order replies for retry (FR-020).
- **Mirroring** hooks into existing post and topic lifecycle events (`PostCreator`, `PostRevisor`, `PostDestroyer`, `TopicStatusUpdater`, topic moves) through `DiscourseEvent`/plugin event hooks rather than patching core models. Inbound writes go through `PostCreator`/`PostRevisor`/`TopicStatusUpdater` with validations and posting-restriction checks skipped for remote authors (FR-017) while content is still cooked locally (FR-019).
- **Admin and bridge UI** is Ember in the plugin's `assets/javascripts`, built from `ui-kit` primitives and FormKit, with `DPageHeader`-style admin routes per `discourse-admin-ui`.
- **Data** lives in plugin-owned PostgreSQL tables created by migrations that follow `discourse-migration`. No Discourse core tables are altered.

## Technical Context

**Language/Version**: Ruby (Rails, Discourse core version of this checkout) for the server; JavaScript/Glimmer for plugin UI (`.js`/`.gjs` for business logic and templates; TypeScript only for platform-level helpers, per CLAUDE.md).

**Primary Dependencies**: Discourse core plugin API (`plugin.rb`, `enabled_site_setting`, `register_asset`, `add_to_serializer`, `reloadable_patch`), Sidekiq jobs (`Jobs::Base`, `Jobs::Scheduled`), `FinalDestination` (SSRF-safe outbound HTTP), `UploadCreator`, `PostCreator`/`PostRevisor`/`PostDestroyer`, `TopicStatusUpdater`, `Guardian`, `StaffActionLogger`, `Reviewable`, `DistributedMutex`, `ActiveSupport::MessageEncryptor` (secret at rest), `OpenSSL::HMAC` (request signing and email fingerprint), ui-kit `d-*` components and FormKit on the frontend.

**Storage**: PostgreSQL, plugin-owned tables only (see [data-model.md](data-model.md)). Uploads stored through Discourse's existing upload storage (local or S3).

**Testing**: RSpec for models, services, jobs, controllers, and request specs for the signed endpoints (`plugins/discourse-community-links/spec`, using `.skills/discourse-writing-rspec-tests`). Two-site integration tests run as two in-process test "sites" by stubbing the partner base address with a local fixture server; no real second Discourse is required for CI. QUnit for plugin frontend (`bin/qunit`, using `.skills/discourse-writing-js-tests`). Operators run the scenarios in [quickstart.md](quickstart.md) on two dev sites.

**Target Platform**: Linux servers running Discourse (hosted and self-hosted, the 3.7 release line for self-hosters per spec Assumptions).

**Project Type**: Web application feature delivered as a bundled Discourse plugin (server + Ember UI + background jobs + a small site-to-site HTTP API).

**Performance Goals**: 95% of new topics in a bridged category visible on the other site within 30 s (SC-001); 95% of moderation actions within 30 s (SC-005); inbound throughput up to 20 items/s per site (spec Assumptions) at low job priority; no request-path blocking on partner calls.

**Constraints**:
- Off by default; no effect on sites that do not enable it.
- Partner HTML is never stored for display or rendered (FR-019).
- Email addresses are never exchanged; only an HMAC fingerprint of the lowercased primary email (FR-025).
- Outbound requests to partner hosts go through `FinalDestination` with a per-link allowance (FR-036). The allowance must not weaken SSRF protection for any other address (FR-036, `SSRFDetector` stays in force for everything else).
- Redirects ≤ 3, each hop re-validated; downloads capped at the configured size (≤ 100 MB) with a 30 s read timeout (FR-034).
- Inbound items dedupe by delivery identifier for 30 days (FR-021); delivery records are purged after 30 days.
- Remote identities cannot log in and hold no email (FR-023).
- Remote authors never join local groups (FR-017).

**Scale/Scope**: Beta: three partners (Northwind, OpenGrid, Castell) on hosted sites plus one self-hosted partner. Up to 10 links per site (FR-001 default). Backfill of 30 topics per bridge (FR-013). Retry horizon 7 days (FR-022).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder `[PRINCIPLE_1_NAME]` … sections, no ratified version), so it defines no gates. In its place, the gates below are taken from the repository's `CLAUDE.md`, which is the governing guide for this checkout. Recorded here so `/speckit-analyze` can check them.

| Gate (source: CLAUDE.md) | Status | How the plan meets it |
|---|---|---|
| JSON:API Kit changes need owner approval (CODEOWNERS) | PASS | No Kit/framework change is needed. The plugin uses existing plugin, serializer and route APIs. |
| Core changes kept minimal | PASS with note | One opt-in addition to `lib/final_destination.rb` (per-call allowance). It is not part of the Kit and is needed to satisfy FR-036 without weakening SSRF checks elsewhere. Reviewed by the hosting reviewer (spec Assumptions). |
| Business logic in service objects, not controllers | PASS | Services under `app/services/community_links/` with `Service::Base` (see `discourse-service-authoring`). Controllers only parse, authenticate and call services. |
| Guardian for authorization; admin-only link actions (FR-006) | PASS | `Guardian` extension for `can_manage_community_links?` (admins) and `can_manage_bridge?` (category moderators or admins). |
| Migrations via `.skills/discourse-migration` | PASS | All schema changes are plugin migrations under `db/migrate`. |
| Staff action logging (FR-044) | PASS | `StaffActionLogger` calls for the six listed actions. |
| SSRF/TLS rules (CLAUDE.md Security) | PASS | `FinalDestination` only, validate every hop; no `verify: false`; `Net::HTTP` options set on `start`. |
| Plain HTTP only for partner-announced hosts (FR-033) | PASS | Enforced in the URL allowlist check before `FinalDestination` is called. |
| XSS: no partner HTML rendered, no `innerHTML` (CLAUDE.md) | PASS | Partner `cooked` is ignored; content is re-cooked from raw. |
| Use ui-kit + FormKit + BEM (CLAUDE.md JS/UI) | PASS | See Project Structure and [research.md](research.md) D9. |
| Translatable strings, sentence case | PASS | Plugin locale files; copy is written as sentence case. |
| Persist knowledge for all developers (CLAUDE.md) | PASS | Decisions recorded in `research.md`, not chat. |
| Lint before hand-off | DEFERRED | Run `bin/lint --fix` on changed files at implementation time. |

**Post-design re-check (after Phase 1)**: all gates above still hold with the artifacts in this directory. One open item is carried forward rather than resolved here: the wire-level details fixed by PRD §7 (signed format, identifier shapes, manifest shape) are not in this repository. [contracts/partner-link-api.md](contracts/partner-link-api.md) records the contract as derived from the spec and marks the fields that must be reconciled with the PRD before beta.

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── spec.md                       # Feature specification (input)
├── plan.md                       # This file (/speckit-plan output)
├── research.md                   # Phase 0 output: decisions, rationale, alternatives
├── data-model.md                 # Phase 1 output: entities, tables, state transitions
├── quickstart.md                 # Phase 1 output: runnable validation guide
├── contracts/
│   └── partner-link-api.md       # Phase 1 output: site-to-site HTTP contract
├── checklists/
│   └── requirements.md
└── tasks.md                      # Phase 2 output (/speckit-tasks) — NOT created by /speckit-plan
```

### Source Code (repository root)

Single bundled plugin. Paths follow the layout of existing bundled plugins such as `plugins/discourse-templates` and `plugins/discourse-workflows`.

```text
plugins/discourse-community-links/
├── about.json
├── plugin.rb                              # enabled_site_setting :community_links_enabled; wiring only
├── config/
│   ├── settings.yml                       # master switch, max links, upload MB, backfill count
│   ├── locales/server.en.yml              # staff-action and notice strings
│   ├── locales/client.en.yml              # UI strings
│   └── routes.rb                          # /community-links/... (admin JSON, inbound signed API)
├── db/migrate/                            # plugin migrations (see data-model.md)
├── app/
│   ├── controllers/community_links/
│   │   ├── admin/links_controller.rb      # invite, accept, confirm, remove, rotate (admin)
│   │   ├── admin/activity_controller.rb   # per-link delivery stats (FR-045)
│   │   ├── bridges_controller.rb          # propose, accept, pause, resume, remove (bridge managers)
│   │   └── inbound_controller.rb          # signed site-to-site endpoints; no session, no CSRF
│   ├── models/community_links/            # Link, Bridge, MirroredTopic, MirroredPost, RemoteIdentity, Delivery, Invitation
│   ├── serializers/community_links/
│   ├── services/community_links/          # Service::Base objects: link/*, bridge/*, outbound/*, inbound/*, media/*
│   └── jobs/
│       ├── regular/community_links_deliver.rb         # send one delivery now (live path)
│       ├── regular/community_links_apply_inbound.rb   # apply one inbound item under topic mutex
│       ├── regular/community_links_import_upload.rb   # fetch + store one partner file
│       ├── regular/community_links_backfill.rb        # copy the N most recent topics on activation
│       └── scheduled/
│           ├── community_links_retry_deliveries.rb    # per-minute poller for due retries
│           ├── community_links_refresh_manifests.rb   # daily upload-host refresh (FR-037)
│           ├── community_links_purge_records.rb       # 30-day dedupe and delivery purge
│           └── community_links_expire_parked.rb       # parked items past 10 attempts → failed
├── lib/community_links/
│   ├── signing.rb                         # HMAC-SHA256 over timestamp + nonce + body; rotation window
│   ├── fingerprint.rb                     # keyed HMAC of lowercased primary email (FR-025/026)
│   ├── manifest.rb                        # build/parse this site's link manifest
│   ├── payload/                           # build outbound item bodies; strip whispers/hidden/small-action/PM
│   ├── mirror/                            # event listeners → outbound enqueue
│   ├── identity/                          # matching + remote identity creation
│   ├── media/                             # URL allowlist, redirect/size/timeout policy, rewrite to local upload
│   └── guardian_extension.rb
├── assets/
│   ├── javascripts/discourse/
│   │   ├── routes/ and templates/         # admin: links list, link detail/activity, invite/accept flows
│   │   ├── components/                    # category bridge panel, via badge, remote-identity card
│   │   └── lib/                           # API clients (plain JS; models per discourse-warpdrive-models if persisted)
│   └── stylesheets/community-links.scss   # BEM block `community-links-*`
└── spec/
    ├── requests/                          # signed inbound API, admin JSON, auth refusals (FR-006)
    ├── models/ services/ jobs/ lib/       # backoff schedule, ordering, dedupe, fingerprint, media policy
    ├── system/                            # two-site scenarios with a local partner fixture
    └── fabricators/
frontend/discourse/app/
└── lib/load-*.js                          # none required: plugin uses only core-bundled dependencies
test/javascripts/                          # QUnit: components and acceptance
```

**Structure Decision**: One bundled plugin, `plugins/discourse-community-links`, with server code split into `app/` (controllers, models, services, jobs) and `lib/community_links/` (pure protocol helpers that do not depend on request state, so they can be unit tested). The feature is delivered as a plugin rather than core code because it is off by default, has its own tables and background jobs, and spec Assumptions name it as an "optional bundled capability". The only core-side change is the per-call private-host allowance on `FinalDestination` (research D6); everything else attaches via plugin hooks. No new npm dependencies are needed.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Core change to `FinalDestination` (per-call allowance) | FR-036 requires private-network reachability scoped to one link's declared hosts. `SSRFDetector` blocks private ranges at connect time, and the existing allowance (`allowed_internal_hosts`) is site-wide and S3-only. | A plugin-side HTTP client would duplicate SSRF checks and risk a bypass; a site-wide setting violates FR-036 ("no other address may be reached on this basis"). |
| Per-link shared secret encrypted with a derived key | Secret must be stored retrievably to sign and verify, and must not sit in plaintext. | Hashing is impossible for HMAC keys; plaintext is rejected by the spec's security posture. |
