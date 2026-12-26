# Implementation Plan: Message Review

**Branch** `001-message-review` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-26 | **Spec** [Message Review](spec.md)

## Summary

Keep pending submissions outside Zulip's message tables. A shared Django action validates admission, records a private hold and eventually publishes through the existing atomic send path. Web and mobile consume the same versioned queue. Email and classifier decisions enter the same locked transition as web actions.

## Technical Context

- **Language and dependencies** Python ≥3.10 per pyproject.toml, Django ORM, PostgreSQL, RabbitMQ workers, Tornado events, TypeScript 6, existing JavaScript dispatch, Handlebars and CSS.
- **Storage** PostgreSQL for state and due work, existing local or object storage for private files. No new service required. Classifier is optional.
- **Platform and scope** Zulip Linux server, web application and responsive signed-out pages. Native mobile implementation belongs to the mobile team. Coordinate capability, queue, push and badge fixtures before rollout.
- **Testing** Zulip Django tests with PostgreSQL concurrency coverage, Node tests, browser visual checks, OpenAPI validation and partner exercises.
- **Performance** Index pending queries, paginate queue, batch group resolution and measure query counts on overlapping assignments. Keep network I/O outside locks. Default cap 20 per sender per realm, maximum 50 decisions per batch. Measure delivery latency separately from human wait time. Target working-hours median below ten minutes per partner.

## Constitution Check

Before research, PASS. The checked-in constitution is an unratified placeholder without substantive gates. Apply AGENTS.md and the feature's privacy, compatibility, verification and scope requirements. No constitution exceptions required.

After design, PASS for planning. Separate storage, current-rights checks, atomic decisions and the [validation guide](quickstart.md) cover the identified risks. Schema, delegated trust, signed-out authority and send compatibility warrant maintainer review before deployment. No application changes or execution of later Spec Kit steps here.

## Project Structure

### Documentation

`specs/001-message-review/` contains [specification](spec.md), this plan, [research](research.md), [data model](data-model.md), [client contract](contracts/client.md), [classifier contract](contracts/classifier.md) and [quickstart](quickstart.md).

### Source code and integration sequence

1. **Controls and admission (FR-01–07).** Add models and additive migrations in `zerver/models/` and `zerver/migrations/`, default absent settings to Off. Centralize eligibility in `zerver/lib/message_review.py`. Check normal send rights first, then owner for bots, admin/moderator and skip exemptions, then guests or strict account age as applicable. Integrate `zerver/actions/message_send.py`, `zerver/views/message_send.py` and all user-originated callers. Reserve files before acknowledgment. Prevent pending URLs from escaping through ordinary upload, thumbnail, export or cleanup paths.
2. **Decisions (FR-10–16, FR-24).** Put transitions in `zerver/actions/message_review.py`, thin views in `zerver/views/` and routes in `zproject/urls.py`. Rebuild delivery from current content and permissions with original author, client and date. Use a locked channel setting for first trust. Create “<channel name> trusted senders” with channel-admin management, reject unrelated name collisions and roll back on group failure. Delegate only this addition, targeting the bot owner when applicable. Record team, classifier or human attribution.
3. **Workers (FR-08–09, FR-18–23).** Register queues in `zerver/worker/` and scheduled recovery in `zerver/management/commands/` with deployment scheduling. Compute eligible personal/group mentions and alert words during preparation. Send generic preference-aware alerts immediately. At delivery recompute against latest content and suppress previously dispatched recipient/medium pairs while preserving ordinary unread and mention flags. Track continuous offline intervals from presence changes, resetting on activity. Recheck status and access just before every notification. Use dedicated templates under `templates/zerver/`.
4. **Clients (FR-06, FR-10–20).** Wire `zerver/lib/events.py`, targeted send_event_on_commit, `web/src/server_event_types.ts` and `server_events_dispatch.js`. In `web/src/compose_actions.ts` reconcile optimistic rows into a sender-only overlay ordered by time outside normal message caches. Reuse `message_edit.ts` controls. Build localized queue, history, bulk results, preferences and sidebar badge using `web/templates/` and `web/styles/`. Extend `web/src/stream_edit.ts` for Permissions and organization settings for threshold and classifier. Preserve keyboard focus on live removal. Document endpoints, events and compatibility in OpenAPI with matching `tools/create-api-changelog` fragment, release notes and help under `starlight_help/src/content/docs/`.
5. **Evaluation and rollout (FR-24–26).** Extend `analytics/` with body-free daily metrics and capture moderator deletion in message deletion actions. Deploy schema and readers before enabling writers. Gate Cloud partners from 2027-02-01, default availability on Cloud and self-hosted 12.0 beta from 2027-03-08, target GA 2027-05-17. Suggest new-member review in #general once to admins of new open-signup realms. Never auto-enable. Roll back by stopping new activation and automation while retaining private resolution and cleanup. Keep active policies enforced until explicitly disabled.

## Complexity Tracking

No gate violations. The separate lifecycle and worker recovery rationale is recorded in [research](research.md).
