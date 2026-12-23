# Implementation Plan: API Tokens & Connected Apps

**Branch**: `001-api-tokens-connected-apps` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-api-tokens-connected-apps/spec.md`

## Summary

Add named, expiring, scoped API credentials and connected-app authorization while keeping `UserProfile.api_key` as the existing full-access credential. Resolve both credential types in Zulip's shared API authentication path, attach scoped-token context to each request, and enforce scopes plus channel limits at the endpoint and data-access boundaries. Add database-backed token, app-connection, request, and activity records; user and organization controls; one-time app claims; and queued rotation delivery with overlap and retry handling. See [research.md](research.md) for decisions and tradeoffs, [data-model.md](data-model.md) for entities, and [contracts/](contracts/) for the API contract.

## Technical Context

**Language/Version**: Python 3.10+ (server, per `pyproject.toml`); TypeScript/JavaScript (web app)

**Primary Dependencies**: Django, Zulip's typed endpoint and REST dispatch conventions, PostgreSQL, existing RabbitMQ/deferred-work queues, Zulip web application modules

**Storage**: PostgreSQL through Django ORM; Redis/cache only for non-authoritative acceleration with immediate revocation invalidation

**Testing**: `./tools/test-backend` for server and API behavior; `./tools/test-js-with-node` and browser end-to-end tests for settings and approval UI; `./tools/lint` for changed files

**Target Platform**: Zulip server (Django and Tornado), web app, and self-hosted/cloud deployments

**Project Type**: Existing full-stack web service

**Performance Goals**: Token lookup uses an indexed digest and adds no unbounded database work to the existing API authentication path. Authorization must not add a per-message or per-channel query loop; channel filtering should compose with existing querysets.

**Constraints**: Existing API keys, mobile clients, terminal clients, and webhook integrations remain compatible. Revocation, expiry, owner deactivation, and password-change invalidation must be effective on the next authenticated request. Secrets must never be logged or persisted in plaintext. Scoped-token access must default-deny when endpoint scope metadata is missing. Rotation delivery must be HTTPS-only and protected against server-side request forgery.

**Scale/Scope**: 50 active tokens per human and 10 per bot; server-wide API authentication and API endpoints; channel restrictions across history, search, live events, sends, and file downloads; organization-level policy and administrator views.

## Constitution Check

The file `.specify/memory/constitution.md` contains only the Spec Kit placeholder text (`[PRINCIPLE_*]`, `[SECTION_*]`, and `[GOVERNANCE_RULES]`), so it has no ratified project principles to evaluate. Constitution gate: **no assessable constraints; no known violation**. Apply repository `AGENTS.md` guidance and existing Zulip conventions. Because this feature changes authentication and authorization and needs schema migrations, implementation should receive security-focused review and migration review as required by the repository guidance.

## Project Structure

### Documentation (this feature)

```text
specs/001-api-tokens-connected-apps/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── api.md
```

### Source Code (repository root)

```text
zerver/
├── models/api_tokens.py          # token, connection, request, and activity models
├── migrations/                   # additive schema and backfill/default migration
├── actions/api_tokens.py         # transactional lifecycle actions and events
├── lib/api_tokens.py             # secret lookup, scope checks, channel filtering
├── views/api_tokens.py           # personal, app, and organization API operations
├── decorator.py                  # shared API credential resolution integration
├── tornado/views.py              # live-event token checks and channel filtering
└── tests/                        # authentication, policy, lifecycle, and event tests

web/
├── src/api_tokens.ts             # API types and requests
├── src/settings_api_tokens.ts    # token and connected-app settings UI
└── templates/                    # settings and approval experience templates

zerver/openapi/zulip.yaml           # public REST API contract
zproject/urls.py                   # REST route registration
zproject/default_settings.py       # server feature switch / encryption configuration
```

Also update the relevant Realm settings/model code, `zerver/models/__init__.py`, user deactivation and password-change actions, API changelog, help-center documentation, and deployment configuration as implementation requires.

**Structure Decision**: Extend the existing Zulip Django/Tornado server and web app. Keep token-specific model and authorization code in `zerver/models`, `zerver/lib`, `zerver/actions`, and `zerver/views`, consistent with the directory structure guide. Use additive migrations; do not change the legacy personal API key storage or regeneration semantics. Register external REST routes in `zproject/urls.py` and document them through Zulip's existing OpenAPI source and API changelog process.

