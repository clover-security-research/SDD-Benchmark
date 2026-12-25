# Implementation Plan: Support Desk

**Branch**: `001-support-desk` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-desk/spec.md`

## Summary

Turn a group inbox into a help desk. Delivered as a new, off-by-default bundled plugin `plugins/discourse-support-desk` (spec Assumptions). The existing group-inbox private message (a `Topic`) remains the underlying record of a ticket; the plugin adds a `Ticket` row per topic with reference number, status, priority, SLA clocks and participants.

Technical approach, in one paragraph: inbound mail keeps flowing through `Email::Receiver#create_group_post`. Core gets **three narrow, no-op-when-unused extension seams** (subject-reference matching and agent attribution, desk-scoped internal-note visibility, desk-scoped SSRF allowance for `FinalDestination`). All desk logic lives in the plugin as `Service::Base` services. The requester portal is a **server-rendered, Ember-free** Rails area with its own hashed-token session (never a forum session), per-user cache keys and `private, no-store` headers. Internal notes are whisper posts made visible to the desk's agent and lead groups through `Guardian#visible_post_types`, and every customer-facing output (portal, emails, PDF) is built from an **allow-list** (`regular` posts only), not by filtering notes out.

## Technical Context

**Language/Version**: Ruby (Rails, version pinned by repo `Gemfile`) for server; JavaScript/Glimmer (`.gjs`) with ui-kit and FormKit for the agent sidebar, composer integration and admin screens; SCSS with BEM.

**Primary Dependencies**: Existing core: `Email::Receiver`, `IncomingEmail`, `GroupSmtp`/`Email::Sender`, `Guardian`, `PostCreator`, `FinalDestination`, `RateLimiter`, `Jobs::Scheduled`, `DiscourseEvent`, `StaffActionLogger`, `GroupHistory`, `UploadCreator`. Plugin deps: `discourse-assign` is **not** required (desk assignee is a ticket column; see research D-9). PDF rendering: see research D-6 (add a pure-Ruby PDF writer gem inside the plugin; `pdf-reader` already in core is read-only and is used only in tests to assert PDF text).

**Storage**: PostgreSQL via plugin migrations (`plugins/discourse-support-desk/db/migrate`), following `.skills/discourse-migration`. New tables in [data-model.md](./data-model.md). Uploaded linked files reuse core `Upload`.

**Testing**: RSpec (`bin/rspec`, plugin specs + system specs with page objects) following `.skills/discourse-writing-rspec-tests`; QUnit (`bin/qunit`) for the sidebar/composer/admin components per `.skills/discourse-writing-js-tests`. Email scenarios use the existing `spec/fixtures/emails` style and `Email::Receiver` end-to-end specs.

**Target Platform**: Linux server, Discourse web app (Rails + Sidekiq); portal is plain HTML/JSON served by Rails.

**Project Type**: Web application, delivered as a bundled plugin (backend + frontend in the plugin) plus three small core seams.

**Performance Goals**: Portal page p95 < 300 ms under 5,200 views / 20 min (~4.3 rps average, bursty) after a 1,400-email solved wave (SC-004). Budget: ≤ 6 indexed queries per portal page, no Ember boot, no forum preload payload.

**Constraints**: Feature off by default; with it off, `Email::Receiver` behaviour must be byte-for-byte unchanged (SC-010). No caches shared between portal users (FR-031). No edits to the JSON:API Kit (see Constitution Check). Display strings translatable, sentence case.

**Scale/Scope**: Per desk: tens of thousands of tickets, hundreds of agents max; 9 user stories, 40 FRs, ~12 tables/models, ~25 services, 1 portal, 1 agent API, 1 admin area.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unfilled template** (placeholders only), so it defines no gates. The binding rules are the repo's `CLAUDE.md`; the plan is checked against them instead:

