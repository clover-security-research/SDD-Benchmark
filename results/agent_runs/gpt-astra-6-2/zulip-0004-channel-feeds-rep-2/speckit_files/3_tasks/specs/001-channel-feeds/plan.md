# Implementation Plan: Channel Feeds

**Feature** `001-channel-feeds` · **Date** 2026-12-25 · **Input** [Channel Feeds specification](spec.md)

## Summary

Deliver external publications into Zulip topics through an organization-owned Feed Bot, and serve current Zulip views to external readers as Atom or JSON Feed. Keep inbound scheduling independent of the creator account and reader authorization independent of browser sessions. The beta delivers both directions and RSS bot migration assistance. GA adds OPML transfer.

## Technical Context

| Area | Design |
| --- | --- |
| Languages and platform | Extend the existing Linux Zulip server and desktop/mobile web client. Python ≥3.10, Django 5.2, TypeScript, Handlebars and CSS follow the versions and build pipelines in this checkout. |
| Dependencies | Use Django ORM, requests/OutgoingSession and policy-enforced proxies, defusedxml, Python JSON/XML serializers, cryptography, Zulip's Markdown converter, message actions and narrow query builder. |
| Storage and services | PostgreSQL owns feed configuration, delivery history and personal view bindings. Use Zulip's existing RabbitMQ worker infrastructure and shared application cache. Cache loss must be recoverable from PostgreSQL. |
| Testing | Django ZulipTestCase suites, OpenAPI/event-schema checks, shared URL fixtures, node tests, browser/visual testing and controlled load trials. |
| Limits | Fetch at most 2 MB decoded within ten seconds total and follow at most five approved redirects. Preview and initialize from three newest items; deliver at most ten plus one overflow message per poll. Render at most 50 visible messages per reader request. |
| Performance | At 300 healthy subscriptions dispatch by the next interval plus one minute. With 300 readers of one unchanged public view, prepare each representation at most once per five minutes. Keep channel-opening p95 within 5% of baseline under combined load. |
| Scope | Cloud Standard/Plus and self-hosted installations. Beta target 2027-03-29, GA transfer target 2027-06-07, partner check-in 2027-01-26. Native mobile actions and additional digest or topic modes are deferred in the specification. |

## Constitution Check

**Before research.** The checked-in constitution at `.specify/memory/constitution.md` is an unratified template with no defined principles. Its example gates impose no requirements. The repository instructions apply, including use of existing stack and authorization patterns, coherent migrations, double-entry API changelogs, tests and manual web verification.

**After design.** The proposed schema is additive, each released API capability has a matching documentation and test boundary, and each story has an end-to-end validation scenario. Network approval, stored secrets, topic-move state and migrations require maintainer review at implementation. No exception to a repository gate is needed. The checks here assess the design; release acceptance requires the measurements in the validation guide.

## Project Structure

### Documentation

| Artifact | Purpose |
| --- | --- |
| [spec.md](spec.md) | Requirements, priorities and release targets |
| [research.md](research.md) | Design choices, repository evidence and alternatives |
| [data-model.md](data-model.md) | Records, constraints and lifecycle |
| [Management API contract](contracts/management-api.md) | Configuration, permissions, events and transfer |
| [Reader and web contract](contracts/reader-and-web.md) | Link issuance, reader HTTP behavior and UI |
| [quickstart.md](quickstart.md) | Functional and load validation |

### Source code

| Repository area | Planned changes |
| --- | --- |
| `zerver/models/`, `zerver/migrations/`, `zerver/actions/` | Add models, indexes, permission-group initialization, atomic feed actions, audit and topic binding updates. Cover realm export/deletion, user deactivation and message retention. Keep encrypted connection data and signed reader material out of portable exports. |
| `zerver/lib/`, `zerver/views/`, `zproject/urls.py` | Bounded transport, parse/render, narrow resolution, signing and typed endpoints. Extend event registration and reconciliation, scoped by destination visibility. |
| `zerver/management/commands/`, `zerver/worker/`, `puppet/zulip/`, `scripts/setup/`, `zproject/` | Supervise dispatcher and workers, install secrets and egress policies, configure entitlement and off switch, sanitize perimeter logging. |
| `web/src/`, `web/templates/`, `web/styles/` | Share add/edit/preview form across channel and organization settings. Extend narrow menus, personal settings, live updates and RSS replacement entry point. |
| `analytics/`, `zerver/openapi/zulip.yaml`, `api_docs/`, `starlight_help/src/content/docs/`, `docs/` | Aggregate adoption and reliability, document permissions, feature levels, link reset, operator setup, transfer, rollback and migration. |
| `zerver/tests/`, `web/tests/`, `web/e2e-tests/` | Exercise actions, workers, permission transitions, encoded narrows, event spectators, UI and integration under concurrency. |

## Delivery sequence

1. **Provision and model (FR-010, 012–013, 024–026).** Add schema and additive migrations using the realm group-setting pattern. Backfill Members for existing realms before requiring the field. Initialize the dedicated Feed Bot for eligible realms idempotently without granting it blanket posting privileges. Install the credential key before rollout and document secure backup and rotation. Deploy readers of new settings before enabling worker claims. Disabling the feature must also fence in-flight work and stop reader responses.
2. **Inbound beta (FR-001–016).** Share fetch/normalize/format across preview, save and poll. Authorize before network access; recheck at commit. Separate fetching from atomic insertion, message sending and scheduling. Use safe, classified failures and a single editable notice per streak. Verify creator departure, live permission changes, private destination moves, redirect handling, pause/delete races and retry after commit.
3. **Reader beta (FR-017–021).** Implement issuance, reset, raw encoded path handling, durable topic bindings and both serializers. Reuse the existing narrow fetch rules for private history and spectator reads. Test real HTTP requests through the reverse proxy, especially escaping, credential-free redirects, caching, account reset, topic moves and inaccessible targets. Keep feed content and links out of request traces.
4. **Web, API and migration (FR-002–004, 011–012, 014, 016–017, 019, 024–026).** Deliver the contracted menus, settings, permission group, clipboard and migration flow on top of the same actions. Implement visibility-filtered events and initial state together. Ship translated help, API examples, matched unmerged changelog records and visual verification with the corresponding behavior.
5. **GA transfer (FR-022–023).** Add the administrator export/import endpoints and UI after ordinary creation, placeholder and credential workflows exist. Use ordinary permission and source policy checks per entry. Preserve incomplete configuration in paused state. Document fallback selection and explicit public-address transfer designation.
6. **Release evidence (SC-001–005).** Instrument aggregate active feeds per eligible realm, items per day, fetch failure class, reader requests and prepared-result reuse. Compare partner journeys and load trials against the thresholds above. At GA + 90 days measure the 25% active-organization goal, the >90% reader reuse goal and the 70% reduction in RSS support-ticket rate against 212/year using equal observation periods. Roll back by disabling the feature, retaining state for recovery. After re-enable honor existing seen history and recheck permissions before resuming scheduled work.

## Complexity Tracking

No gate exceptions. The durable view binding and fenced worker claim each address a specific requirement that existing URL anchors and queue delivery alone cannot satisfy. Their failure modes and validation are recorded in the companion artifacts.
