# Implementation Plan: External Secrets for Actions

**Branch**: `001-external-secrets-actions` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-external-secrets-actions/spec.md`

## Summary

Add organization-owned connections to HashiCorp Vault and AWS Secrets Manager, resolve explicit job-level external secret declarations when Gitea assembles an Actions runner task, and deliver only authorized values through the existing Actions secret payload. Use Gitea's Actions OIDC issuer for per-job provider identity, apply organization repository/environment policy before every read (including cache hits), and route all provider requests through the instance egress policy. Store connection and resolution metadata in new model records, record auditable events without values, and show a Gitea-generated reference list in each job summary.

## Technical Context

**Language/Version**: Go 1.27 (go.mod); TypeScript 6 / Vue 3.5 where interactive UI is needed; prefer Go templates and existing form handling for organization settings.

**Primary Dependencies**: Existing Gitea Actions job parser, OIDC issuer and runner task APIs; XORM models and migration system; `modules/egress` policy and `net/http`; AWS SDK for Go v2 for AWS STS and Secrets Manager API calls, configured to use only the Gitea-minted web identity and never ambient instance credentials; direct HTTP API integration for Vault. Do not add a Vault SDK unless implementation research identifies a concrete gap.

**Storage**: SQL through XORM on supported Gitea databases. Add connection, repository/environment policy, resolution-reference, and lease records. Reuse the existing audit event store. Cache resolved values in bounded process memory for the 60-second default TTL; store a connection generation in SQL so any process drops stale entries after a connection or known invalidation update.

**Testing**: Go unit tests beside provider, model, and Actions resolver code; SQLite integration tests in `tests/integration`; focused UI/e2e coverage for organization owner management and policy enforcement. Use provider simulators or `httptest` for provider protocol tests.

**Target Platform**: Self-hosted Gitea server and Actions runner deployments supported by this repository, across SQLite, MySQL, PostgreSQL, and MSSQL.

**Project Type**: Go web application with Go HTML templates and Vue/TypeScript feature modules.

**Performance Goals**: Resolve only declared references and make at most one provider read per uncached reference. Reuse a valid cached value for up to 60 seconds after reauthorizing the request. Bound provider calls by request cancellation and a finite HTTP timeout; no numeric latency target is defined by the specification.

**Constraints**: Disabled by default; fork pull-request jobs, including `pull_request_target` jobs originating from forks, never receive external values or passthrough credentials. Deny on malformed requests, policy mismatch, provider error, or egress rejection. Never log, audit, summarize, or persist resolved values. Provider authentication uses short-lived job identity; reusable backend credentials are not stored. Encrypt any ephemeral Vault auth handle retained for lease renewal/release. The instance's `[security]` egress policy applies to every endpoint, redirect, and dial. Connection health means endpoint reachability and does not certify access to every secret path.

**Scale/Scope**: Organization-scoped connections; two initial providers (Vault and AWS Secrets Manager); only the path/key explicitly declared by each job; default 60-second cache; one feature-specific instance flag.

## Constitution Check

The checked-in constitution contains only template placeholders and no ratified principles, constraints, or gates. No constitution-defined gate applies. The design follows the repository's documented dependency direction, XORM model/migration conventions, existing Actions job assembly, API/Swagger conventions, and Go-template-first frontend guidance.

**Initial gate**: PASS — no project-specific constitution rules are defined.

## Project Structure

### Documentation (this feature)

```text
specs/001-external-secrets-actions/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── organization-connections.yaml
    └── workflow-declarations.md
