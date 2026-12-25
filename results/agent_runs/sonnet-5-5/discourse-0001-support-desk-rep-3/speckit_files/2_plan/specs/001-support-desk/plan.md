# Implementation Plan: Support Desk

**Branch**: `001-support-desk` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-desk/spec.md`

## Summary

Ship Support Desk as a new bundled, off-by-default plugin, `plugins/discourse-support-desk`, enabled by the `support_desk_enabled` site setting. A ticket is a thin record (`support_desk_tickets`) attached 1:1 to the existing group-inbox topic, so search, assignment, bookmarks and moderation keep working (FR-007). Everything the feature adds is reached through narrow seams in the existing email pipeline, with no behaviour change when disabled (FR-008).

Main technical decisions (details in [research.md](./research.md)):

- **Security-first email routing.** Ticket matching, the agent-identity check, command parsing and participant addition live in one `SupportDesk::InboundRouter`. The subject-reference route only runs after the sender is confirmed to be on the ticket. Agent identity is accepted only if the site's existing group-inbox sender verification passes (`Email::Receiver` auth-results handling).
- **Internal notes are not posts.** They live in their own table. No existing post-based pipeline (email, topic JSON, search, notifications, portal) can emit one, so leaks fail closed. The agent ticket view merges them into the timeline. The site-wide whisper audience is untouched (US4-5).
- **Portal is a separate, cookie-isolated surface.** Controllers never resolve `current_user` and never read the forum auth cookie. They use their own hashed-token session cookie, send `Cache-Control: private, no-store` and `X-Robots-Tag: noindex`, and are excluded from the anonymous page cache. SC-004 is met with per-person indexed queries and no shared page cache (FR-041).
- **One macro executor** (`SupportDesk::Macro::Apply` service) is called by the ticket view, the `#macro` email command, the API and the SLA job, so SC-009 holds by construction. Group-add is checked against the desk's grantable list at save and at apply time.
- **Linked files via `FinalDestination::HTTP` plus a scoped internal-host allowance.** Redirect hops are validated individually. Per-host exemption for approved on-prem hosts needs a small, thread-scoped extension to `FinalDestination::SSRFDetector`. It is a core change but does not touch the JSON:API Kit.
- **Transcripts as PDF** from one renderer with an `audience:` filter (`:customer` = public only, `:agent` = public + notes). This needs a new pure-Ruby PDF dependency (Prawn), declared in the plugin only.
- **Programmatic interface.** The JSON:API Kit currently serves read-only `index`/`show` (`JsonApiKit::BaseController`, `JsonApiKit::Resource`). Tickets read endpoints may use it. Update, note and macro-apply need writes, which the Kit does not provide. They are implemented as ordinary plugin controllers behind API-key scopes. The Kit is **not** modified. See "Kit boundary" below.

## Technical Context

**Language/Version**: Ruby (repo's Rails app) for server; JavaScript/Glimmer (`.gjs`) for the agent UI; the portal is server-rendered ERB with minimal progressive-enhancement JS, so it carries no forum bundle (FR-036)

**Primary Dependencies**: Rails, existing `Email::Receiver`, `Email::Sender`, `Group`/`GroupHistory`, `FinalDestination::HTTP`/`SSRFDetector`, `Jobs::Scheduled`/`Jobs::Base`, `Service::Base`, `DiscourseEvent`, `StaffActionLogger`, plugin `add_api_key_scope`; new gem `prawn` (plugin-local) for PDF; FormKit + ui-kit for agent/admin UI

**Storage**: PostgreSQL via plugin migrations (`plugins/discourse-support-desk/db/migrate`); uploads for linked files via existing `UploadCreator`; Redis for portal rate limits (`RateLimiter`)

**Testing**: RSpec (model, service, job, request, integration with `Email::Receiver` fixtures, system specs for the ticket view); QUnit for the front end; `bin/rspec`, `bin/qunit`, `bin/lint`

**Target Platform**: Linux server (standard Discourse deployment, Sidekiq for jobs)

**Project Type**: web application, a Discourse bundled plugin (server + Ember front end + separate server-rendered portal)

**Performance Goals**: portal p95 < 300 ms during ~5,200 views / 20 min (SC-004); SLA evaluation every ≤ 10 min (FR-026); 140 MB file linked-file fetch ≤ 5 min (SC-010)

**Constraints**: no cross-customer data sharing in any cache (FR-041); sign-in responses indistinguishable in content and timing (FR-035, SC-007); notes never in any customer output (SC-005); no change when disabled (SC-012); no edits to `lib/json_api_kit` and its other CODEOWNERS paths

**Scale/Scope**: ~6,000 conversations per month per desk, 14 agents, burst traffic per SC-004

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders only), so it sets no enforceable principles. The gates below are taken from the project's binding rules in `CLAUDE.md` and the spec's own security decisions. No constitution was invented.

