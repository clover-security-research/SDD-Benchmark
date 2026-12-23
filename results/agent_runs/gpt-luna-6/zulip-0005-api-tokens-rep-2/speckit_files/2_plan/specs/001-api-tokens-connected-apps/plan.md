# Implementation Plan: API Tokens and Connected Apps

**Branch**: `001-api-tokens-connected-apps` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-api-tokens-connected-apps/spec.md`

## Summary

Add separately managed, scoped credentials without changing the legacy `UserProfile.api_key`. Resolve both credential kinds through Zulip's common API-key authentication path, attach token scope and channel-limit context to authenticated requests, and enforce those limits against the owner's current permissions at every relevant HTTP and real-time event boundary. Add token, connected-app, request, and activity persistence; action-layer lifecycle operations; organization policy and server feature gating; browser settings and approval surfaces; and scheduled rotation, expiry, reminders, and cleanup work. The API contract remains compatible with existing clients and is documented in the project's OpenAPI and API changelog formats during implementation.

## Technical Context

**Language/Version**: Python 3.10+ per `pyproject.toml` (run the repository-provisioned interpreter), TypeScript for web app, HTML/Handlebars templates.

**Primary Dependencies**: Django, Zulip's existing REST API/decorator framework, PostgreSQL, existing queue and worker infrastructure, TypeScript web application.

**Storage**: PostgreSQL models and migrations in `zerver/models/` and `zerver/migrations/`; server settings for the default-off rollout gate.

**Testing**: Django backend tests under `zerver/tests/`, Node tests under `web/tests/`, and Puppeteer end-to-end tests under `web/e2e-tests/`; use repository lint and test tools for touched paths.

**Target Platform**: Zulip server deployments on supported Linux environments; browser UI served by the server.

**Project Type**: Existing Django web service and TypeScript web application.

**Performance Goals**: Keep legacy API-key authentication behavior and request cost unchanged. Resolve token credentials with an indexed digest lookup; revocation and expiry must take effect on the next authenticated request. Usage logging must be sampled to at most one record per token and normalized endpoint per hour as required by the spec.

**Constraints**: The API key remains supported independently. Token grants are always intersected with live user permissions. Channel limits must cover HTTP message access and real-time delivery and exclude direct messages. One-time secrets must not be persisted in plaintext. Approval, claim, rotation, and revocation transitions must be transactionally safe under concurrent requests. API additions must follow Zulip's compatibility, OpenAPI, changelog, and API design approval practices.

**Scale/Scope**: Existing Zulip organization scale; 50 active tokens per human account and 10 per bot. The spec does not define a numeric request-volume or latency target, so use the current API service envelope and avoid unindexed authentication or per-request scans.

## Constitution Check

The feature's `.specify/memory/constitution.md` contains only the unfilled Spec Kit template placeholders, so it establishes no ratified project-specific gates. For this plan, apply the supplied repository `AGENTS.md` and Zulip engineering guidance in `docs/subsystems/directory-structure.md`, `docs/processes/api-design.md`, and `api_docs/api-keys.md`.

| Gate | Status | Plan evidence |
| --- | --- | --- |
| Preserve compatibility | PASS | Keep `UserProfile.api_key` and its regeneration flow independent; add credential resolution as a compatible authentication extension. |
| Authorization and security | PASS | Store only digests for active credentials; fail closed on scope mapping; intersect grants with current account access; include event delivery, webhook authentication, revocation, expiry, and secure outbound delivery in the design. |
| Zulip architecture | PASS | Use Django models/migrations, action functions for writes, views for endpoints, existing worker/queue patterns for scheduled and deferred work, and current web settings sections. |
| API documentation and approval | PASS WITH IMPLEMENTATION GATE | The draft contract is in `contracts/rest-api.md`; implementation must update `zerver/openapi/zulip.yaml` and API changelog artifacts and obtain the API design review required by `docs/processes/api-design.md`. |
| Verification and maintainability | PASS | Plan targeted backend, frontend, auth/event, and lifecycle tests alongside implementation; keep token-specific activity separate where existing audit-log fields cannot meet retention and sampling requirements. |

No constitution violations are identified. The initial contract and authorization decisions are design inputs; the API design review remains an implementation prerequisite, not an unresolved plan clarification.

## Project Structure

### Documentation (this feature)

```text
specs/001-api-tokens-connected-apps/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── rest-api.md
└── tasks.md                 # Produced by the separate speckit-tasks step
```

### Source Code (repository root)

```text
zerver/
├── models/                  # API token, app connection, request, activity and realm policy models
├── migrations/              # Schema and index migrations
├── actions/                 # Transactional create/update/approve/claim/rotate/revoke operations
├── views/                   # User token, app request, approval, and organization administration APIs
├── lib/                     # Credential resolution, scope checks, channel-limit helpers, and policy logic
├── worker/                  # Rotation delivery and lifecycle processing
├── management/commands/     # Scheduled expiry, reminders, retry, and retention processing as appropriate
├── templates/zerver/emails/ # Receipts, reminders, and failure notifications
└── tests/                   # Model, view, auth, event, worker, and lifecycle tests
web/
├── src/                     # Account Connected apps and organization token policy/inventory UI
├── templates/settings/      # Settings and approval templates
├── tests/                   # Frontend unit tests
└── e2e-tests/               # Browser approval and management flows
zproject/
├── default_settings.py      # Default-off server feature setting
└── urls.py                  # New API and browser approval route registration
zerver/openapi/zulip.yaml    # Public REST contract updates
api_docs/                    # User-facing API documentation and double-entry changelog
```

**Structure Decision**: Extend the existing single Zulip Django/web application. Keep persistence and writes in `zerver/models/` and `zerver/actions/`, put API and approval handling in `zerver/views/`, and add authorization helpers under `zerver/lib/`. The owner-facing token UI belongs with account settings; organization policy and inventory belong with organization settings. Scheduled work follows current management-command/worker conventions. These locations match existing API-key management, account settings, organization settings, and worker patterns.

## Complexity Tracking

No constitution violations require an exception. The separate token activity record is justified by FR-022/024's endpoint and IP sampling, 90-day use retention, and distinct deletion rules, which do not fit the existing general-purpose realm audit log cleanly.

## Design Decisions to Carry into Implementation

- Treat organization role cutoffs as the beta approver policy, using Zulip's existing role/system-group semantics rather than introducing a second arbitrary group-permission framework. Default the approver cutoff to administrators; expose the configured policy through organization settings.
- Treat a token's channel list as an authorization ceiling for all channel-resource operations and event delivery. A limited token cannot access direct messages; a channel-scoped operation outside its selected channel set is denied. An unrestricted token still has only its declared scopes and the user's live access.
- Keep token authentication request-scoped and avoid long-lived positive credential caches, so rotation and revocation apply immediately without changing legacy key caching.
- Generate high-entropy opaque token strings and persist only a one-way digest. For the 24-hour prior-secret overlap, retain both digests with a validity deadline. For an app claim or signed rotation delivery that must disclose a newly generated secret later, use a short-lived encrypted delivery envelope and destroy it after successful one-time delivery; never put secrets in logs or activity rows.
- Make app request mutation, approval, credential creation, and claim transitions atomic. Use an opaque request identifier plus a separate high-entropy app-held secret whose digest is stored server-side. Browser approval requires a signed-in user and normal CSRF protection; app polling/claim uses the app-held secret. Enforce one-time claim with a database-locked state transition.
- Treat a rotation destination as an outbound security boundary: require HTTPS, validate and revalidate destinations against private/link-local targets, constrain redirects, sign request bodies, bound response size/time, and persist retry state. This prevents the required callback from becoming an SSRF path.
- Use an explicit fail-closed scope-to-operation map. Ensure it covers all API endpoints and subpaths represented in the scope catalog; test messages, search/history, uploads, channel management, users, organization management, incoming webhooks, and real-time events. Existing key-authenticated requests bypass token-only checks.
- Use atomic counters/unique constraints for active-token limits and sampled activity, and row locks or compare-and-set state changes for claim/rotation so concurrent workers cannot issue multiple active replacements or disclose a credential twice.
