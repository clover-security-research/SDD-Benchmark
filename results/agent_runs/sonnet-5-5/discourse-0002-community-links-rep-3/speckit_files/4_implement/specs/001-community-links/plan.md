# Implementation Plan: Community Links

**Branch**: `001-community-links` (spec directory name only; no git branch was created) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-community-links/spec.md`

## Summary

Community Links is a new bundled plugin, `plugins/discourse-community-links`, off by default. It lets two Discourse sites form an authenticated link (invite code, handshake, derived shared secret). Category managers then bridge a category on each side, and topics, replies, edits, state changes, deletions and moderation are mirrored. Mirroring is asynchronous and signed, idempotent and ordered per topic. Remote authors become non-login stand-in users, or opted-in matched local users. Uploads are re-hosted through an SSRF-hardened fetcher.

The approach uses only existing Discourse mechanisms:

- **Plugin structure**: a standard plugin (`plugin.rb`, models, services built on `Service::Base`, Sidekiq jobs, Guardian extensions, staff action logger, admin UI under the admin sidebar).
- **Protocol**: a small versioned HTTP protocol under `/community-links/v1/*`, using plain Rails controllers with HMAC-signed request bodies. It does not use the JSON:API Kit (see research R1).
- **Moderation**: category group moderation (`CategoryModerationGroup`) and the existing post/topic creator and revisor services.
- **Outbound fetches**: `FinalDestination` with a link-scoped host approval layer on top (research R6).

## Technical Context

**Language/Version**: Ruby (repo version, Rails), JavaScript/Glimmer (`.gjs`) for the admin and category-settings UI, and TypeScript only for any platform-level code.

**Primary Dependencies**: Discourse core (`PostCreator`, `PostRevisor`, `TopicCreator`, `Guardian`, `StaffActionLogger`, `Jobs`, `UploadCreator`, `FinalDestination`, `Service::Base`, `CategoryModerationGroup`, `ReviewableFlaggedPost`), Sidekiq with the rate limiter, Ruby stdlib `OpenSSL` for HMAC/HKDF/Ed25519-free symmetric signing. No new gems.

**Storage**: PostgreSQL. All tables are prefixed `community_links_` and ship in the plugin's `db/migrate`. Redis is used only for the per-link inbound rate bucket and the per-topic ordering lock, through existing `DistributedMutex` and `RateLimiter`.

**Testing**: RSpec (model, service, request, job and system specs using fabricators and page objects), QUnit for the frontend. Two-site scenarios are simulated in request specs by routing a second "site" through stubbed HTTP, plus one multisite-style integration spec.

**Target Platform**: Discourse server (Linux) and the web client.

**Project Type**: Web application, delivered as a bundled plugin (Rails backend and Ember frontend in one plugin directory).

**Performance Goals**: 95% of changes appear on the partner within 10 seconds (SC-001). The inbound endpoint handles 20 deliveries per second per site (FR-020). Receipt only authenticates, de-duplicates and enqueues. Applying happens in a job.

**Constraints**:

- Nothing is sent or applied after unlink (SC-003), so link, bridge and feature state is checked at the point of send and at the point of apply.
- No private content, email or flagger identity may leave the site (SC-006).
- Secrets are never displayed or logged, and are compared in constant time.
- Retries: 1 minute to 6 hours, for up to 7 days. Delivery records are kept 30 days.

**Scale/Scope**: At most 10 links per site by default, with a few hundred bridges and low thousands of deliveries per day per link. Exactly two sites per link.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it defines no project-specific principles or gates. The binding rules are therefore the repository's `CLAUDE.md` and `.skills/`. They are evaluated below as the gates.

| Gate | Status | Notes |
|------|--------|-------|
| JSON:API Kit is owner-controlled (`CODEOWNERS`: `@Flink`) | PASS | The plan does not modify `lib/json_api_kit/`, `app/controllers/json_api_kit/` or related paths, and does not need to. The feature uses its own protocol controllers. If a later task needs the Kit changed, work stops and goes to `@discourse/dev-xp`. |
| Business logic in `Service::Base` services | PASS | Link, bridge and delivery actions are services, with thin controllers. |
| Guardian for authorization | PASS | New `Guardian` extension methods for admins and category managers. |
| SSRF (`FinalDestination`, validate every redirect hop) | PASS | Single fetcher class, see research R6. |
| TLS and timeouts via `FinalDestination::HTTP` | PASS | Plain HTTP only for admin-approved private hosts, never by disabling verification. |
| Translatable strings, sentence case | PASS | `config/locales/{client,server}.en.yml`. |
| Site settings conventions | PASS | `config/settings.yml` in the plugin (skill `discourse-site-settings`). |
| Migrations conventions | PASS | Plugin migrations follow skill `discourse-migration`. |
| Frontend conventions (ui-kit, FormKit, BEM, admin UI skill) | PASS | Admin pages follow skill `discourse-admin-ui`. |
| HTTP codes (204/200/201) | PASS | Contracts specify codes. |
| Tests required | PASS | See Project Structure and quickstart. |

**Post-design re-check (after Phase 1)**: PASS. The data model and contracts introduce no violations. Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── partner-protocol.md   # site-to-site HTTP protocol
│   └── admin-api.md          # admin/category-manager endpoints used by the UI
├── checklists/requirements.md
└── tasks.md                  # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/discourse-community-links/
├── plugin.rb
├── about.json
├── config/
│   ├── settings.yml                      # enabled (false), max_links, max_upload_mb, backfill_topics
│   ├── routes.rb
│   └── locales/{client,server}.en.yml
├── db/migrate/                           # community_links_* tables
├── app/
│   ├── models/community_links/           # Link, Bridge, MirroredTopic, MirroredPost, RemoteAuthor, Delivery, ApprovedHost, UsedCode
│   ├── controllers/community_links/
│   │   ├── protocol_controller.rb        # /community-links/v1 (signed)
│   │   ├── links_controller.rb           # admin
│   │   ├── bridges_controller.rb         # category managers
│   │   └── activity_controller.rb        # admin
│   ├── services/community_links/
│   │   ├── link/{invite,accept,confirm,remove,rotate_secret}.rb
│   │   ├── bridge/{propose,accept,pause,resume,remove,approve_restricted}.rb
│   │   ├── delivery/{receive,apply}.rb
│   │   └── identity/resolve.rb
│   ├── jobs/{regular,scheduled}/         # send_delivery, apply_delivery, backfill, refresh_description, purge_deliveries, expire_secret
│   └── serializers/community_links/
├── lib/community_links/
│   ├── signature.rb                      # HMAC signing, secret derivation, dual-secret window
│   ├── partner_client.rb                 # outbound HTTP via FinalDestination
│   ├── safe_fetcher.rb                   # link-scoped SSRF policy for uploads/avatars/metadata
│   ├── event_capture.rb                  # DiscourseEvent hooks -> outgoing deliveries
│   ├── payload_builder.rb                # outgoing event serialization (source text only)
│   ├── payload_applier.rb                # inbound application via PostCreator/PostRevisor
│   ├── upload_rehoster.rb
│   └── guardian_extension.rb
├── assets/javascripts/discourse/          # admin links/activity pages, category "Community links" tab, via-badge
├── assets/stylesheets/
└── spec/                                  # models, services, requests, jobs, lib, system; fabricators
```

**Structure Decision**: One new self-contained plugin, `plugins/discourse-community-links`. It matches how other optional features ship here (e.g. `discourse-solved`, `discourse-policy`) and keeps core and `lib/json_api_kit/` untouched. Core changes are not planned. If a needed extension point turns out to be missing, the task list must record it separately.

## Complexity Tracking

No Constitution Check violations to justify.
