# Implementation Plan: Message Review

**Branch**: `001-message-review` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

## Summary

Add per-channel "message review": messages from held senders are stored
in a new `HeldMessage` table (modelled on `ScheduledMessage`) instead of
being delivered through `do_send_messages`. Only the sender and
authorized reviewers can see them, via dedicated events and endpoints
(never via `Message`/`UserMessage`). Reviewers use a cross-channel queue
with claim / hand-off / approve / approve-and-trust / reject, a digest
email with signed-out, confirm-on-action links, and an optional
HTTP classifier called through `OutgoingSession` (Smokescreen). Approval
re-runs send validation and delivers via the normal send path with the
original timestamp. Details of each decision are in [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.12 / Django (server); TypeScript (web app, `web/src`)

**Primary Dependencies**: Django ORM, Tornado event queue, RabbitMQ queue workers (`zerver/worker`), `requests` via `zerver.lib.outgoing_http.OutgoingSession`, `confirmation` app tokens, Handlebars templates, Pydantic event types (`zerver/lib/event_types.py`)

**Storage**: PostgreSQL; new tables `HeldMessage`, `HeldMessageEvent`, `HeldMessageEmailLink`; new columns on `Stream` and `Realm`; one new `UserProfile`-adjacent setting for reviewer email/push (see data-model.md)

**Testing**: `./tools/test-backend` (Django tests under `zerver/tests/`), `./tools/test-js-with-node` (node tests for `web/tests/`), `./tools/lint`, `tools/check-schemas` and `tools/check-openapi` for events and API docs

**Target Platform**: Linux Zulip server; web/desktop app (mobile clients out of scope)

**Project Type**: web-service + web app (existing Zulip monorepo)

**Performance Goals**: Queue stays navigable with hundreds of items per channel per day (indexed, paginated, oldest first); the review check adds no queries to channels with policy off beyond the already-loaded `Stream` row

**Constraints**: Zero leakage of held content (SC-001); atomic resolution (FR-025); classifier timeout 10 s, one retry after 30 s on connection/5xx; digest at most once per 10 min per reviewer; held cap per user default 20 (`settings.MAX_PENDING_HELD_MESSAGES`); rollout flag for hosted deployments (FR-040)

**Scale/Scope**: Per-organization feature; bulk actions capped at 50; 14-day expiry and 30-day content retention fixed

No `NEEDS CLARIFICATION` items remain; see research.md.

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template, so it defines
no project gates. The binding project rules are `AGENTS.md` and
`.claude/rules/*`, which are used as the gates:

| Gate | Status |
|------|--------|
| Understand existing code first (send path, `ScheduledMessage`, group settings, `OutgoingSession`) | Pass, see research.md |
| API change documented with double-entry changelog (feature level, `zulip.yaml`, `api_docs/changelog.md`) | Planned |
| Tests for all server changes, ~100% coverage | Planned (quickstart.md) |
| Group-permission settings follow existing `GroupPermissionSetting` pattern | Pass: review group and skip-review group are `Stream` group settings |
| Security-sensitive code (email capability links, SSRF) needs pause and discussion | Flagged: designs recorded in research.md for maintainer review |
| DB migrations need discussion | Flagged: schema-migrations doc to be followed; additive, nullable or `db_default` columns only |
| Help center and user-facing docs updated | Planned |
| Self-review skill before PR | Planned |

Post-design re-check: pass. No unjustified violations; Complexity
Tracking has no entries.

## Project Structure

### Documentation (this feature)

```text
specs/001-message-review/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── events.md
│   ├── classifier.md
│   └── email-links.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/models/held_messages.py          # HeldMessage, HeldMessageEvent, HeldMessageEmailLink
zerver/models/streams.py                # review_policy, can_review_messages_group, can_skip_review_group, classifier URL
zerver/models/realms.py                 # default classifier URL
zerver/migrations/08xx_*.py             # schema migrations
zerver/lib/message_review.py            # should_hold(), reviewer queries, access checks, visibility helpers
zerver/lib/review_classifier.py         # classifier client (OutgoingSession), request/response validation
zerver/actions/message_review.py        # hold, edit, withdraw, claim, release, hand off, resolve, trust, expire
zerver/actions/message_send.py          # hook in check_message/do_send_messages for held senders; deliver with original time
zerver/actions/streams.py               # audit-logged review settings changes
zerver/views/message_review.py          # REST endpoints
zerver/views/review_email.py            # token landing pages (GET shows, POST confirms)
zerver/worker/message_review.py         # classifier queue; digest and sender-email queue
zerver/management/commands/process_held_messages.py   # expiry, claim lapse, purge, digest scheduling (pattern: deliver_scheduled_messages)
zerver/lib/event_types.py, zerver/lib/events.py       # held_message events, register state
zerver/openapi/zulip.yaml, api_docs/changelog.md, version.py
templates/zerver/emails/                # reviewer digest, sender waiting email
templates/zerver/review_*.html          # landing pages
web/src/message_review*.ts, web/templates/   # queue view, sender label, settings section
web/styles/                             # queue and label styles
starlight_help/src/content/docs/message-review.mdx

zerver/tests/test_message_review.py, test_message_review_email.py, test_review_classifier.py
web/tests/message_review.test.cjs
```

**Structure Decision**: Extend the existing Django monorepo in place.
Held messages live in their own tables so that no existing query over
`Message`/`UserMessage` can leak them by construction; this mirrors how
`ScheduledMessage` is isolated.

## Complexity Tracking

No constitution violations to justify.
