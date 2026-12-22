# Implementation plan for API Tokens & Connected Apps

**Feature branch** — `001-api-tokens-apps` (Spec Kit identifier, detached checkout)  
**Date** — 2026-12-09  
**Specification** — [spec.md](spec.md)

## Summary

Add realm-scoped credentials for existing humans and bots, browser consent and delegated approval for organization-specific app connections, and scheduled rotation with bounded HTTPS delivery. Preserve legacy API key login and rotation. Use an explicit scoped operation allowlist, existing permission checks and shared channel policy across requests and live delivery. Keep credential lifecycle activity separate from the general organization audit log.

## Technical context

| Area | Choice |
| --- | --- |
| Languages | Python 3.10+ per `pyproject.toml`, TypeScript, Handlebars and CSS |
| Frameworks | Django, Tornado, existing Zulip queue and Supervisor services, Smokescreen policy and browser settings |
| Storage | PostgreSQL additive migrations, encrypted transient secret material, existing analytics infrastructure |
| Target | Zulip Cloud and self-hosted Linux deployments, browser settings and consent, compatible Python and JavaScript API bindings |
| Testing | Targeted Django tests, Node tests, browser validation, API examples and legacy client smoke checks |
| Performance | Rotation scheduling checked at least every ten minutes. Last use refreshed within a minute during continued activity. Usage sampled per token/operation/hour. Validate 1,800 rotations per organization per month without general audit churn. |
| Constraints | 50 active grants per human and 10 per bot. Ten-second total delivery limit, five retries within two hours and at most 24 hours of overlap. Access changes enforced at the next request or event delivery. Operator flag defaults enabled and gates ingress, queues and background work. |

## Constitution check

The repository constitution is an unratified template. Before research, the applicable repository gates were existing architecture, additive deploy-safe migrations, legacy compatibility, API documentation, and targeted tests. The design review after Phase 1 passes those planning gates.

| Gate | Post-design evidence |
| --- | --- |
| Reuse existing architecture | Django views and actions, existing realm permission groups, Tornado queues, settings overlay, jobs and Notification Bot |
| Safe schema and rollout | Additive migrations and an operator switch. No legacy credential backfill. Review projected indexes and deploy with mixed application versions before enabling new UI. |
| API and UX compatibility | Separate scoped and legacy paths, explicit route allowlist and regression guide. Update OpenAPI and double-entry feature-level changelog using checkout conventions. Document Full access key terminology at GA. |
| Security and verification | Transactional state changes and one-time disclosure, shared authorization policy, egress validation, test matrix for direct, mixed, queued and concurrent paths. Verify under production-like workers before release. |

## Project structure

| Path | Responsibility |
| --- | --- |
| `zerver/models/`, `zerver/migrations/`, `zerver/actions/` | Add credential and consent models, realm settings, transitions, notifications and canonical account revocation |
| `zproject/urls.py`, `zproject/default_settings.py`, `zerver/decorator.py`, `zerver/views/` | Routes, feature flag, auth context, session management and app proposal APIs |
| `zerver/lib/`, `zerver/tornado/` | Scoped authorization, event queue validation, delivery policy and worker integration |
| `zerver/management/commands/`, `puppet/zulip/templates/supervisor/`, `tools/run-dev` | Due-work scanning, processing, cleanup and local scheduling |
| `analytics/` | Sanitized aggregate conversion, traffic and rotation reporting |
| `web/src/`, `web/templates/`, `templates/zerver/` | Settings sections, profile inventory, consent page, one-time modals and receipts |
| `zerver/tests/`, `web/tests/` | Backend, event, worker, contract and settings regressions |
| `zerver/openapi/zulip.yaml`, `api_docs/`, `starlight_help/src/content/docs/` | API schemas and examples, feature changelog and user workflows |

Keep implementation in the existing server and web app. Coordinate binding releases in the client projects. Treat the specification's design-partner, dogfood, beta and GA milestones as target context. Resolve actual release headings and feature levels against the checkout at implementation time.

## Implementation sequence

1. Establish realm policy, additive tables, credential format and per-subject transactional quota. Implement management, revocation and account lifecycle hooks along with legacy auth regressions. Cover FR-001–006, FR-014, FR-018 and FR-023.
2. Gate scoped endpoints and webhook sends through the operation allowlist. Apply shared restrictions to message queries, IDs, channel discovery, uploads and events, including registration snapshots and parked polls. Publish introspection and validate existing binding flows. Cover FR-005–008.
3. Build versioned proposal decisions, private claims, delegated approval and same-token upgrades. Wire personal and organization settings, user profiles, consent and Notification Bot workflows. Cover FR-009–014 and FR-019.
4. Add credential generation overlap, signed delivery, retries, tests and expiry maintenance. Add Activity, receipts, reminders, retention and aggregate reporting. Verify replica/worker behavior, concurrency, legacy compatibility and scale before rollout. Cover FR-015–023.
5. Publish feature-level API changes, binding notes and help center updates. Run the [validation guide](quickstart.md) and measure participant workflows before the corresponding release milestones.

## Design artifacts

- [Research and resolved decisions](research.md)
- [Data model and state transitions](data-model.md)
- [REST and webhook contracts](contracts/api.md)
- [Browser workflows](contracts/settings.md)
- [Validation quickstart](quickstart.md)
