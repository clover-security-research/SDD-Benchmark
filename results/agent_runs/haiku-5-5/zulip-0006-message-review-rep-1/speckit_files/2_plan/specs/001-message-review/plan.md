# Implementation Plan: Message Review

**Branch**: `001-message-review` (spec directory name; no git branch was created by this step) | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

**Note**: Filled in by the `/speckit-plan` workflow. Phase 0 output: [research.md](./research.md). Phase 1 output: [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md).

## Summary

Channel administrators can turn on a review policy for a channel. A message that matches the policy is stored as a **held message** instead of being delivered. Only the sender and the channel's reviewers can see it. Reviewers approve, reject, claim, hand off or "approve & trust" held messages from a shared Review queue, from the web or mobile app, or from one-click email links. An optional classifier service can resolve clear cases.

The technical approach is to keep held content **out of the `Message`/`UserMessage` tables entirely until approval**. A new `HeldMessage` model, with an append-only `HeldMessageHistoryEntry` table, stores the content, and approval re-enters the normal send pipeline (`check_message` → `do_send_messages`) to create the ordinary `Message`. This is the central decision in this plan, see Research R1. Zulip serves public-channel history to non-subscribers from the `Message` table, so a held `Message` row with filtered `UserMessage` rows would leak. Keeping held content in a separate table makes that leak impossible by construction, rather than dependent on every read path filtering correctly.

## Technical Context

**Language/Version**: Python 3 (the version pinned by the repository's `pyproject.toml`/`tools/`), TypeScript for the web app (`web/src/`), and Handlebars templates.

**Primary Dependencies**: Django ORM and migrations (`zerver/migrations/`), Tornado event system (`zerver/tornado/`, `send_event_on_commit`), the queue framework (`zerver/worker/`, `zerver/lib/queue.py`), Markdown rendering (`zerver/lib/markdown/`), `OutgoingSession` (`zerver/lib/outgoing_http.py`, routed through the Smokescreen proxy) for classifier calls, the existing email stack (`zerver/lib/send_email.py`, `zerver/lib/email_notifications.py`, `zerver/lib/digest.py`) and push stack (`zerver/lib/push_notifications.py`). Frontend: the existing web app (`web/src/`), no new framework.

**Storage**: PostgreSQL via Django models. New tables: `HeldMessage`, `HeldMessageHistoryEntry`, and a per-user review-notification state table. New `Stream` columns for the review policy and the review and skip-review groups. The migration number follows the latest existing one (`0818_...`).

**Testing**: Backend: `./tools/test-backend zerver.tests.test_message_review` plus touched modules (`test_message_send`, `test_message_edit`, `test_channel_permissions`, `test_user_groups`, `test_message_fetch`, `test_digest`, `test_email_notifications`, `test_push_notifications`, `test_outgoing_http`, `test_events`, `test_realm_audit`, `analytics` tests). Frontend: `./tools/test-js-with-node`. UI: the visual-test skill and `.claude/rules/ui-testing.md`. Lint: `./tools/lint`, which includes mypy.

**Target Platform**: Zulip server (Linux, Django and Tornado), web app in modern browsers, and the Zulip mobile app (a separate repository, `zulip-flutter`, not part of this checkout; see Scope note below).

**Project Type**: Web application (server plus web frontend). The mobile client is out of this repository.

**Performance Goals**: Holding a message must add no more than one indexed insert and one event to the send path. Review queue load must be indexed by channel and state. Classifier calls are bounded at 10 s, with one retry after 30 s. Digest and notification batching is at most one email per user per 10 minutes.

**Constraints**:
- No held content may reach any surface that reads `Message`, `UserMessage`, search, recent conversations, unread counts, or public-channel history (SC-002, SC-003). Enforced by storage separation, not by filtering.
- Review must not allow a message the sender could not otherwise post (FR-010).
- Email action links are bearer secrets (FR-043, FR-044). Only a hash of the token is stored.
- Classifier requests go only through `OutgoingSession` (Smokescreen), never plain `requests`.
- Feature is off by default (FR-048) and rolled out behind a control (FR-053). Self-hosted servers get it with no settings.
- No new permission role (spec Assumptions).

**Scale/Scope**: Per channel, at most a few hundred pending items. Per sender, at most 20 pending items (FR-017). Items expire after 14 days (FR-031). Rejected content is purged after 30 days (FR-030). Bulk action limit is 50 (FR-024).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders such as `[PRINCIPLE_1_NAME]`). It defines no ratified principles, so there are no constitution gates to evaluate. The applicable gates come from the repository's `AGENTS.md`, which are evaluated here:

