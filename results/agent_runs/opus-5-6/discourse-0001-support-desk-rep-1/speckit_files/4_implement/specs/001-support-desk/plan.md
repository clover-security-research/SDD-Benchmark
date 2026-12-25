# Implementation Plan: Support Desk

**Branch**: `001-support-desk` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-support-desk/spec.md`

## Summary

Turn a group inbox into a help desk: numbered tickets, status, priority, assignee and SLA; agents working in Discourse or by email; internal notes; macros; linked-file retrieval; and a customer portal that needs no forum account.

The feature is a bundled plugin, `plugins/support-desk`, off by default. A ticket is a record attached to an ordinary group message, so existing features keep working. Five decisions shape the design:

1. **Internal notes are not posts.** They have their own table, so core emails, search, counters, the portal and transcripts cannot include them by accident ([R2](research.md)).
2. **The desk handles its own incoming mail** through a new hook in the email receiver. Core's paths add matched senders and CC'd people to the conversation, which the spec forbids (R3–R6).
3. **The plugin sends all customer email**, one message per person, checking access at the moment of sending (R9).
4. **The portal has its own sessions, server-rendered pages and no shared caching** (R10–R12).
5. **Every change goes through one service**, used by the web, email, API, macros and SLA rules, so permission checks are the same on every path.

## Technical Context

**Language/Version**: Ruby and Rails, and JavaScript (Ember/Glimmer `.gjs`), at the versions this repository locks. Portal pages are ERB with one small script.

**Primary Dependencies**: Existing: `Service::Base`, Guardian, `Email::Receiver`, `Email::Sender`, `FinalDestination`, `UploadCreator`, Sidekiq and mini_scheduler, MessageBus, JSON:API Kit (use only), ui-kit, FormKit. Optional at runtime: `discourse-assign`, `discourse-workflows`. **New**: `prawn` gem, and Noto Sans and CJK fallback font files.

**Storage**: PostgreSQL, 20 new `support_desk_*` tables ([data-model.md](data-model.md)); existing upload stores; Redis for rate limits and locks only.

**Testing**: RSpec (models, services, requests, jobs, email fixtures, system), QUnit, `pdf-reader` for transcript text. Core hooks get core specs.

**Target Platform**: Linux server; browsers Discourse supports. Portal reading works without JavaScript.

**Project Type**: Web application plugin in a monorepo, with small core changes.

**Performance Goals**: 95% of portal pages under 300 ms at 5,200 views in 20 minutes; 1,400 solved tickets in an hour; SLA rules evaluated at least every 10 minutes.

**Constraints**: No change to group inboxes when off. No personal portal content in any shared cache. No note content in anything a customer receives. No change to the site-wide whisper or internal-host settings.

**Scale/Scope**: 78 functional requirements, 9 user stories. Several desks per site and tens of thousands of tickets. Portal, about 8 agent screens, 1 public API.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template and sets no rules. The gates below come from `CLAUDE.md` and `CODEOWNERS`, the binding rules in this repository.

| Gate | Before research | After design |
|---|---|---|
| **JSON:API Kit is not changed without its owner's approval** | Must check | **Pass.** The API uses existing features only (R17). If that proves wrong, stop and refer the engineer to `@discourse/dev-xp` |
| Other owned areas (service framework, ACLs, ui-kit, plugin API) | Must check | **Pass.** Used, not changed |
| Business logic in services, thin controllers | Pass | Pass |
| Guardian on every path; `user.guardian` | Pass | Pass; portal access is a separate type |
| TLS verified; every hop validated; `FinalDestination::HTTP` for outbound requests | Must check | **Pass** (R14) |
| State changes by POST, PUT, PATCH or DELETE with CSRF | Pass | Pass |
| ui-kit, FormKit, BEM, sentence case, translatable strings | Pass | Pass |
| Generated migrations, no application code in them | Pass | Pass |
| Core text describes mechanisms, not plugins | Pass | Pass |
| No N+1 queries; indexed lists; batched bulk work | Pass | Pass |

No violations need justification.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── inbound-email.md
│   ├── outbound-email.md
│   ├── portal.md
│   ├── agent-api.md
│   ├── desk-endpoints.md
│   └── extension-points.md
├── checklists/requirements.md
└── tasks.md              # created by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/support-desk/
├── plugin.rb, about.json, package.json, tsconfig.json, README.md
├── config/
│   ├── routes.rb, settings.yml
│   └── locales/{client,server}.en.yml
├── db/migrate/
├── app/
│   ├── controllers/support_desk/
│   │   ├── *_controller.rb            # desk screens
│   │   ├── admin/                     # desk creation and approvals
│   │   ├── api/                       # JSON:API Kit controllers
│   │   └── portal/                    # own base controller; no current_user
│   ├── models/support_desk/
│   ├── resources/support_desk/        # JSON:API Kit resources
│   ├── serializers/support_desk/      # portal/ is separate, explicit fields
│   ├── services/support_desk/
│   │   ├── desk/  ticket/  participant/  held_message/
│   │   ├── note/  macro/  sla_rule/  trusted_host/
│   │   └── portal/  rating/  transcript/
│   ├── mailers/support_desk/
│   ├── jobs/{regular,scheduled}/support_desk/
│   └── views/support_desk/{portal,mailers}/
├── lib/support_desk/
│   ├── engine.rb, guardian_extensions.rb
│   ├── public_conversation.rb         # only source of customer-visible content
│   ├── inbound_email/                 # handler, verification, matching, admission, commands
│   ├── linked_files/                  # address policy, fetcher, provider links
│   ├── transcripts/                   # customer, full, shared layout
│   ├── portal/                        # access, session cookie
│   └── problem_check/
├── lib/discourse_workflows/nodes/support_desk_ticket_event/v1.rb
├── assets/{javascripts/discourse,stylesheets,fonts}/
├── admin/assets/javascripts/discourse/
├── public/javascripts/portal-token.js
├── spec/                              # incl. fixtures/emails, system
└── test/javascripts/

# Core changes
lib/email/receiver.rb                  # two modifiers, one option
app/services/post_alerter.rb           # one modifier
spec/lib/email/receiver_spec.rb, spec/services/post_alerter_spec.rb
Gemfile, Gemfile.lock                  # prawn

# Plugin registration, matching plugins/boards where it appears
.gitignore, .github/labeler.yml, translator.yml, pnpm-workspace.yaml,
pnpm-lock.yaml, tsconfig.json, config/official_plugins.json, db/structure.sql
```

