# Implementation Plan: Community Links

**Branch**: `001-community-links` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-community-links/spec.md`

## Summary

Two Discourse sites link through a one-time code, then category moderators bridge a category on each so that topics, replies, edits, files and moderation appear on both.

It is built as a bundled plugin, `plugins/discourse-community-links`, off by default, with no change to core behaviour. Four choices carry most of the design:

1. **Send references, decide late.** The outgoing queue stores which post changed, not its text. The text is read, and permission to share it checked, at the moment of every send. Moving or hiding a post therefore stops it even if it was already queued.
2. **Trust mappings, not ids.** Incoming changes can only touch topics and posts recorded as shared on the named bridge.
3. **One gate each way.** `SharingPolicy` alone decides what leaves. `InboundChange::Apply` alone changes local content, under row locks that removal and pausing also take.
4. **Own network client.** Every connection resolves, checks and pins the address itself, so neither a partner nor a site admin can reach an internal host that the hosting operator has not permitted.

Reasons and alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Ruby 4.0 with Rails 8.1 components; JavaScript (`.gjs`, `.js`) with Ember 7.3

**Primary Dependencies**: existing ones only: Sidekiq 7.3, `FinalDestination::HTTP`, `Service::Base`, FormKit, ui-kit. Cryptography from Ruby's `openssl` and `ActiveSupport::MessageEncryptor`. No new gem or npm package

**Storage**: PostgreSQL, 15 new tables ([data-model.md](data-model.md)); Redis for rate limits and locks; the site's existing file store

**Testing**: RSpec (services, requests, jobs, system, multisite round trips, a hostile-partner suite) and QUnit

**Target Platform**: self-hosted and hosted Discourse, including multisite and subfolder installs

**Project Type**: web application, delivered as a bundled plugin

**Performance Goals**: 20 changes per second arriving, 95% visible within 10 seconds and 99% within 60 (SC-002). An outage of up to 6 days is caught up within 12 hours (SC-003). Queued changes drain at up to 50 per second per link, which, after the longest 6-hour wait, covers a sustained average of about 2 changes per second over 6 days

**Constraints**: under core's 200 requests per minute per IP; no extra query per post on topic pages; posting must not wait for a partner; no external call while a database transaction is open; no secret, post text or internal response in logs or records

**Scale/Scope**: 10 links per site by default, 50 created subcategories per bridge; 8 user stories, 67 requirements; 1 admin area, 1 category panel, 1 preferences page

No item is left as NEEDS CLARIFICATION. Seven items need a named person's agreement: [Items to confirm](research.md#items-to-confirm).

## Constitution Check

*GATE: passed before Phase 0; checked again after Phase 1.*

`.specify/memory/constitution.md` is still the unfilled template and sets no rules. The gates below come from the repository's binding guide, `CLAUDE.md`.

| Gate | Before design | After design |
|------|---------------|--------------|
| JSON:API Kit not changed without its owner | Pass | Pass: not used |
| Business logic in `Service::Base` services; controllers thin; rate limits in controllers | Pass | Pass: see structure |
| Permissions through Guardian on both route and action | Pass | Pass: [local-api.md](contracts/local-api.md); category moderators checked for the specific category |
| Outbound requests through `FinalDestination::HTTP`, every hop validated, certificate checks never disabled | Pass | Pass: a subclass that only adds rules (R4) |
| Partner text escaped or cooked locally; no `{{{ }}}` or unsafe HTML | Pass | Pass: R8 |
| No N+1 queries; batches for large sets | Pass | Pass: mappings preloaded with `TopicView.on_preload` |
| Zero-downtime migrations made with the generators | Pass | Pass: new tables only |
| ui-kit, FormKit, BEM, translatable sentence-case text | Pass | Pass |
| No plugin names in core | Pass | Pass: registration files only |
| Correct HTTP status codes | Pass | Pass |
| Knowledge kept in the repository | Pass | Pass: this directory and the plugin README |

No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions
├── data-model.md        # Tables, states, settings
├── quickstart.md        # Validation guide
├── contracts/
│   ├── partner-api.md   # Site to site
│   └── local-api.md     # Front end, UI places, staff log
├── checklists/
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/discourse-community-links/
├── plugin.rb                       # Registration, event handlers, serializer additions
├── README.md                       # Admin and operator notes
├── about.json  package.json  tsconfig.json
├── config/
│   ├── routes.rb  settings.yml
│   └── locales/{client,server}.en.yml
├── db/migrate/
├── app/
│   ├── controllers/community_links/
│   │   ├── partner/                # base (authentication), info, links, bridges, changes, files, connections
│   │   ├── admin/                  # links, invitations, hosts, activity, identity
│   │   └── bridges, categories, connections, flags
│   ├── models/community_links/     # One per table in data-model.md
│   ├── serializers/community_links/
│   ├── services/community_links/
│   │   ├── link/                   # invite, preview, accept, confirm, refresh, rotate, remove
│   │   ├── host/                   # approve
│   │   ├── bridge/                 # offer, propose, accept, decline, change_terms, pause, resume, remove, set_moderation
│   │   ├── outbound_change/        # record, build_batch
│   │   ├── inbound_change/         # receive, apply, and one action per change kind
│   │   ├── remote_user/            # upsert, anonymize
│   │   ├── account_connection/     # start, confirm, finish, end
│   │   └── partner_moderation/     # sync_list, resolve_flag
│   └── jobs/
│       ├── regular/community_links/    # send_changes, apply_changes, copy_file, backfill, finish_link, clean_up_link, transfer_posts, send_removal_notice
│       └── scheduled/community_links/  # refresh_partners, reconcile, send_moderator_lists, expire, prune
├── lib/community_links/
│   ├── engine.rb  site_identity.rb
│   ├── envelope.rb  link_code.rb  key_exchange.rb  secret_box.rb
│   ├── address_policy.rb  partner_http.rb  partner_client.rb
│   ├── audience.rb  sharing_policy.rb  capture.rb  applying.rb
│   ├── outbound_text.rb  inbound_text.rb
│   ├── inbound_post_policy.rb  mirror_guardian.rb
│   └── extensions/                 # guardian, topic, post, user, category validations
├── admin/assets/javascripts/discourse/
│   ├── routes/admin-plugins/show/
│   └── templates/admin-plugins/show/   # links (index, new, accept, show), activity
├── assets/
│   ├── javascripts/discourse/      # route maps, initializers, components (bridge panel, badge, notice, composer hint, card)
│   └── stylesheets/
├── spec/                           # lib, models, services, requests, jobs, system, multisite, hostile_partner, fabricators, support
└── test/javascripts/
```