| Gate (source) | Status | Notes |
|---|---|---|
| Understand existing code and docs before coding (AGENTS.md "Understand before coding") | PASS | Research R1 to R9 cite the existing code paths and `docs/subsystems/sending-messages.md`, `notifications.md`, `email.md`, `events-system.md`, `markdown.md`, `realms.md`. |
| Security-sensitive changes should be paused for discussion (AGENTS.md "When to Pause and Discuss") | FLAGGED, decided | The classifier (SSRF surface), email action links (bearer secrets that expose content), and mention notifications (existence leak) are security-sensitive. Decisions are recorded in research R6 to R8 and in Complexity Tracking. Per the user's instruction that nobody is available, they are decided here and listed for security review before beta. |
| Database migrations need a plan (AGENTS.md; `docs/subsystems/schema-migrations.md`) | PASS | New tables and nullable/defaulted columns only. Migration plan in data-model.md. Must follow the schema-migration docs before the commit. |
| API changes need changelog and OpenAPI (AGENTS.md; `.claude/rules/api-changelog.md`) | PASS | Planned: `zerver/openapi/zulip.yaml` plus `api_docs/unmerged.d/ZF-XXXXXX.md` via `tools/create-api-changelog`. See contracts/. |
| Frontend changes need help center docs and visual tests (AGENTS.md) | PASS | Planned in the Phase 5 and 6 tasks. |
| Each commit independently passing; prep refactors in separate commits (AGENTS.md "Commit Discipline") | PASS | Planned commit sequence is in the Structure Decision section. |
| Pause when behavior changes in several subsystems at once | FLAGGED, decided | This feature touches send, edit, narrow/fetch, notifications, email, push, digest, analytics, audit, and web UI. It is one feature with a phased rollout behind a flag. The phasing keeps each phase shippable. |
| Performance implications are clear (AGENTS.md) | PASS | Holding adds one insert on the held path only. Unheld messages take no extra query. Measured in the Phase 1 spike. |

**Initial gate result**: PASS, with the flagged security items decided and listed for review before beta.

**Post-design re-check** (after Phase 1 artifacts): PASS. The design keeps all new read paths on the new tables, so existing read paths are untouched, which satisfies "existing messages and existing channels MUST NOT change behaviour" (FR-048).

## Project Structure

### Documentation (this feature)

```text
specs/001-message-review/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── review-api.md        # REST endpoints for settings, queue, actions
│   ├── review-events.md     # Real-time events to clients
│   └── one-click-email.md   # Unauthenticated email action page
├── checklists/
│   └── requirements.md  # Spec quality checklist (existing)
└── tasks.md             # Phase 2 output (/speckit-tasks; NOT created here)
```

### Source Code (repository root)

Concrete paths, based on the existing layout (see `docs/subsystems/directory-structure.md`):

