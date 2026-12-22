# Implementation Plan: Message Review

**Feature**: `001-message-review` | **Checkout**: detached at `3ed5a54415` | **Date**: 2026-12-09 | **Spec**: [Message Review](spec.md)

## Summary

Add channel-level pre-delivery review with a private sender feed, a cross-channel review queue and a single transactional path for decisions. Integrate scoped email actions, reviewer reminders, classifier triage and content-free reporting with Zulip's existing services. Reuse the ordinary send path on approval and preserve its recipient, unread and notification behavior.

## Technical context

| Area | Choice |
| --- | --- |
| Language | Python 3.10+ and Django 5.2 per pyproject.toml, TypeScript and Handlebars for web |
| Dependencies | Django ORM, PostgreSQL, Zulip long polling, RabbitMQ queue workers, existing uploads, email and push |
| Platforms | Zulip Cloud and Server on Linux, Zulip web app, separately shipped Flutter mobile client |
| Validation | Django backend tests, Node frontend tests, linters, browser and mobile acceptance checks |
| Scale | Indexed realm and sender lookups, paginated cross-channel queue, independent transactions for up to 50 decisions |
| Timing | 30-minute claims, 14-day pending lifetime, 30-day rejected/expired retention, 15-minute sender offline threshold, ten-minute reviewer throttles, ten-second classifier deadline |

## Constitution check

The constitution file contains the stock template. The applicable project gates come from AGENTS.md and CONTRIBUTING.md. Before design, the feature fits existing Django, web and queue infrastructure. After design, additive migrations default channels to Off, shared authorization governs all entry points, and public behavior is covered by planned backend, Node and manual acceptance checks. Implementation requires coordinated schema, API and UI review under the repository rules, including the API double-entry changelog, help center and release notes. The sensitive surfaces to review are private uploads, email authorization, classifier egress and old-client behavior.

## Project structure

- zerver/models/, zerver/migrations/ — additive settings and review persistence
- zerver/actions/message_send.py, zerver/actions/, zerver/views/message_send.py, zproject/urls.py — send interception, decisions and authenticated views
- zerver/lib/events.py, zerver/tornado/, zerver/worker/, zerver/management/commands/ — registration, live invalidation and background processing
- web/src/, web/templates/, web/styles/, web/tests/ — channel settings, sender feed, sidebar, queue and notifications
- templates/zerver/, zerver/tests/, analytics/ — email and landing pages, server validation and reporting
- zerver/openapi/zulip.yaml, api_docs/, starlight_help/src/content/docs/, docs/ — API, permissions, workflow and release documentation

Phase 0 decisions are in [research.md](research.md). Phase 1 includes the [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md).

## Implementation design

1. Wire policy settings into existing channel and realm permission paths. Resolve the bot owner's eligibility for policy purposes while preserving the original sender for ordinary permission checks and delivery. Apply role and group exemptions before reserving a pending slot. Apply the gate to user-originated channel sends, including scheduled sends at execution, with a sender status surface for deferred results.
2. Build the shared lifecycle service and upload boundary. On approval, revalidate current sender permission and destination within the decision transaction, render the latest revision, and run the existing delivery pipeline. Audit the decision and any trust change atomically. Keep all dispatch out of uncommitted transactions. Exercise failures after group creation and message preparation.
3. Implement web and client snapshot, event and action contracts. Overlay pending items by original send time in applicable sender feeds, replacing pending state on resolution and linking to the delivered message when available. Refresh counts and queues after effective membership and access changes. Reuse channel group picker and channel settings, and add separate reviewer notification preferences.
4. Wire background expiry and retention, offline and reviewer reminders, scoped email actions and optional classification to the same lifecycle service. Extension of channel access is item-specific on hand-off. Short-lived delivery work is retriable and checked against current item state before every attempt.
5. Aggregate daily hold and resolution facts, classifier and email shares, and moderator deletions against approved IDs. Report hold-to-approval median for the partner working-hours cohort and deletion share within 30 days. Verify first-attempt email usability with partner testing and 50-item mixed-channel decisions with release acceptance tests.
6. Stage Cloud partner enablement for 2027-02-01 following the 2027-01-26 check-in, mobile coordination by 2027-02-22, Cloud and Server 12.0-beta1 default availability on 2027-03-08, and GA targeted for 2027-05-17. Ship human review without operator configuration. Show the enable-review suggestion to administrators of new open-sign-up realms while #general is eligible and Off. Turning availability off prevents new holds and preserves resolution access for existing items.
