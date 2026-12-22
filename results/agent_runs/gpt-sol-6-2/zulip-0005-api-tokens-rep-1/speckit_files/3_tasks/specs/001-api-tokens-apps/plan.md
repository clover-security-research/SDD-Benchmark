# Implementation Plan — API Tokens & Connected Apps

**Feature** `001-api-tokens-apps` · **Checkout** detached at `3ed5a54415` · **Date** 2026-12-09 · [Specification](spec.md)

## Summary

Add independently managed, expiring API credentials for users and bots, plus organization-specific app proposals, approval, claims, and rotation. Carry a scoped grant alongside the existing authenticated identity, apply it to every authorized operation and data path, and keep credential state and token Activity in PostgreSQL.

## Technical Context

| Area | Choice |
| --- | --- |
| Languages | Python ≥3.10 per `pyproject.toml`, TypeScript, Handlebars, CSS |
| Runtime | Django 5.2, Tornado event service, existing workers and queue infrastructure |
| Storage | PostgreSQL models and online-safe migrations. Existing rate limiter for proposal and claim traffic |
| Testing | Django backend suites, Node frontend suites, browser checks, OpenAPI validation and client smoke tests |
| Deployment | Zulip Cloud and Linux self-hosted servers. Server-side feature switch enabled by default |
| Performance | First due rotation attempt within ten minutes. Indexed lookup, minute-level last-used updates, hourly usage sampling, and Activity that can handle 1,800 rotations per realm per month |
| Limits | 50 active or reserved grants per human, 10 per bot, finite expiry and current realm scope, authority and destination checks |

## Constitution Check

**Pre-research gate passed.** The constitution file contains template placeholders. Repository contribution guidance governs the design, including blast-radius review, compatibility, migration safety, tests, and documentation.

**Post-design gate passed for planning.** The design uses existing services and additive schema, assigns regression coverage to alternate authentication paths, and includes API and UI documentation. Implementation review must cover credential redaction, event and upload enforcement, destination authorization, and online migration safety. Validate each deployable increment before exposing its entry points.

## Project Structure

- `zerver/models/`, `zerver/migrations/` — token, app proposal, rotation, Activity, and realm policy state.
- `zerver/decorator.py`, `zerver/lib/`, `zerver/actions/`, `zerver/views/`, `zproject/` — authentication, policy, lifecycle services, routes and deployment switch.
- `zerver/tornado/`, `zerver/worker/`, `zerver/management/commands/`, `templates/zerver/` — live authorization, due work, notifications and review surfaces.
- `web/src/`, `web/templates/`, `web/styles/`, `web/tests/` — settings, review, profile inventory and frontend tests.
- `zerver/tests/`, `zerver/openapi/zulip.yaml`, `api_docs/`, `starlight_help/src/content/docs/` — backend verification, API schema and double-entry changelog, help.

## Design and integration

1. **Policy and authorization (FR-001–006, 013–014, 018).** Add realm group and expiry settings with existing settings permissions and member/admin defaults. Add safe realm-bound credential lookup and request context. Integrate with `validate_api_key` and `RequestNotes`. Build an explicit operation-to-scope inventory, including mixed endpoints and webhook sends. Check targeted resources and both ends of moves. Filter result sets before pagination and counts, and verify upload access across all associated messages and storage backends, including delayed download paths. Keep browser sessions, mobile login and legacy key management on their existing paths.
2. **Live access (FR-003–004).** Expose effective permitted channel IDs to the caller. Bind registered queues to the authenticated generation, scope and identity. Enforce current authorization on initial state, poll and long-poll release through `zerver/lib/events.py`, `zerver/tornado/event_queue.py` and `zulip_finish`. Preserve resource IDs for filtering and handle permission changes while a poll is waiting. Check expiry, deactivation, key retirement and disconnect across Django and Tornado.
3. **Requests and inventory (FR-005–009, 013–016).** Implement versioned browser review and app claim with transactional capacity reservations and post-commit notices. Build personal settings, bot owner management, an organization inventory and Requests view, plus profile inventory and Activity. Enforce actor permissions server-side and use the one-time UI for secret copy and `zuliprc` export. Coordinate notifications and cleanup with approval, disconnect, password change and deactivation. Cover password forms and the management command by tying revocation to the durable password write.
4. **Rotation and delivery (FR-010–012, 014–017).** Make manual rotation transactional. Reuse the supervised scheduling pattern in `deliver_scheduled_messages.py` and the HTTP transport in `zerver/lib/outgoing_http.py`. Schedule durable deliveries with protected retry material, signed payloads and shared egress policy. Cancel pending work on destination removal, manual replacement, disablement, expiry or revocation as applicable. Add deduplicated reminders and bounded telemetry. Preserve existing weekly digest behavior and ordinary audit attribution.
5. **Release validation (SC-001–007).** Validate the scenarios in [quickstart.md](quickstart.md). Publish additive OpenAPI changes with matching `api_docs/unmerged.d/` notes, document workflows, and coordinate Python and JavaScript client updates for channel discovery. Use design-partner, dogfood, beta and GA milestones in the spec. Apply the GA legacy-key label at GA.

## Planning artifacts

[Research](research.md) · [Data model](data-model.md) · [Interface contracts](contracts/interfaces.md) · [Validation guide](quickstart.md)