```text
zerver/
├── models/
│   ├── held_messages.py          NEW: HeldMessage, HeldMessageHistoryEntry, HeldMessageState
│   └── streams.py                MODIFIED: review_policy, review_group, skip_review_group
├── migrations/
│   └── 0819_message_review.py    NEW (schema only; see data-model.md migration plan)
├── actions/
│   ├── message_review.py         NEW: hold, edit, withdraw, claim, release, hand-off,
│   │                                   resolve (approve/reject/trust), expire, archive/delete hooks
│   ├── message_send.py           MODIFIED: call the hold decision after the posting checks
│   ├── message_edit.py           MODIFIED: route edits of held messages to message_review
│   └── streams.py                MODIFIED: review settings via do_change_stream_group_based_setting
│                                   and a new do_change_stream_review_policy
├── lib/
│   ├── message_review.py         NEW: policy evaluation, visibility helpers, queue queries,
│   │                                   one-click token create/verify (hash-only storage)
│   ├── message_review_classifier.py  NEW: OutgoingSession client, timeout/retry, verdict parse
│   ├── message_send.py           MODIFIED: optional explicit date_sent for approval
│   ├── push_notifications.py     MODIFIED: counts-only review push payload
│   ├── digest.py / email_notifications.py  MODIFIED: review digest section
│   └── events.py / event_types.py MODIFIED: review events in initial state
├── views/
│   ├── message_review.py         NEW: queue, action, claim, hand-off, history endpoints
│   ├── message_review_email.py   NEW: unauthenticated one-click page (no session)
│   └── streams.py                MODIFIED: review settings in channel update
├── worker/
│   ├── message_review_classifier.py  NEW: classifier calls with 30 s retry (deferred queue)
│   └── ...                           existing workers reused for digests and expiry
├── tests/
│   ├── test_message_review.py    NEW: model, policy, visibility, lifecycle
│   ├── test_message_review_api.py NEW: REST and permission tests
│   ├── test_message_review_email.py NEW: one-click page
│   ├── test_message_review_classifier.py NEW: classifier contract and failures
│   └── (existing test modules extended, see Technical Context)
└── openapi/zulip.yaml            MODIFIED: new endpoints and stream fields

analytics/lib/counts.py            MODIFIED: review logging stats for FR-051
corporate/ or zproject/            MODIFIED: rollout control (see R9)

web/src/
├── message_review.ts             NEW: queue state, count badge, action dispatch
├── message_review_ui.ts          NEW: queue view, item rendering, history tab
├── message_list / message_feed   MODIFIED: sender "Waiting for review"/"In review" labels
├── stream_settings_*.ts          MODIFIED: Review section in channel permissions
├── settings_*.ts                 MODIFIED: reviewer notification settings, classifier settings
└── templates/                    NEW Handlebars templates for queue and classifier Test result

starlight_help/src/content/docs/  NEW: message-review.md (help center article)
docs/subsystems/                  MODIFIED: message-review.md (developer documentation)
api_docs/unmerged.d/ZF-XXXXXX.md  NEW: API changelog entry
```

**Scope note (mobile)**: FR-052 requires the mobile app to ship the same queue and actions. The mobile app is a separate repository and is not in this checkout. This plan covers the server API (`contracts/review-api.md`) that the mobile app consumes. The mobile implementation is tracked outside this plan.

**Structure Decision**: One Django app (`zerver`) with the feature split into a model module, an actions module (all state changes, which emit events and audit entries), a lib module (pure policy and query helpers), views (thin), and web modules. This follows how scheduled messages are built (`zerver/models/scheduled_jobs.py`, `zerver/actions/scheduled_messages.py`). The `actions` layer is the only place that writes held-message state. Reads go through `lib`. Planned commit sequence (each commit lints and tests on its own, per AGENTS.md):

