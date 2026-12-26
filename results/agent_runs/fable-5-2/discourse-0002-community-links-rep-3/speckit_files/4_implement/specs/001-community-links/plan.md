# Implementation Plan: Community Links

**Branch**: `001-community-links` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-community-links/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Two Discourse sites are linked by their admins through a one-time code; category moderators then bridge a category on each side so topics, replies, edits, attachments and moderation are mirrored, with remote authors shown as clearly labelled partner identities.

Technical approach: a new bundled plugin, `plugins/discourse-community-links`, off by default. Linking uses a code-gated, address-bound handshake with an ephemeral key agreement; afterwards every site-to-site request is HMAC-signed per direction with replay protection. Local changes are captured from existing `DiscourseEvent`s into an outbox of *references*, and payloads are built — and eligibility decided — at send time. Incoming changes are authenticated, bounded, stored, and applied per topic in order; they can reach local content only through mirror records of the bridge they name. All outbound traffic for a link goes through one policy-bound HTTP client that pins the vetted address, re-checks every redirect hop, and allows private-network hosts only with an operator switch plus per-link admin approval. Details and rejected alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Ruby 4.0 (Rails, as pinned in `Gemfile.lock`); JavaScript/TypeScript with Ember + Glimmer (`.gjs`/`.gts`) for the frontend

**Primary Dependencies**: Existing only — Rails, Sidekiq (jobs), `Service::Base` (service objects, used unchanged), `FinalDestination::HTTP`/`Resolver`/`SSRFDetector` (outbound safety), `UploadCreator`, `PostCreator`/`PostRevisor`/`PostDestroyer`, `Guardian`, `StaffActionLogger`, `RateLimiter`, `DistributedMutex`, OpenSSL (HMAC-SHA256, HKDF, X25519), `ActiveSupport::MessageEncryptor`; frontend ui-kit (`d-*`), FormKit, plugin outlets. No new gems or npm packages.

**Storage**: PostgreSQL — new plugin tables prefixed `community_links_` (see [data-model.md](./data-model.md)); Redis via existing `RateLimiter`/`DistributedMutex`

**Testing**: RSpec (`bin/rspec`: model, service, job, request, integration, system specs; WebMock), QUnit (`bin/qunit`), `bin/lint`

**Target Platform**: Linux server (standard Discourse deployment); modern browsers supported by Discourse

**Project Type**: Bundled plugin for a web application (Rails backend + Ember frontend in one plugin directory)

**Performance Goals**: 95% of changes visible on the partner within 10 s at a sustained 20 incoming changes/s per site (SC-001); both sides converge within 1 minute (SC-002)

**Constraints**: Off by default; verified TLS for all link traffic (single documented exception for approved private upload hosts with digest check); zero application of partner changes after link removal; secrets encrypted at rest and never serialised or logged; attachment limit 25 MB default / 100 MB max enforced while streaming; delivery records kept 30 days; retries and pause holds up to 7 days; no change to owner-controlled frameworks (JSON:API Kit, service framework)

**Scale/Scope**: Up to 10 links per site by default, bridges per category tree ≤ 1, backfill 30 topics per bridge side; 72 functional requirements across 8 user stories; about 14 new tables, about 12 site-to-site endpoints, about 25 local endpoints, 1 admin area, 3 member/moderator UI surfaces

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: no principles have been ratified, so it defines no gates. Nobody was available to ask, so the decision taken is to gate on the repository's checked-in agent rules (`CLAUDE.md`), which are binding for work here. Ratifying a constitution is a separate step (`/speckit-constitution`) and was not done.