| Gate | Source | Status |
|------|--------|--------|
| Do not change the JSON:API Kit without owner approval (`CODEOWNERS`, `@Flink`) | CLAUDE.md | PASS: plan only uses the existing read API; write endpoints are plain controllers. Gap reported below. |
| Business logic in `Service::Base` services, not controllers | CLAUDE.md | PASS: ticket/macro/portal/solve operations are services |
| Guardian-based authorization, `user.guardian` shorthand | CLAUDE.md | PASS: desk role checks in a Guardian extension |
| TLS and SSRF rules: `FinalDestination::HTTP`, validate each redirect hop | CLAUDE.md | PASS (FR-031 design) |
| 204/200/201 response conventions | CLAUDE.md | PASS: see contracts |
| Core must not name plugin features or libraries in comments/docs | CLAUDE.md | PASS: the SSRF extension is described by mechanism ("scoped allowed hosts") |
| Skills: service-authoring, migration, rspec/js tests, ui-kit, FormKit, BEM, translatable sentence-case strings | CLAUDE.md | PASS: tasks must load them |
| Use pnpm/bundle/bin helpers; lint once at the end | CLAUDE.md | PASS |
| Off by default; no behaviour change when disabled | FR-008 | PASS: `enabled_site_setting`; every patch no-ops when off |

**Post-design re-check**: PASS. The data model, the contracts and the Kit boundary introduce no violations. One open item is recorded in Complexity Tracking.

### Kit boundary (action for the engineer)

The Kit exposes only `index`/`show` fetching. FR-049 requires update, note and macro-apply. These are built as standard plugin controllers, which keeps the Kit untouched. If the team prefers these to be Kit-native, that is a framework change needing `@Flink`'s approval. Ask the engineer to contact `@discourse/dev-xp`. The plan does not depend on that outcome.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── portal-http.md
│   ├── agent-api.md
│   └── email-commands.md
├── checklists/
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/discourse-support-desk/
├── plugin.rb                     # enabled_site_setting, patches, events, API scopes
├── config/
│   ├── settings.yml              # support_desk_enabled (default false), limits
│   ├── routes.rb                 # /support (portal), /support-desk (agent + API)
│   └── locales/{server,client}.en.yml
├── db/migrate/                   # desks, tickets, participants, notes, macros, rules, tokens, ...
├── app/
│   ├── models/support_desk/      # Desk, Ticket, Participant, InternalNote, Macro, SlaRule, ...
│   ├── services/support_desk/    # CreateDesk, Ticket::{Create,Update,Solve,Reopen}, Macro::Apply, Portal::*, ...
│   ├── controllers/support_desk/ # agent + admin controllers, API controllers
│   ├── controllers/support_desk/portal/   # isolated portal controllers
│   ├── views/support_desk/portal/         # server-rendered portal pages
│   ├── serializers/support_desk/
│   ├── jobs/{regular,scheduled}/ # fetch_linked_file, evaluate_sla_rules, auto_close_solved, send_solved_email, ...
│   └── mailers/support_desk/     # acknowledgement, added, solved, sign-in link
├── lib/support_desk/
│   ├── inbound_router.rb         # ticket matching, sender trust, commands
│   ├── command_parser.rb
│   ├── email_receiver_extension.rb
│   ├── guardian_extension.rb
│   ├── transcript/{renderer,pdf}.rb
│   ├── linked_files/{fetcher,url_validator}.rb
│   └── reference.rb              # [PREFIX-n] build/match
├── assets/javascripts/discourse/ # ticket view, sidebar, macro/desk admin, dashboards (.gjs)
├── assets/stylesheets/           # BEM
├── spec/                         # models, services, jobs, requests, integration, system, fabricators
└── test/javascripts/             # QUnit

lib/final_destination/ssrf_detector.rb   # small core change: thread-scoped allowed hosts
spec/lib/final_destination/              # tests for that change
```

**Structure Decision**: a single new bundled plugin, following `plugins/discourse-solved` and `plugins/discourse-assign`, plus one narrow core change (scoped SSRF allowance). Core email, group and topic code is patched only through `reloadable_patch` extensions guarded by the enabled setting.

## Complexity Tracking

| Item | Why needed | Simpler alternative rejected because |
|------|------------|--------------------------------------|
| Core edit to `FinalDestination::SSRFDetector` | FR-030 needs an exemption for one exact host, for desk downloads only | The existing global `allowed_internal_hosts` site setting would exempt the host for every feature (violates FR-030); `with_url_policy` can only narrow, not widen |
| New gem (Prawn) | No PDF writer exists in the repo (only `pdf-reader`) | Headless-browser rendering is heavy and adds a runtime service; HTML attachment contradicts the "PDF only" decision |
| Separate notes table instead of whisper posts | Fails closed against every post-based leak path | Whispers are visible to all site whisperers and flow through many pipelines; filtering each is error-prone |
| Plain controllers for writes beside the Kit | Kit has no write support; it cannot be changed without owner approval | Waiting on a Kit change would block FR-049; the plan does not need it |
