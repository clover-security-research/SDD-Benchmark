# Implementation Plan: API Tokens & Connected Apps

**Branch**: `001-api-tokens-connected-apps` (spec directory name; no git branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-api-tokens-connected-apps/spec.md`

**Note**: This plan was produced by the `/speckit-plan` workflow. Design artifacts: [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md).

## Summary

Add scoped, channel-limited, expiring API tokens and a one-click connection flow
for apps, on top of Zulip's existing API key authentication.

The technical approach is to keep the Full access key path unchanged and add a
token path inside the one function that authenticates every API request,
`validate_api_key` in `zerver/decorator.py`. A token's secret is `zt_` plus 40
random characters, stored only as a SHA-256 hash. Each authenticated endpoint
declares the scope it needs, and an endpoint that declares none is refused to
tokens, enforced by a test that walks every endpoint. Channel limits are enforced
in the message read, search, send and real-time narrow paths. An app's connection
request is a row that an approver or the requester approves; the token's secret
is minted at the first check after approval, so it never exists in plaintext at
rest. Rotation and retries are deferred work, and hook calls go through the
existing `OutgoingSession`. Full rationale and alternatives are in
[research.md](research.md).

## Technical Context

**Language/Version**: Python (Django, as provisioned by `tools/provision`) for the server; TypeScript for the web app (`web/src`).

**Primary Dependencies**: Django and its ORM (`zerver/models`, `zerver/actions`); the Tornado-based real-time events system (`zerver/tornado`, `zerver/lib/events.py`, `zerver/lib/narrow_predicate.py`); the deferred-work queue (`zerver/worker/deferred_work.py`); `OutgoingSession` (`zerver/lib/outgoing_http.py`); `send_email` (`zerver/lib/send_email.py`); `internal_send_private_message` for Notification Bot messages. `cryptography` for encrypting two recoverable values (research R8) is **to be verified** in the provisioned environment before use; no encryption helper exists in the repository today.

**Storage**: PostgreSQL, through Django migrations. Three new tables (`ApiToken`, `ConnectionRequest`, `ApiTokenActivityEvent`) with their scope and channel link tables, plus new `Realm` columns. See [data-model.md](data-model.md).

**Testing**: Zulip's Django test framework (`./tools/test-backend`, run per test module) for backend behavior; `./tools/test-js-with-node` for frontend logic; `./tools/lint` (includes mypy); the `visual-test` skill for UI changes. The existing API key, auth, decorator, rate-limit, bot and settings test modules must pass unmodified (SC-008).

**Target Platform**: Linux server (Zulip Cloud and self-hosted). Web app in modern browsers. Mobile apps and the terminal client are compatibility targets only (FR-064); the connect screen opens in the browser (spec Assumptions).

**Project Type**: Web service (Zulip server) with a single-page web app and public REST API. A monolithic Django project, not separate frontend and backend services.

**Performance Goals**: No measurable added latency for Full access key requests. Token requests add one indexed lookup by secret hash. Activity writes are sampled to at most one `api_call` row per token per 5 minutes (research R15). Rotation and delivery run in the background and do not block requests.

**Constraints**: Secrets are shown once and never stored in plaintext (FR-007). Revocation and expiry take effect on the next request (FR-050, FR-023). A token must never exceed what its user can do (FR-005). No direct message may reach a channel-limited token (FR-021, SC-003). Every migration must be safe while the previous release's code runs (`docs/subsystems/schema-migrations.md`). Rotation hooks are HTTPS only, have a 10-second timeout and are retried for about 2 hours (FR-039, FR-042, FR-043). The operator switch disables creation without touching existing keys (FR-060).

**Scale/Scope**: Up to 50 active tokens per user and 10 per bot (FR-003). Anonymous connection requests are rate limited and capped per organization (research R7). The rate of rotation and hook deliveries is bounded by the number of tokens with rotation on. Scope is the nine beta scopes (FR-011), one organization per connection, no public app directory and no third-party OAuth (spec Assumptions).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The project constitution at `.specify/memory/constitution.md` is still the unfilled template: it has placeholder principles and no ratified rules. No constitutional gate can be checked against it. In its place, the gates below are taken from the repository's governing guidance in `AGENTS.md` and `CONTRIBUTING.md`, and are recorded here so the result is visible.

| Gate | Source | Status |
|---|---|---|
| The spec has no unresolved clarification markers | spec checklist (`checklists/requirements.md`) | **Pass**. The checklist reports none. |
| Work is understood before design (existing code, docs, patterns) | AGENTS.md, "Understand Before Coding" | **Pass**. Authentication, models, realm settings, outgoing HTTP, deferred work, narrow filtering, migrations and docs were read before design. Items still to confirm are listed under "Verify during implementation" in research.md. |
| Security-sensitive changes are recommended for discussion before proceeding | AGENTS.md, "When to Pause and Discuss" | **Flagged, not blocking planning.** This is security-sensitive (authentication, secrets, outbound HTTP, approvals). The spec already requires security-team approval of the rotation hook and private-network delivery before beta (spec Assumptions). Research R10 records this. The plan does not depend on that approval for the earlier phases. |
| Database migrations follow the expand-only, online-safe rules | AGENTS.md; `docs/subsystems/schema-migrations.md` | **Pass by design**. [data-model.md](data-model.md) "Migration plan" makes every change additive. |
| Public API changes are documented with the double-entry changelog | AGENTS.md; `.claude/rules/api-changelog.md` | **Planned**. Each new endpoint gets an OpenAPI entry and changelog entries. See research R17. |
| Each change is a minimal, coherent commit, tested independently | AGENTS.md, "Commit Discipline" | **Planned**. The task breakdown in `tasks.md` (not produced here) must follow it. |
| User-facing changes have help center and visual verification | AGENTS.md; `docs/documentation/helpcenter.md`; `.claude/rules/ui-testing.md` | **Planned**. See research R16 and R17. |

**Post-design re-check**: Passes on the same terms. The data model is additive,
the API contracts declare their scopes and error behavior, and each open item is
either resolved in research.md or marked as a verification step during
implementation. The one item that could block a later phase is the `cryptography`
dependency decision (research R8): if it is not available, that must be raised
with the maintainers before the rotation phase begins.

## Project Structure

### Documentation (this feature)

```text
specs/001-api-tokens-connected-apps/
├── spec.md              # Feature specification (/speckit-specify, /speckit-clarify)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── tokens-api.md
│   ├── connection-requests-api.md
│   └── rotation-hook.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks; not created by /speckit-plan)
```

### Source Code (repository root)

Zulip is a single Django project with a TypeScript web app, so the layout below
is a monolith with a frontend part. Paths are the existing ones, and new files
are marked `(new)`.

```text
zerver/
├── decorator.py                  # validate_api_key: token routing (R3); required_scope on the REST decorators (R4)
├── lib/
│   ├── utils.py                  # has_token_format, token secret generation next to has_api_key_format (R2)
│   ├── api_tokens.py             # (new) token resolution, effective access, scope and channel checks, expiry (R1, R12)
│   ├── connection_requests.py    # (new) request state machine, claim, check secret (R5, R6, R7)
│   ├── api_token_rotation.py     # (new) rotation, signing, hook delivery and retry schedule (R8, R9)
│   ├── api_token_crypto.py       # (new) encryption of recoverable values (R8), if cryptography is confirmed
│   ├── narrow.py                 # channel limit and DM exclusion for message reads and search (R11)
│   ├── narrow_predicate.py       # channel restriction for token event queues (R11)
│   ├── events.py                 # token-restricted event registration (R11)
│   ├── rate_limiter.py           # new domain for anonymous connection requests (R7)
│   └── send_email.py             # reuse; new email templates for receipts and expiry reminders (FR-061, FR-062)
├── actions/
│   ├── api_tokens.py             # (new) create, rename, change scopes or channels, rotate, revoke, disconnect (FR-010, FR-046, FR-047)
│   ├── connection_requests.py    # (new) start, edit, connect, ask admin, approve, decline, claim (FR-025 to FR-038)
│   ├── user_settings.py          # do_change_password revokes tokens (FR-048); do_regenerate_api_key unchanged
│   ├── users.py                  # do_deactivate_user revokes tokens (FR-048)
│   └── realm_settings.py         # max lifetime and approval setting changes (FR-049, FR-057)
├── models/
│   ├── api_tokens.py             # (new) ApiToken, ApiTokenScope, ApiTokenChannel, ApiTokenActivityEvent
│   ├── connection_requests.py    # (new) ConnectionRequest
│   └── realms.py                 # new GroupPermissionSetting fields and max lifetime columns (R13, R12)
├── views/
│   ├── api_tokens.py             # (new) /json/api_tokens*, /json/admin/api_tokens*, /api/v1/tokens/me
│   ├── connection_requests.py    # (new) /api/v1/connection_requests*, /json/connection_requests*, /connect/<id>
│   └── message_fetch.py          # channel limit applied before query (R11)
├── worker/
│   └── deferred_work.py          # rotation, delivery retries, expiry reminders, cleanup of revoked rows (R9, FR-055)
├── migrations/
│   └── 0819_*.py ... (new)       # expand-only migrations (data-model.md "Migration plan")
├── openapi/
│   └── zulip.yaml                # new endpoints and changelog entries
└── tests/
    ├── test_api_tokens.py                  # (new) creation, limits, show-once, scopes, lifecycle
    ├── test_api_token_channel_limits.py    # (new) reads, search, sends, events, DM exclusion (SC-003)
    ├── test_connection_requests.py         # (new) states, claim exactly once, expiry, approval (User Stories 3 and 4)
    ├── test_api_token_rotation.py          # (new) rotation, overlap, retries, signing, test delivery
    ├── test_api_token_scope_coverage.py    # (new) every REST endpoint declares a scope or is full-access only (R4)
    └── (existing) test_decorators.py, test_auth_backends.py, test_rate_limiter.py,
                   test_bots.py, test_settings.py            # must pass unmodified (SC-008)