| Gate (source: `CLAUDE.md`) | Pre-research | Post-design | How the design meets it |
|---|---|---|---|
| Understand context before changes | PASS | PASS | Core behaviour was read before deciding (research R6, R9, R10 cite findings). |
| JSON:API Kit and service framework are owner-controlled; no change without approval | PASS | PASS | No file under the Kit or `lib/service*` changes (R2). If implementation hits a Kit limit, stop and ask the engineer to contact `@discourse/dev-xp`. |
| Business logic in services (`Service::Base`), thin controllers | PASS | PASS | Every state-changing action is a service under `app/services/discourse_community_links/`. |
| Security: Guardian for authorisation; state changes via POST/PUT/DELETE with CSRF; validate input server-side with length limits | PASS | PASS | Guardian extension for admin / bridge manager / account holder; bounds in both contracts. |
| TLS never weakened; TLS/timeouts passed to `Net::HTTP.start`; outbound to user-supplied URLs through `FinalDestination::HTTP` | PASS | PASS | `PartnerHttp` wraps `FinalDestination::HTTP`, never sets `VERIFY_NONE` (R6). |
| SSRF: validate every URL connected to, including each redirect hop | PASS | PASS | Host gate + vetted pinned address + per-hop re-check (R6); stricter than the site-wide policy and independent of `allowed_internal_hosts`. |
| HTTP status conventions (204/200/201) | PASS | PASS | See [contracts/local-api.md](./contracts/local-api.md). |
| Database: no N+1, batches for large sets, indexes; migrations via the migration skill | PASS | PASS | Indexes listed in the data model; match digests and backfill use batches. |
| UI from ui-kit primitives, FormKit for forms, BEM CSS, translatable sentence-case strings, no empty backing classes | PASS | PASS | R15. |
| Serializer changes update frontend `Fields` types and type tests together | PASS | PASS | Noted in the local API contract. |
| Tests written with the repository's RSpec/QUnit skills; lint once before hand-off | PASS | PASS | R17, [quickstart.md](./quickstart.md). |
| Knowledge persisted for all developers | PASS | PASS | Decisions are in `research.md`; the plugin gets a `README.md`. |

**Result**: no violations; Complexity Tracking is empty. One item is outside the plugin directory and is called out for reviewers: a new operator-only key in `config/global_settings.yml` (FR-015).

**Standing caveat (not a gate failure)**: the spec departs from the PRD in twelve places and asks for PM / eng lead / hosting sign-off before planning. Nobody was available; this plan implements the spec as written. A reversal of any of those decisions would change research R3, R6, R8, R11, R12 or R13.

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── site-to-site.md  # Protocol between linked sites
│   └── local-api.md     # Browser ↔ own site endpoints and serializer additions
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
config/global_settings.yml                      # + community_links_allow_private_network_partners (operator only)

