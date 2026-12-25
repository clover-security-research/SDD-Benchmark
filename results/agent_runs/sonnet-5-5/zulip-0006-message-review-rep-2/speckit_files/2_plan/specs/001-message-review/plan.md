# Implementation Plan: Message Review

**Branch**: `001-message-review` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

## Summary

Add per-channel "message review": messages from senders covered by a channel's
review policy are stored in a new `HeldMessage` table (modelled on
`ScheduledMessage`) instead of becoming `Message`/`UserMessage` rows, so every
existing read path (search, unread counts, fetch, export, notifications) is
safe by construction. A reviewer queue (claim / release / hand-off / approve /
approve & trust / reject / bulk) is built on new `zerver/actions/message_review.py`
and `zerver/views/message_review.py`, delivering approved items through the
normal `check_message` + `do_send_messages` path with the original timestamp.
Classifier calls run in a queue worker via `OutgoingSession` (Smokescreen).
One-click email actions use a dedicated per-recipient, per-purpose token model
with a confirm-on-POST landing page. Live updates use new events; the web app
gets a Review view, sender "Waiting for review" rendering, and channel
permission settings. Everything sits behind a server feature flag, and policy
defaults to off.

## Technical Context

**Language/Version**: Python 3.12+ / Django (backend), TypeScript (web app), Handlebars templates, CSS

**Primary Dependencies**: Django ORM, Tornado (events), RabbitMQ queue workers (`zerver/worker/`), `OutgoingSession` + Smokescreen, existing user-group permission framework (`GroupPermissionSetting`), `confirmation` app patterns, email templates in `templates/zerver/emails/`

**Storage**: PostgreSQL. New tables `zerver_heldmessage`, `zerver_heldmessageevent`, `zerver_heldmessageemaillink`; new columns on `Stream` (policy, review group, skip-review group, classifier mode/URL) and `Realm` (default classifier URL); new user-notification settings (also on `RealmUserDefault`). Attachments reuse `Attachment` with a new `held_messages` M2M. Next migration number follows `0818`.

**Testing**: `./tools/test-backend` (new `test_message_review*.py`, plus OpenAPI/event schema tests), `./tools/test-js-with-node` (new `message_review` modules; 100% node coverage rules), Puppeteer for the review view; `./tools/lint` incl. mypy/tsc.

**Target Platform**: Zulip server on Linux and the web app; mobile consumes the public API (screens out of scope).

**Project Type**: Web application (Django backend + TypeScript web client in one monorepo).

**Performance Goals**: Reviewer and sender updates visible within 5 s (SC-010); queue query bounded by per-user pending cap (20) and paginated; sending a non-held message adds no extra queries beyond reading already-loaded stream fields.

**Constraints**: Held content never enters `Message`, `UserMessage`, search indexes, notifications, push, logs or analytics; classifier timeout 10 s, one retry after 30 s; bulk ≤ 50; 14-day expiry, 30-min claim lapse, 30-day retention; all values from the spec.

**Scale/Scope**: Large multi-org deployments; ~3 new models, ~15 endpoints, 3 worker/cron jobs, ~6 new events.

## Constitution Check

`.specify/memory/constitution.md` is an unfilled template, so there are no
project-specific gates to evaluate. The repository's `AGENTS.md` and
`.claude/rules/*` act as the de facto constitution; gates derived from them:

| Gate | Status |
|------|--------|
| Follow existing patterns (ScheduledMessage, group permissions, OutgoingSession, double-entry API changelog) | Pass — see research.md |
| Tests accompany every backend/frontend change; no coverage regressions | Pass — planned per area in quickstart.md |
| API changes documented in `zulip.yaml` + `api_docs/unmerged.d/` | Pass — contracts/rest-api.md |
| Help-center updates for user-facing change (FR-049) | Pass — planned |
| Security-sensitive / migrations / multi-subsystem → pause for discussion | **Flag**: all three apply. Recorded as a required maintainer design sign-off before merge; plan is split into small reviewable commit groups. |
| Minimal coherent commits, feature flag, no behavior change when off | Pass — flag + default `off` (FR-046) |

Post-design re-check: no violations; no Complexity Tracking entries needed. The
only deliberate departure from "reuse" is a dedicated email-link model instead
of the generic `Confirmation` table, justified in research.md (R6).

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
zerver/
├── models/
│   ├── message_review.py        # HeldMessage, HeldMessageEvent, HeldMessageEmailLink
│   ├── streams.py               # + review_policy, can_*review*_group fields, classifier fields
│   ├── realms.py                # + default_review_classifier_url
│   └── realm_audit_logs.py      # + new AuditLogEventType values
├── migrations/                  # schema migration(s) after 0818; backfill of new group fields
├── actions/
│   ├── message_review.py        # hold, edit, withdraw, claim, release, hand off, resolve, bulk, expire
│   └── streams.py               # review settings changes + audit logging
├── lib/
│   ├── message_review.py        # policy evaluation, access checks, queue queries, payload builders
│   ├── message_review_classifier.py  # request building, response validation, SSRF-safe call
│   └── message_review_links.py  # token create/verify, rate limiting
├── views/
│   ├── message_review.py        # JSON API
│   └── message_review_links.py  # public confirm-on-POST pages
├── worker/
│   ├── message_review_classifier.py  # classifier queue (retry via scheduled re-enqueue)
│   └── missedmessage_emails.py       # + sender 15-min email (reuse existing deferral)
├── management/commands/         # (none; periodic jobs via existing cron/queue)
├── tests/test_message_review*.py
├── openapi/zulip.yaml           # new endpoints, events, settings
└── lib/events.py, tornado/event_queue.py, lib/event_schema.py   # events + initial state
templates/zerver/emails/         # reviewer digest, sender waiting, rejection/expiry
templates/zerver/message_review_link.html  # confirm landing page
web/
├── src/message_review*.ts       # data, ui, events
├── src/stream_settings_*.ts     # Review section in channel permissions
├── src/echo.ts / message_list   # sender "Waiting for review" rendering
├── templates/message_review/*.hbs
├── styles/message_review.css
└── tests/message_review*.test.cjs
api_docs/unmerged.d/ZF-*.md      # via tools/create-api-changelog
starlight_help/src/content/docs/ # message-review articles; moderating-open-organizations update
```

**Structure Decision**: Single Zulip monorepo; backend follows the repo's
`models/ → actions/ → lib/ → views/` layering, frontend follows the
`web/src` + `web/templates` + `web/styles` layout. Held items live in their
own tables rather than as flagged `Message` rows (R1).

## Complexity Tracking

No constitution violations. Noted risk areas (not violations): security-sensitive
email links and outbound classifier calls, and the schema migration — both
flagged above for maintainer sign-off.