web/src/
├── settings_account.ts           # "Connected apps" section next to the Full access key (R16)
├── settings_api_tokens.ts        # (new) token list, create, rotate, revoke, activity (R16)
├── settings_connection_requests.ts  # (new) Requests tab for approvers (R16)
├── admin.ts                      # organization API tokens page (R16)
└── user_profile.ts               # lists a user's tokens on the profile (FR-053)

web/templates/
├── settings/                     # (new) templates for the sections above
└── connect/                      # (new) server-rendered connect screen (R16)

starlight_help/src/content/docs/  # (new) help articles: API tokens, Connected apps; Full access key wording (spec Assumptions)
api_docs/                         # authentication page covering tokens (R17)
```

**Structure Decision**: Extend the existing `zerver` Django app and `web/src`
frontend in place, following the existing split of models (`zerver/models`),
business logic (`zerver/actions` for writes, `zerver/lib` for shared checks), views
(`zerver/views`), and tests (`zerver/tests`). No new service, process or package is
introduced. The one new internal boundary is `zerver/lib/api_tokens.py`, which
centralizes the scope and channel checks so that no endpoint re-implements them
(research R4, R11).

## Commit and delivery sequence

Each step below is a candidate for one or more commits in the implementation
phase. Per AGENTS.md, each commit must pass lint and tests on its own. Final
commit boundaries are set in `tasks.md`.

1. Prep, no behavior change: move or name shared helpers (for example, the key
   format check) in their own commit, separate from any change in behavior.
2. Data model and migrations (expand-only), with model tests.
3. Token resolution in `validate_api_key`, behind the server operator switch
   (off by default), with the legacy path tested unchanged.
4. Scope declarations on REST decorators and the coverage test (R4). Lands before any token can be issued.
5. Channel limits in read, search, send and event paths (R11), with the SC-003 tests.
6. Token management API and web settings section.
7. Connection requests: API, connect screen, Requests tab, approval (R5 to R7).
8. Revocation hooks: deactivation, password change, disconnect, the 30-day cleanup (FR-047, FR-048, FR-055).
9. Rotation and hook delivery (R8, R9), gated until the security review in R10 is approved.
10. Administration page, user profile listing, organization settings (R13).
11. Expiry reminders and receipts (FR-061, FR-062), help center and API documentation.

Steps 9 and 10 hold back until the security review is approved. Steps 1 to 8 can
ship behind the operator switch without rotation.

## Risks and pre-mortem

- **A new endpoint is reachable by tokens without a scope.** Mitigation: the
  fail-closed rule and the coverage test (R4). Revert trigger: none expected, because
  the test fails at build time.
- **A read path bypasses the channel limit** (for example, search, reactions, or a
  topic list). Mitigation: enumerate every content path in step 5 and test each
  one against a channel-limited token (SC-003). This is the highest-risk area.
- **The legacy key path is changed by accident.** Mitigation: step 3 keeps the legacy
  branch intact and the existing regression modules run unchanged in CI.
- **The secret is logged or cached by mistake.** Mitigation: only hashes are cached
  and logged; the plaintext appears only in the creation, claim and rotation
  responses.
- **Rotation delivery fails and the owner loses the new secret.** Mitigation: the
  pending secret is kept encrypted through the retry window (R8). After that, the
  owner is told by direct message and can rotate again.
- **The hook is used to reach internal services.** Mitigation: HTTPS only,
  `OutgoingSession` egress control (R10), and the approval screen shows the URL.
  The private-network question goes to the security team before beta.
- **Expiry or revocation is delayed by a cache.** Mitigation: revocation and expiry
  are checked on each request; cached entries are invalidated on change (R3, FR-050).

## Open items carried into implementation

These do not block planning. Each has a named place to be resolved.

- Confirm whether `cryptography` is available in the provisioned environment (R8).
  If not, raise it with the maintainers before step 9.
- Confirm the Smokescreen policy for private addresses (R10). If it blocks private
  ranges, the PRD's private-network requirement conflicts with the existing egress
  control and must return to design review.
- Confirm how group settings restrict changes to administrators or owners (R13).
- Decide the event-type allow-list for token-restricted real-time queues (R11).
- Set the anonymous request rate and the per-realm pending cap (R7).
- Confirm the response-body bound for test deliveries (contracts/rotation-hook.md).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations of the repository guidance were found. Two choices add complexity and are justified here:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Encrypted storage of two values (signing secret and pending rotated secret) (R8) | An HMAC key and a retryable secret cannot be stored as hashes. Retry must resend the same secret. | Plaintext storage exposes forged deliveries on a database read. Dropping retries conflicts with FR-042. |
| Three new tables instead of reusing `RealmAuditLog` (R14, data-model.md) | FR-054 requires token lifecycle events to be recorded separately from the organization audit log. | Mixing them would put high-volume sampled API calls into the organization audit log and break the separation the spec requires. |