```

### Source Code (repository root)

```text
modules/actions/jobparser/              # Parse and validate job external-secrets declarations
modules/setting/actions.go              # Disabled-by-default feature setting
models/external_secret/                 # Connection, policy, resolution and lease persistence
models/actions/                         # Task/job context and lifecycle integration
models/audit/                            # Resolution and connection audit event types
services/external_secrets/               # Authorization, cache, provider adapters, leases and health checks
services/actions/                        # Job identity and runner task assembly integration
services/cron/                           # Connection health and lease renewal/release workers
routers/api/v1/org/                      # Owner-only connection management API
routers/web/org/                         # Organization settings handlers
routers/web/repo/actions/                # Job summary reference section
modules/structs/                         # API request and response structs
routers/api/v1/swagger/                   # Swagger registration
templates/org/settings/                   # Server-rendered connection and policy UI
templates/repo/actions/                   # Gitea-generated job summary section
options/locale/locale_en-US.json          # New UI strings
custom/conf/app.example.ini              # [actions] external-secrets flag
modelmigration/v29/                       # New migration, registered in modelmigration/migrations.go
tests/integration/                        # Persistence, route permissions and Actions delivery coverage
```

**Structure Decision**: Extend Gitea's existing Go application layers. Keep persistence under a focused `models/external_secret` package and provider/orchestration logic under `services/external_secrets`; adapt Actions parsing and task assembly at their existing boundaries. Use the existing server-rendered organization settings pattern and add no separate frontend application.

## Design Decisions

- Add a job-level `external-secrets` mapping. Each alias declares `connection`, `path` and `key` in `value` mode, or `connection` and `mode: passthrough` for direct provider access. Expand only supported server-known `github` and `inputs` expressions in `path`; validate the expanded provider path before any read. Deliver resolved aliases through the existing runner `Task.Secrets` map.
- Use Gitea's Actions OIDC signing keys and job claims to mint an internal token for the active job and provider audience only after Gitea's own connection/repository/environment checks pass. Add the job environment to signed claims so Vault JWT role claims and AWS role trust policies can distinguish repository and environment. Vault uses JWT login; AWS assumes the configured role with web identity and adds repository/environment session tags. Keep the internal token out of the runner payload and do not change the public `id-token` permission contract. Configure the AWS SDK to reject ambient instance/environment credentials. Never use an organization-wide shared read identity.
- Store non-secret connection metadata (provider, endpoint/region, auth mount/role/audience, status, generation) and normalized repository/environment grants. Initial authentication is federation-only, so a reusable provider token is neither needed nor stored. Provider health checks test reachability; job-scoped reads prove provider authorization.
- Authorize repository, environment, job type, and connection status before consulting cache or provider. Cache by connection generation, normalized path, and key; a cache hit still passes through policy checks. Recheck connection generation and authorization after provider calls before returning values, and discard results if policy changed during resolution. Known invalidation increments generation. A TTL expiry forces a fresh backend read.
- Use the existing `modules/egress.NewSecurityPolicy` transport for provider traffic. Require HTTPS, do not follow redirects to an unchecked host, and reject unsupported schemes or unsafe endpoint changes.
- Persist lease metadata separately from resolved values. Protect lease identifiers with authenticated encryption derived from Gitea's configured secret key. Renew only provider-issued renewable leases while the job is active, release them on task completion/cancellation, and let the existing abandoned-job cleanup path trigger release after recovery. AWS Secrets Manager value reads do not create leases; AWS passthrough credentials use the provider's temporary credential expiry.
- Record connection/policy changes and resolution outcomes through structured audit events with connection, path/key, cache result, lease use, repository/environment, job and outcome metadata. Keep values and credentials out. Render the per-job resolved-reference list from server-owned resolution records, not runner-supplied Markdown.
- Add `[actions] EXTERNAL_SECRETS_ENABLED = false`. Feature-off behavior rejects declarations before any provider call. The connection and policy API is owner-only even where existing organization Actions APIs permit managers.

## Complexity Tracking

No constitution gate is violated. Two provider adapters and a distinct connection/policy model are required by the initial provider set and organization scoping. No additional framework, service, or database abstraction is introduced.

## Phase 0: Research

See [research.md](research.md). It resolves provider authentication, workflow syntax, cache/invalidation, egress, audit, and integration choices using current repository patterns and official GitHub, GitLab, HashiCorp, and AWS documentation.

## Phase 1: Design & Contracts

- [data-model.md](data-model.md) defines persisted and runtime entities, relationships, validation, and lifecycle transitions.
- [contracts/organization-connections.yaml](contracts/organization-connections.yaml) defines the organization connection management API using the repository's Swagger 2.0 convention.
- [contracts/workflow-declarations.md](contracts/workflow-declarations.md) defines the workflow declaration syntax and resolution behavior.
- [quickstart.md](quickstart.md) gives end-to-end validation scenarios for an implemented feature.

**Post-design gate**: PASS — no ratified constitution gates exist; repository constraints remain represented in the design.