| Rule | Status | Note |
|---|---|---|
| JSON:API Kit is owned by `@Flink` (CODEOWNERS `/lib/json_api_kit/`, `/app/controllers/json_api_kit/`, `/config/initializers/json_api_kit.rb`, `/config/api_changes/`, related spec paths) | **PASS, with a recorded limitation** | The plan makes **no change** to any Kit path. Inspection shows the Kit's `BaseController` provides *fetching* (`Fetching`, `RequestInput`) and the only in-repo use is the admin `Api::GroupsController`. The agent API (FR-036) therefore uses the Kit only for read resources if a plugin can declare them with the existing API (spike task); **write endpoints (update ticket, apply macro, post note) use ordinary plugin controllers backed by services**. This is a limitation to report to the engineer, who should contact `@discourse/dev-xp` if first-class Kit writes are wanted. See research D-11. |
| Services hold business logic (`Service::Base`) | PASS | Every mutation is a service; controllers only call them. |
| Guardian for authorization | PASS | Desk roles are expressed through Guardian extensions and explicit policies. |
| Security rules (SSRF via `FinalDestination`, XSS, CSRF, rate limits) | PASS | See research D-4, D-5, D-8. |
| Site setting conventions, translations, migrations skills | PASS | Tasks reference each skill. |
| Core comments must not name plugin features | **Constraint on implementation** | Core seams are named by mechanism (`email_receiver_group_target_post`, `visible_post_types` modifier, scoped internal-host allowance). |
| Ui-kit / FormKit / BEM in frontend | PASS | Planned that way. |

**Post-design re-check (after Phase 1)**: unchanged; no violations, so Complexity Tracking is empty. The three core seams are justified in research D-2/D-3/D-5 and are the minimum that keeps all feature logic out of core.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── plan.md              # This file
├── research.md          # Phase 0
├── data-model.md        # Phase 1
├── quickstart.md        # Phase 1
├── contracts/           # Phase 1
│   ├── portal-http.md
│   ├── agent-api.md
│   ├── email-commands.md
│   └── events-and-seams.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
plugins/discourse-support-desk/
├── plugin.rb                         # enabled_site_setting :support_desk_enabled; seams registration
├── config/
│   ├── settings.yml                  # support_desk_enabled (default false, client)
│   ├── routes.rb                     # /support (portal), /support-desk (agent+admin)
│   └── locales/{server,client}.en.yml
├── db/migrate/                       # desks, tickets, participants, macros, rules, events, ...
├── app/
│   ├── models/support_desk/          # desk, ticket, participant, macro, sla_rule, timeline_event, rating, portal_*...
│   ├── services/support_desk/        # ticket/, inbound/, macro/, portal/, participant/, file/, solve/, desk/, sla/
│   ├── controllers/support_desk/     # portal_*, tickets, macros, desks, notes, transcripts, ratings, dashboards
│   ├── serializers/support_desk/
│   ├── jobs/{regular,scheduled}/     # fetch_linked_file, send_solved_email, sla_tick, auto_close, ...
│   ├── mailers/support_desk/         # acknowledgement, added, solved, portal link
│   └── views/support_desk/           # server-rendered portal templates (ERB) + email templates
├── lib/support_desk/
│   ├── inbound/                      # reference matcher, command parser, eligibility, participant extractor
│   ├── guardian_extension.rb         # desk roles, visible_post_types for notes
│   ├── transcript/{renderer,pdf_writer}.rb   # one renderer, two audiences
│   ├── file_fetcher.rb               # trusted hosts + approved private hosts
│   └── workflows/                    # events exposed to discourse-workflows (FR-039)
├── assets/javascripts/discourse/     # sidebar, composer note/macro, admin desk screens, dashboards
├── assets/stylesheets/support-desk/  # BEM; portal.scss compiled as a standalone, forum-free stylesheet
└── spec/ + test/javascripts/         # RSpec, system specs, QUnit

lib/email/receiver.rb                 # core seam 1 (+ spec/lib/email/receiver_spec.rb additions)
lib/guardian/post_guardian.rb         # core seam 2: visible_post_types modifier
lib/final_destination/ssrf_detector.rb, lib/final_destination.rb   # core seam 3
```

**Structure Decision**: One bundled plugin (matches the spec's assumption and repo precedent: `discourse-solved`, `discourse-assign`) plus three minimal core seams. No new top-level directories. The portal deliberately does not use the Ember app.

## Complexity Tracking

No constitution violations. Noted risks (not violations): internal-note visibility touches the cross-cutting whisper path (research D-3); Kit cannot express writes (D-11).