plugins/discourse-community-links/
├── plugin.rb                                   # metadata, enabled_site_setting, event hooks, serializer additions, admin route
├── README.md
├── package.json / tsconfig.json
├── config/
│   ├── settings.yml                            # community_links_enabled, max links, attachment size, backfill size
│   ├── routes.rb                               # /community-links (partner + member) and admin routes
│   └── locales/{server,client}.en.yml
├── db/migrate/                                 # community_links_* tables
├── app/
│   ├── models/discourse_community_links/       # Link, Invitation, AcceptedHost, Bridge, MirroredTopic, MirroredPost,
│   │                                           # PartnerIdentity, AccountMatch, MatchDigest, Delivery, ImportFailure, …
│   ├── controllers/discourse_community_links/
│   │   ├── partner/                            # site details, handshake, deliveries, bridges, rotate, uploads (signed)
│   │   ├── admin/                              # links, hosts, activity, matches
│   │   └── …                                   # bridges (bridge managers), matches (members)
│   ├── services/discourse_community_links/     # links/, bridges/, matches/, hosts/ — one Service::Base class per action
│   ├── serializers/discourse_community_links/
│   └── jobs/
│       ├── regular/discourse_community_links/  # confirm handshake, send outbox, apply delivery, backfill, import upload,
│       │                                       # build match digests, reassign posts
│       └── scheduled/discourse_community_links/ # refresh partner details (daily), expire/prune, retry sweep
├── lib/discourse_community_links/
│   ├── engine.rb
│   ├── partner_http.rb                         # the only outbound client (host gate, address policy, pinning, redirects)
│   ├── address_policy.rb                       # never-allowed / private / public classification
│   ├── handshake.rb, request_signer.rb, request_verifier.rb, secret_box.rb
│   ├── coverage.rb                             # which categories a bridge covers; move rules
│   ├── outbound/                               # event capture, eligibility, payload builder
│   ├── inbound/                                # envelope validation, content policy, appliers per event type
│   ├── identity/                               # partner identity factory, username rules, matcher
│   ├── moderation/                             # partner-moderators group, flag sync
│   ├── media/                                  # upload importer, upload serving guard
│   └── guardian_extension.rb
├── admin/assets/javascripts/                   # admin routes, link list/detail/activity, invite & accept forms
├── assets/
│   ├── javascripts/discourse/                  # category bridge settings, post badge, profile-card label, topic notice,
│   │                                           # match prompt in preferences, initializers
│   └── stylesheets/common/
├── spec/                                       # models, services, jobs, lib, requests/{partner,inbound,admin}, integration, system
└── test/javascripts/                           # QUnit component and acceptance tests
```

**Structure Decision**: One bundled plugin following the layout of existing bundled plugins (`plugins/discourse-captcha`, `plugins/discourse-workflows`): Rails code in `app/` and `lib/discourse_community_links/`, admin UI in `admin/assets/javascripts`, member-facing UI in `assets/javascripts/discourse`, tests in `spec/` and `test/javascripts`. The only change outside the plugin is one default in `config/global_settings.yml`. Core classes are used through their public interfaces and plugin API (`on`, `add_to_serializer`, `register_modifier`, `add_admin_route`, `add_report`, `register_problem_check`); none are patched.

## Design overview by user story

| Story | Main pieces | Requirements |
|---|---|---|
| US1 Link | `Links::Invite`, `Links::Accept`, `Handshake`, `ConfirmHandshake` job, `SecretBox`, admin UI | FR-001 – FR-011 |
| (all) Safe reach | `PartnerHttp`, `AddressPolicy`, `AcceptedHost`, operator switch | FR-012 – FR-019, FR-060 |
| US2 Bridge | `Bridges::Propose/Accept/Pause/Resume/Remove`, `Coverage`, offered categories, backfill job | FR-020 – FR-028 |
| US3 Conversation | outbox capture → send job; inbound verify → store → ordered apply; `InboundContentPolicy` | FR-029 – FR-047 |
| US4 Attachments | upload importer, upload serving guard | FR-036, FR-059 – FR-062 |
| US5 Identity | partner identity factory, username rule, match digests, match prompt | FR-048 – FR-052 |
| US6 Moderation | partner-moderators group, status/flag sync | FR-053 – FR-058 |
| US7 Pause/unlink/rotate | `Links::Remove`, `Links::RotateSecret`, pause hold, "shared until" notice | FR-063 – FR-066 |
| US8 Oversight | activity page, staff action log entries, reports, settings | FR-067 – FR-072 |

Suggested build order for `/speckit-tasks`: foundation (plugin skeleton, settings, tables, `SecretBox`, `PartnerHttp` + `AddressPolicy`, signing) → US1 → US2 → US3 → then US4–US7 in priority order → US8. `PartnerHttp` and inbound acceptance rules are built with their refusal tables first, since SC-004 – SC-007 and SC-009 are stated as "zero"/"100%".

## Risks and follow-ups

- **Unsigned-off spec departures** — see the caveat above; flagged for the PM, eng lead and hosting reviewer.
- **Two implementation checks with fallbacks** — per-rule skipping in post creation (research R9) and email-less users (R10).
- **Match digests scale with users × links** (R11) — acceptable at the default cap of 10 links; revisit if the cap is raised.
- **Bridge managers can share restricted categories** — kept from the PRD with confirmation, admin notice and logging (spec "Decision kept…").
- **Two-site end-to-end coverage in CI** relies on the in-process harness (R17); the real two-server run stays manual ([quickstart.md](./quickstart.md)).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
