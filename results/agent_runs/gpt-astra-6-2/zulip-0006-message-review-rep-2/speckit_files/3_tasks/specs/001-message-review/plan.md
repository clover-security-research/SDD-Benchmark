# Implementation Plan: Message review

**Feature** `001-message-review` · **Checkout** detached HEAD · **Date** 2026-12-25 · **Input** [spec.md](spec.md)

## Summary

Review is a channel send policy. Validate the send first, then either deliver immediately or save a private, editable submission. Approval is the sole transition that creates an ordinary Zulip message. Sender controls, the review queue, email actions and classification all call the same transaction-level actions.

## Technical Context

| Area | Design |
| --- | --- |
| Runtime | Repository-managed Python ≥3.10, Django 5.2, PostgreSQL, existing RabbitMQ workers and Tornado event queues. Web uses TypeScript, Handlebars and Zulip styles. |
| Clients | Zulip web, authenticated API clients, signed-out phone browser actions and a separately released native mobile client. |
| Scale | Paginate by original time and ID. Index pending work by realm/channel and sender. Register counts for reviewers, then fetch a queue page. Batch expiry, reminder and purge scans. |
| Bounds | Default 20 pending per sender, 50 decisions per bulk request, 30-minute claim inactivity, 10-second classifier deadline, one delayed retry. |
| Verification | Django action, API, worker, event replay and transaction tests, node state tests, Puppeteer and manual mobile/browser checks. See [quickstart](quickstart.md). |

## Constitution Check

Before research, the constitution in `.specify/memory/constitution.md` contains template placeholders and supplies no ratified gates. Apply the checkout's AGENTS.md requirements for access control, compatible migrations, tests, documentation and reviewable changes. After design, the proposed additive schema, shared authorization rules, normal publication path and privacy/concurrency validation meet these planning gates. Migration compatibility, delivery correctness and client rendering require execution during implementation.

## Project Structure

Design outputs are [research.md](research.md), [data-model.md](data-model.md), [contracts/client.md](contracts/client.md), [contracts/integrations.md](contracts/integrations.md) and [quickstart.md](quickstart.md).

| Repository area | Planned work in dependency order |
| --- | --- |
| `zerver/models/`, `zerver/migrations/`, `zerver/lib/` | Introduce held records, projections and indexed timers. Use additive tables and Off-by-absence settings so old code can serve traffic during migration. |
| `zerver/actions/`, `zerver/views/`, `zproject/urls.py` | Implement settings, eligibility, holds, revisioned edits, claim/transfer, terminal actions, private media, bulk and trust. Wire send entry points only after the publication and client contracts work. |
| `zerver/worker/`, `zerver/management/commands/`, `templates/` | Dispatch private notices, classifier jobs, email pages, expiry and cleanup. Recheck entitlement at execution. |
| `zerver/lib/events.py`, `zerver/openapi/zulip.yaml`, `api_docs/` | Add filtered registration state, replay and API contracts. Use tools/create-api-changelog and the same ZF stem in OpenAPI Changes notes. Merge tooling assigns the release feature level. |
| `web/src/`, `web/templates/`, `web/styles/` | Extend channel Permissions and notification settings, compose and feed rendering. Implement Review queue, History, bulk selection, transfer and restore to compose. Translate labels and test keyboard, narrow widths and both themes. |
| `analytics/`, `zerver/tests/`, `web/tests/`, `starlight_help/src/content/docs/` | Add organization reports, controlled rollout, acceptance coverage and help for contributors, reviewers and administrators. |

## Deployment and measurement

Enable workers and deploy capable web/API consumers before enabling any realm. Roll back admission by turning off new holds while retaining resolution, timers and cleanup for existing items. Keep native queue delivery coordinated through the documented feature level. Offer new open-signup realm admins an opt-in suggestion for #general. Human review on self-hosted Server needs no classifier or external service.

Stage email and classifier journeys for the January 26, 2027 partner check-in. Restrict Cloud to designated partners starting February 1, target native queue February 22, Cloud and Server 12.0-beta1 March 8, and GA May 17. These are product rollout targets. This checkout already documents Zulip 14.0. Track any required 12.0 backport and its feature-level mapping with release maintainers before promising compatibility.

Measure partner working-time hold-to-approval medians against ten minutes using each partner's declared calendar. Link approved IDs to moderator deletion audit events for the beta cohort (distinct deleted approved IDs / approved IDs, target below 1%). Capture deletion attribution before message cleanup. Gate expansion on authorized-access, signed-out trust and single-publication acceptance tests in the quickstart.