Outside the plugin, only registration: `.gitignore`, `.github/labeler.yml`, `config/official_plugins.json`, `translator.yml`, `tsconfig.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml`, `db/structure.sql`. A `CODEOWNERS` entry is for the owning team to add.

**Structure Decision**: a bundled plugin following `plugins/discourse-workflows` (engine, namespaced services and models) and `plugins/chat` (preferences page and category tab).

## Design

### How a post crosses

```text
Home site                                        Other site
post saved ─▶ Capture: on a shared bridge?
              │ yes: add outbound_change (ids only)
              ▼
send_changes (one per link)
  SharingPolicy again, build from current data
  signed batch ─────────────────────────────────▶ authenticate, store, answer per change
                                                  ▼
                                                 apply_changes (one per topic)
                                                  lock link + bridge, check mapping and direction
                                                  InboundText ─▶ InboundPostPolicy ─▶ PostCreator
                                                  commit ─▶ notifications, live update
                                                  ▼
file endpoint checks sharing again ◀───────────── copy_file, then swap link for file
```

### Extension points used

| Need | Mechanism |
|------|-----------|
| Posts and edits | `post_created`, `post_edited`, `post_destroyed`, `post_recovered`, `post_moved`, `first_post_moved`, `posts_moved` |
| Topics | `topic_status_updated`, `topic_category_changed`, `topic_trashed`, `topic_recovered` |
| Hidden state | `add_model_callback(:post, :after_commit)`, since unhiding has no event |
| Flags | `flag_created`, `reviewable_transitioned_to` |
| People and roles | `user_added_to_group`, `user_removed_from_group`, `user_suspended`, `user_silenced`, `user_updated`, `user_anonymized`, `user_destroyed` |
| Audience | `category_updated`, `category_destroyed`, `group_destroyed`, `site_setting_changed`; always checked again when sending |
| Permissions | `reloadable_patch` prepends on `Guardian` |
| Messages to shadow accounts | `:guardian_can_send_private_message` modifier |
| Interface | Table in [local-api.md](contracts/local-api.md#user-interface) |

### Trust boundaries

| Boundary | Threat | Defence |
|----------|--------|---------|
| Partner to us | Writing to private topics; posting as our members | Mapping tables; connection proved on both sites |
| Partner text to our renderer | Attaching our private files, notifying groups, script | `InboundText` removes upload references and group mentions; local cooking |
| Partner addresses to our network | Reaching internal services, redirects, DNS changes | `AddressPolicy` at connection time, operator ranges, pinned address |
| Our content to partner | Leaks through moves, permission changes, retries, backfill | `SharingPolicy` at every send; withheld content |
| Partner moderators | Reaching unshared topics or the review queue | Own table and named overrides; no category moderation membership |
| Member's browser | Tricked into joining an attacker's account | Same-session check on return |
| Our database copy | Secrets read from a backup; copied site posting to partners | Encryption at rest; identity tied to address |

## Delivery order

Each step leaves the plugin working and testable. The feature stays off by default throughout.

| Step | Delivers | Requirements |
|------|----------|--------------|
| 0. Foundation | Plugin skeleton, settings, identity, envelope, secrets, address policy, client, test partner helper | 001, 007, 010, 012 to 016, 032, 040 |
| 1. Links (US1) | Invite, accept, host approval, admin pages, **and removal** | 002 to 006, 009, 011, 062, 063, 065 |
| 2. Bridges (US2) | Offer, propose, agree, pause, subcategories, panel | 017 to 025, 027 |
| 3. Conversation (US3) | Capture, send, apply, shadow accounts, text rules, moves, backfill, badges | 026, 028 to 039, 041, 042, 044, 048 |
| 4. Ending (US4) | Notices, clean-up, races between removal and work in progress | 046 (link part), 062 to 064 |
| 5. Files (US5) | Copying, restricted files, failures; avatars and logos | 057 to 061 |
| 6. Moderation (US6) | Partner moderators, mirrored actions, flags | 049 to 056 |
| 7. Connections (US7) | Connect, transfer, disconnect | 043, 045 to 047 |
| 8. Health (US8) | Activity, rotation, reports, load check | 008, 066, 067 |

- Removal is started in step 1 so that no build can share content it cannot stop.
- Links can be used without partner moderation or connections, so steps 0 to 5 are the smallest useful beta. The beta on 8 Feb 2027 is six weeks after this plan. If time runs short, step 7 is the first to move to GA and step 6 the second; that is the PM's decision, as Lumen's main request is step 7.
- Rotation must be in place before a customer uses a link in production.

## Test Approach

- **Hostile partner suite**, written with each step rather than at the end: one spec per refusal and attack in [partner-api.md](contracts/partner-api.md#refusals).
- **Leak matrix**: every way content becomes ineligible (move, narrower audience, hide, whisper, delete, unshare, remove, pause) against every way it is sent (new, edit, retry, reconcile, backfill, file request, flag).
- **Race specs**: removal and pausing against sending and applying, using real threads and connections.
- **Round trips** across two test databases for US1 to US7, asserting both sides hold the same posts and state (SC-004).
- **System specs**: linking, bridging, notices, badges and connecting, including keyboard use.
- **Two real sites**: [quickstart.md](quickstart.md), before beta.

## Risks

| Risk | Effect | Response |
|------|--------|----------|
| The PRD changes are not agreed | Rework of identity, moderation or network rules | Confirm before step 1; most affect separate steps |
| Low-priority queue is slow on a busy site | SC-002 missed | Load check before beta; queue delay shown in Activity |
| Core changes to `PostCreator` or `Guardian` | A check silently lost | Specs assert outcomes (a suspended member's post is refused), not calls |
| Another plugin edits or blocks posts during applying | Failed changes | Recorded with a safe reason; the reconciler does not repeat a refused change |
| Many partners behind one hosting address | Shared request limit | Hosting to confirm; batches keep each link near 60 per minute |
| Live update sent just before commit | A reader's page misses a post until refresh | Publish again after commit; covered by a system spec |
| Large first backfill (up to 500 topics) | Load on both sites | Lowest-priority queue, paced, waiting work limited per link |

## Complexity Tracking

No gate is violated, so nothing needs justification here.