1. Prep: `message_send`: extract the posting-permission check into a reusable function, with no behaviour change. Covered by existing tests.
2. Prep: `message_send`: accept an explicit `date_sent` for approved messages, with no behaviour change for existing callers.
3. Models and migration: `HeldMessage`, history, stream columns, and the migration with its test.
4. Channel review settings (policy, review group, skip-review group), with API and audit (FR-001 to FR-006, FR-050).
5. Hold path in send: policy evaluation and hold without delivery, sender-only visibility (FR-008 to FR-012, FR-042, SC-002 for send).
6. Sender edit, withdraw, restore (FR-013, FR-014, FR-015, edit route).
7. Reviewer lifecycle: queue query, claim, release, lapse, hand-off, approve, reject, bulk, history (FR-019 to FR-025).
8. Approve & trust and skip-review group (FR-004, FR-005, FR-028).
9. Expiry, archive, delete, deactivation, and permission-loss handling (FR-031, edge cases).
10. Mention and alert-word notifications for held messages without content (FR-041, SC-008).
11. Real-time events and web queue UI with badge (FR-037, FR-018, FR-052 web part).
12. One-click email page and reviewer and sender emails (FR-016, FR-040, FR-043 to FR-046).
13. Reviewer push and digest, with throttling (FR-038, FR-039).
14. Classifier client, worker, Test action (FR-006, FR-007, FR-033 to FR-036).
15. Analytics and rollout control, plus help center and API changelog (FR-047 to FR-053).

Each commit should be reviewable with `git show --color-moved`. Items 5 and 6 cannot be merged to `main` before 7, because a held message without a reviewer queue is a dead end. Ship behind the rollout flag, so no commit is user-visible until item 15.

## Phase 0 summary

All NEEDS CLARIFICATION items from the Technical Context were resolved by research (see [research.md](./research.md)). No item remains open.

## Phase 1 summary

Data model, interface contracts and quickstart are in [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md). The Constitution Check was re-evaluated after design and still passes.

## Complexity Tracking

> Constitution check had no ratified violations. The table below lists the decisions that add complexity and need review.

| Violation / decision | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Separate `HeldMessage` storage, not a `Message` row with flags | Zulip serves public-channel history and some search paths from `Message` without `UserMessage` joins (verified in `zerver/lib/message.py` history helpers and `zerver/lib/narrow.py` web-public queries). A held `Message` row would leak. | Flagged `Message` row with per-user `UserMessage` gating: rejected because one missed read path leaks content, and SC-002 requires zero leaks. |
| Sender's feed merges held items from a second table | FR-012 needs held items "at their position" in the sender's feed. | Hide them from the feed: rejected, FR-012 requires the sender to see them. Merge at fetch time for the sender only. |
| Approval re-runs the send pipeline with an explicit `date_sent` | FR-026 needs the original send time. The existing `forged_timestamp` path carries forged-sender semantics that we do not want. | Reusing `forged=True`: rejected because it changes permission and mirror semantics. A separate explicit parameter is added instead (prep commit 2). |
| Hash-only one-click tokens, valid until resolution | FR-043 requires one link for all buttons, and secret links must not be recoverable from a database dump. | Store raw tokens: rejected, a DB read would leak working links. |
| Classifier outbound calls through `OutgoingSession` | Classifier URLs are admin-configured and may point to private networks (FR-006), which is SSRF-shaped. Smokescreen is the repository's existing egress control. | Plain `requests`: rejected, it bypasses the egress proxy. |
| Rollout flag (server setting plus Cloud allow-list) | FR-053 requires a rollout control, and self-hosted must work with no settings. | Per-realm database flag only: rejected because it is not reversible without a migration and gives no Cloud-wide off switch. |

## Open items for review before beta (not blocking planning)

1. Security review of email action links (FR-043, FR-044): the `view` action exposes content to anyone holding a forwarded link. Decision in R7 is hash-only tokens, 14-day maximum lifetime, and no content on the page without the token. The lifetime and view action need a product and security sign-off.
2. Security review of classifier addresses that may point to private networks (FR-006, FR-033): decision in R6 is `OutgoingSession` only, org-administrator-only address setting, and no redirects. Smokescreen's allowed-destination policy must be confirmed by the infrastructure owners.
3. Mention notifications reveal that a message exists (FR-041): decision in R8 follows the spec. Product owner should confirm.
4. Mobile implementation is in a separate repository and is out of this plan's scope.
