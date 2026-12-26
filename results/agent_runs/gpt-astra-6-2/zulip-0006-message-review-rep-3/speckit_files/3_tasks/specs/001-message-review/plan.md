# Implementation Plan: Message Review

**Branch**: `001-message-review` (Spec Kit identifier, detached Git checkout) | **Date**: 2026-12-26 | **Spec**: [Message Review](spec.md)

## Summary

Intercept eligible channel sends after Zulip has verified ordinary posting permissions and before it persists or distributes a message. Store a private submission, visible to its author and current reviewers. Approval is the only transition that creates a Zulip message. All decision surfaces share the same transactional action, including email, bulk review and classifier responses.

## Technical Context

| Area | Design |
| --- | --- |
| Language and frameworks | Repository Python (3.10+ per `pyproject.toml`), Django ORM, PostgreSQL, Zulip event queues and RabbitMQ workers. Web uses TypeScript/JavaScript, Handlebars and CSS. Keep repository-pinned dependencies. |
| Platforms | Zulip Cloud and self-hosted Linux deployments, desktop and mobile web. Publish and coordinate the same feature-level contract with native mobile clients maintained outside this checkout. |
| Performance | Index queue reads by realm, channel, claim and original time. Paginate by time and held ID. Limit bulk actions to 50 and pending holds to 20 per sender by default. Never wait for a classifier on the send transaction. |
| Privacy | Keep held IDs outside Message/UserMessage, ordinary search, unread, digest and archive pipelines. Check access to each review object and file variant at read time. Scope events per recipient. |
| Verification | Django backend and transaction tests, Node tests, browser scenarios, API schema/event validation, help documentation checks and manual mobile trials. |
| Evaluation | Measure median working-hours time to approval per partner (target under ten minutes) and moderator deletion share among approved messages (under 1%). Treat these as partner outcomes measured after rollout. |

## Constitution Check

**Before research.** The constitution file is an unratified template with no substantive gates. Apply AGENTS.md, Zulip’s API compatibility process, online migration guidance and UI/testing rules. Plan review of permission delegation, attachment delivery, anonymous email actions and schema changes before enabling the feature.

**After design.** Pass for planning. The design isolates unpublished content, preserves the default delivery path, documents the new response and synchronization contract, and pairs each integration with validation. Privacy, performance and partner-client acceptance still require implementation evidence.

## Project Structure

| Repository location | Planned change |
| --- | --- |
| `zerver/models/`, `zerver/migrations/` | Add review settings, held records, history and operational state with online-safe migrations and indexes. |
| `zerver/actions/message_send.py`, `zerver/actions/scheduled_messages.py`, `zerver/actions/user_groups.py` | Share send validation, enforce admission on all channel publication paths and perform transactional approval and trust. |
| `zerver/views/`, `zproject/urls.py`, `zerver/lib/`, `zerver/worker/` | Expose review APIs and confirmation pages, implement access, rendering, notifications, classification, scheduling and synchronization. Connect uploads, previews and cleanup to review ownership. |
| `analytics/lib/counts.py`, `analytics/tests/` | Aggregate lifecycle facts by realm/day, decision source and moderator deletion. |
| `web/src/stream_edit.ts`, `web/src/settings_notifications.ts`, `web/src/transmit.ts`, `web/src/echo.ts` | Extend permission settings and notification preferences. Reconcile the sender’s optimistic echo with a distinct held item. |
| `web/src/server_events_dispatch.js`, `web/src/left_sidebar_navigation_area.ts`, `web/templates/`, `web/styles/` | Maintain authorized review state and counts, render queue, history, sender overlay and email/mobile-friendly action results. Server HTML and email templates belong in `templates/`. |
| `zerver/openapi/zulip.yaml`, `api_docs/`, `starlight_help/src/content/docs/` | Document endpoints, capability, registration, events, send result, private notifications and channel settings. Use `tools/create-api-changelog` and matching ZF placeholder per `docs/documentation/api.md`. |
| `zerver/tests/`, `zerver/transaction_tests/`, `web/tests/`, `web/e2e-tests/` | Cover access matrices, races, client reconciliation, accessibility and end-to-end review. |

Design artifacts in this directory are [research](research.md), [data model](data-model.md), [interface contracts](contracts/) and [quickstart](quickstart.md).

## Delivery sequence and release gates

1. **Admission and privacy (FR-01–07, FR-12, FR-22).** Deploy additive schema and server availability gate first. Missing settings mean off. Enforce channel restrictions before evaluating the effective sender. Make admission, private files, notifications and approval safe together before enabling a channel. Display the new-member suggestion to administrators of new open-sign-up realms for #general. Administrators explicitly enable review.
2. **Review operations (FR-08–14, FR-19–20).** Ship authenticated API, event registration, audit trail and web consumers together for partner trials. Use one access predicate for queue, detail, count, attachment and hand-off. Keep sender rows keyed separately from message IDs and anchored at original time even across reload, filtering and pagination. Reconcile response/event arrival in either order. On withdrawal offer “Restore to compose box” for that interaction. Start a draft only on selection. Document the delegation effect of selecting a skip-review group.
3. **Async and email (FR-07, FR-15–18).** Schedule classifier jobs after commit, guard every result by revision, and run digest, offline reminder, claim expiry and retention workers in bounded batches. Recheck eligibility at email composition and confirmation. Human review must work with no external service configured.
4. **Measurement and clients (FR-19–22).** Record hold and terminal times, source and delivered-message relationship without body, topic, reason or attachment names in metrics. Aggregate by hold cohort for volume, decision day for median elapsed time, approval/rejection counts and source shares; exclude withdrawals from decision ratios, count expiry as rejection, report empty denominators as unavailable. Track approved-message IDs through moderator deletion using durable metadata before deletion, count each approval once, and distinguish sender self-deletion. For SC-01 compute working minutes using partner timezone, declared weekly schedule and daylight-saving transitions. Validate GA cohorts and denominators with partners.
5. **Rollout.** Use the dated milestones in the spec as targets, including coordinated mobile support. This tree identifies itself as 14.0-dev; a 12.0-beta1 deployment would require separate release-branch compatibility work. Enable partner channels only after reviewing client handling of the held response and passing privacy, concurrency and email replay trials. To roll back, disable new holds and new classifier submissions while preserving queue access, resolution, expiry and cleanup for existing items. Keep additive tables through draining and retention.

## Complexity Tracking

No constitution exception is required. The separate submission store and scoped file delivery are necessary to keep ordinary message readers and caches outside the review boundary.
