# Implementation Plan: API Tokens and Connected Apps

**Branch**: `001-api-tokens-connected-apps` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-api-tokens-connected-apps/spec.md`

## Summary

Add organization-scoped, individually revocable API credentials and connected-app authorization while leaving existing `UserProfile.api_key` behavior intact. Resolve both legacy and scoped credentials in Zulip's shared API authentication path, then apply token scopes and optional channel limits as an additional restriction on the owner's current permissions. Add transactional request/approval/claim state, self-service and administrator controls, durable expiry/rotation/reminder work, and per-credential activity records. The app request and claim interfaces are documented in [contracts/connected-apps-api.md](contracts/connected-apps-api.md).

## Technical Context

**Language/Version**: Python 3.10+ (repository requirement), TypeScript for the web app.

**Primary Dependencies**: Django 5.2, Zulip's typed endpoint/decorator layer, existing Django ORM and migrations, PostgreSQL, RabbitMQ workers, and the existing web settings modules.

**Storage**: PostgreSQL models and migrations under `zerver/models/` and `zerver/migrations/`; store only one-way digests for API and claim credentials. Encrypt the rotation signing secret and any pending replacement secret needed for delivery retries with a server-managed encryption key.

**Testing**: Backend tests with `./tools/test-backend`; frontend unit tests with `./tools/test-js-with-node`; browser tests for settings flows with the existing `web/e2e-tests/` tooling. API schemas belong in `zerver/openapi/zulip.yaml` and API documentation.

**Target Platform**: Self-hosted and hosted Zulip Django server, web app, and existing API clients/integrations.

**Project Type**: Django web service with a TypeScript web application.

**Performance Goals**: The spec gives no latency or throughput target. Keep credential resolution to a bounded indexed digest lookup and avoid permission checks that scale with unrelated organization credentials. Define and measure an auth-path budget during implementation.

**Constraints**: All token checks must be additive to the owner's current Zulip access; missing scope mappings must deny scoped-token use; expiry and revocation must take effect at authentication time. Existing Full access keys, their cache behavior, mobile authentication, and push-device behavior must remain unchanged. All schema changes must be additive and safe for rolling deploys. Token secrets, claim secrets, callback signing secrets, and authorization headers must not enter logs.

**Scale/Scope**: Up to 50 active personal tokens per user and 10 per bot, plus organization-specific app requests and connections. Activity is retained for 90 days; revoked personal/bot token records are retained for 30 days. No total organization or traffic scale is specified.

## Constitution Check

The repository's `.specify/memory/constitution.md` contains only unfilled template placeholders, so it establishes no ratified principles or enforceable gates. The applicable repository guidance in `AGENTS.md` requires understanding existing patterns, secure authorization, focused tests, additive migration discipline, and preserving current behavior.

**Pre-design gate**: Pass with a security review condition for implementation. The feature changes credential authentication and includes user-controlled HTTPS delivery; implementation must receive focused review of scope coverage, request-state races, and outbound request protections. Product scope and lifecycle requirements are specified sufficiently for this technical plan; where callback redirect behavior was unspecified, this plan chooses no redirects.

**Post-design gate**: Pass. The design preserves the legacy key path, uses explicit default-deny scope enforcement for new credentials, commits state changes transactionally, and uses durable jobs for delayed actions. It requires new models/migrations and changes across auth, API, settings, and worker subsystems; that breadth is intrinsic to the feature and is recorded in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-api-tokens-connected-apps/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── connected-apps-api.md
└── spec.md
```

### Source Code (repository root)

```text
zerver/
├── models/api_tokens.py                 # tokens, app requests/connections, activity, deliveries
├── models/realms.py                     # organization token policy fields/settings
├── actions/api_tokens.py                # atomic token, request, approval, rotation, audit writes
├── views/api_tokens.py                  # session and API endpoints
├── decorator.py                         # shared credential resolution and scoped-token context
├── lib/api_tokens.py                    # digest lookup, scope/channel enforcement, expiry helpers
├── worker/                              # retryable callback delivery and lifecycle work
├── migrations/                          # additive schema changes
└── tests/test_api_tokens.py             # backend behavior and auth-boundary tests
web/
├── src/settings_api_tokens.ts           # self-service token and connected-app UI
├── src/settings_org.ts                  # organization policy and credential inventory integration
├── templates/                           # settings markup, following existing settings structure
└── e2e-tests/                            # browser coverage for settings/approval flows
zerver/openapi/zulip.yaml                # public app request/claim contract
api_docs/                                # endpoint and API key/token documentation
```

**Structure Decision**: Use Zulip's existing Django monolith and web app. Put credential lifecycle writes in `zerver/actions/`, typed endpoints in `zerver/views/`, and shared authentication/policy enforcement in the existing decorator and library layers. Keep this feature's models in a dedicated module and register them through `zerver/models/__init__.py`. Use existing realm permission-group and settings conventions for organization policy, and existing worker/management-command patterns for durable delivery and cleanup. The paths above are proposed integration points; implementation should split or consolidate only to match established local patterns.