**Structure Decision**: One bundled plugin, laid out like `plugins/boards`, plus the smallest core hooks that let it apply its own email rules. See [extension-points.md](contracts/extension-points.md).

## Security-Critical Design

These controls must each have direct tests before the related story is complete.

| Risk | Control | Requirements |
|---|---|---|
| Notes reach a customer | Separate table; customer content only from `PublicConversation`; separate transcript classes; exact-key specs for portal JSON | FR-033–035, 067, 068 |
| A guessed reference or message ID gives access | Matching and admission are separate; strangers are held and told nothing | FR-015–018 |
| Forged agent email | Strict verification; topmost trusted result only; the claimed account is never the author | FR-012, 021–023 |
| CC used to extract a conversation or send bulk mail | Unverified recipients wait for approval; limits per sender and ticket | FR-027–032 |
| One customer sees another's data | No shared caching; database sessions; access checked per request; 503 when cookies are stripped | FR-057–064 |
| Macros grant powerful groups | Admin approval; eligibility checked on save and on use | FR-038–041 |
| Server directed at internal systems | Per-desk approval; pinned addresses; every hop checked; some ranges never allowed | FR-049–051 |
| Links leak or are used by scanners | Fragment tokens, digests only, confirmation by POST, single use | FR-056, 070, 074 |
| Note or held files fetched by forum users | Extended secure upload check; desk-only endpoints | FR-034, 065 |
| Access through core features (invite, move, make public) | Guardian refuses these on tickets | FR-009, 010 |

## Settings

| Setting | Default | Purpose |
|---|---|---|
| `support_desk_enabled` | false | turns the whole feature on |
| `support_desk_max_participants_per_ticket` | 50 | FR-032 |

Everything else is per desk. When the feature is off, routes return 404, jobs exit, modifiers return their defaults, and data is kept.

## Delivery Order

Each step leaves the feature working and testable. Story numbers refer to the spec.

1. **Foundation**: plugin, core hooks, desks and admin creation, Guardian rules, tickets and numbering, events (Story 9, creation part).
2. **Incoming customer email**: verification, matching, admission, held messages, acknowledgement, outgoing mail and suppression of core copies (Story 1).
3. **Agent workspace**: ticket panel, list, notes, status and SLA clock, full and customer transcripts (Story 2).
4. **Agent email**: commands, note replies (Story 3). **Steps 1–4 are the first releasable version.**
5. **Portal** (Story 4), then **participants** (Story 7), which needs portal access for its emails.
6. **Solving**: solved email, rating, reopen and close (Story 6).
7. **Macros and SLA rules** (Story 5).
8. **Linked files** (Story 8).
9. **Conversion, dashboard, API, workflow node** (rest of Story 9, FR-071, FR-076).

Participant limits, removal checks and access rules ship in step 2, because incoming CCs exist from then on. Until step 5, "added" emails omit the portal link.

## Risks and Open Points

| Item | Effect | Action |
|---|---|---|
| Eight PRD changes in the spec await confirmation | Rework if reversed; several protect data | PM and engineering lead to confirm before step 2 |
| Sites without `email_in_authserv_id` | Agent email is always held | Setup warning; configure Tallis and Fernhill before beta |
| `max_assigned_topics` defaults to 10 | Assignment refused when Assign is on | Shown in desk settings; admin decides |
| `authorized_extensions` lists only images by default | Archives and crash dumps are refused | Shown in desk settings; admin decides |
| WeTransfer and similar pages | Often cannot be retrieved | Agent-only note; provider APIs are later work |
| Prawn cannot shape Arabic or Indic scripts | Poor transcripts for those languages | Placeholder and portal link; revisit after beta |
| Notes are outside core search | Agents cannot search note text | Accepted for v1 |
| Core email code changes later | Hooks could move | Core specs protect each hook |

## Complexity Tracking

No gate violations to justify.
