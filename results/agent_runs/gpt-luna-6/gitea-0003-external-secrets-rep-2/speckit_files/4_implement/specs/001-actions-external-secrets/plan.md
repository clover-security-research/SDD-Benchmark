# Implementation Plan: Actions External Secrets

**Branch**: `001-actions-external-secrets` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-actions-external-secrets/spec.md`

## Summary

Add server-side secret brokering for Gitea Actions. Organization owners manage Vault and AWS Secrets Manager connections and repository/environment policies through the existing organization settings and API patterns. When Gitea assembles a runner task, it validates each declared external reference, resolves the requested value, and adds it only to that job's `Task.Secrets` payload. Provider credentials stay encrypted at rest, resolved values stay out of persistent storage, and provider requests use Gitea's outbound egress policy. Job-scoped provider identities carry repository/environment attribution; external access is denied for fork pull requests and while the instance feature is disabled.

## Technical Context

**Language/Version**: Go 1.27; server-rendered Go templates for organization settings UI.

**Primary Dependencies**: Existing XORM models and migrations, `modules/secret` encryption, `modules/egress/policy` HTTP transport, existing Actions workflow parser and runner task API; AWS SDK for Go v2 for Secrets Manager and STS. Vault integration uses its HTTP API through Go's `net/http` to avoid an additional provider client dependency.

**Storage**: XORM-backed connection, repository/environment policy, audit, and lease metadata. Encrypt provider authentication material and opaque lease handles with the existing Gitea secret key. Never persist resolved values; keep only eligible non-leased values in a bounded in-memory cache.

**Testing**: Go unit tests alongside provider, policy, and workflow parsing code; SQLite integration coverage for model, migration, authorization, and job task assembly; UI/API coverage following existing Gitea conventions. Validation commands are in [quickstart.md](quickstart.md).

**Target Platform**: Gitea 1.29 server deployments with Actions enabled; runners continue receiving the standard Actions task payload.

**Project Type**: Go web service with Go-template administration UI.

**Performance Goals**: Preserve the specified 60-second default maximum cache lifetime. Perform authorization on every job request, including cache hits. Bound provider calls with request timeouts; no separate throughput target is specified.

**Constraints**: Feature flag disabled by default; deny fork pull request jobs; evaluate supported workflow expressions before provider access; provider policy remains authoritative for readable paths; all backend traffic passes instance egress policy; latest-value resolution only; no secret values in logs, audit events, job summaries, or persistent Actions secret/task storage.

**Scale/Scope**: Organization-owned connections for two initial providers (HashiCorp Vault and AWS Secrets Manager), selected or organization-wide repository access, optional environment restrictions, and per-job leases/passthrough.

## Design Outline

1. Parse `jobs.<job_id>.external-secrets` during workflow validation. Reject unknown fields, reserved/colliding aliases, unsupported expression contexts, explicit versions, and passthrough on more than one connection per job.
2. During runner task assembly, fail closed if the instance flag is off or the run is a fork pull request. Evaluate the reference, load the organization connection, and authorize repository and environment before any cache or provider operation.
3. Use provider adapters through the egress-policy transport. Vault connections store an encrypted least-privilege token that can create short-lived child tokens with repository/environment audit metadata. AWS connections configure a role ARN and use the server's AWS credential chain or encrypted source credentials to assume that role with repository/environment session tags. Provider-side path permissions remain authoritative.
4. Resolve only requested keys for the concrete runner job and merge values into its `Task.Secrets` payload. Keep existing Gitea-managed secret retrieval and reusable-workflow forwarding unchanged; reusable workflow jobs resolve their own declarations using their input values. Ensure external values receive the same log masking as existing Actions secrets; do not write them to a secret/task/job row.
5. Cache only successful non-leased values in memory under `(connection, evaluated path, key)` for the configured TTL (default 60 seconds). Re-check policy on cache hits, evict on connection/policy changes, and never return an expired or known-invalidated value.
6. Persist only encrypted lease/token handles and lifecycle metadata per job. Renew while the job is active, release on completion, and attempt revocation/release on cancellation, deletion, or known invalidation where the provider supports it. Record safe resolution metadata in audit events and expose a values-free reference list in the Actions job summary.
7. Add `[actions] EXTERNAL_SECRETS_ENABLED = false` and `[actions] EXTERNAL_SECRETS_CACHE_TTL = 60s`; document both in `custom/conf/app.example.ini` and update the external Gitea configuration cheat sheet in its required companion PR. Run periodic connection health checks and abandoned-lease cleanup through the existing cron registration patterns.

## Constitution Check

The checked-in `.specify/memory/constitution.md` still contains example placeholders and defines no ratified principles or project gates. The following gates are therefore derived from this feature's requirements and verified repository conventions.

| Gate | Pre-research | Post-design |
|---|---|---|
| Use the existing Go/XORM, Actions task, organization UI/API, and migration conventions | Pass | Pass |
| Default off; authorize before provider access and delivery; deny fork PR external access | Pass | Pass |
| Encrypt provider credentials and lease handles; do not persist resolved values | Pass | Pass |
| Enforce outbound network policy for all provider requests | Pass | Pass |
| Preserve Gitea-managed Actions secret behavior and reusable-workflow scoping | Pass | Pass |
| Add only the provider boundaries required for Vault and AWS support | Pass | Pass; adapters and separate lease state are required by the two provider protocols and job lifecycle |

No constitution violations or unresolved design clarifications remain.

## Project Structure

### Documentation (this feature)

```text
specs/001-actions-external-secrets/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── workflow-reference.md
    └── organization-api.md
```

### Source Code (repository root)

```text
models/actions/                         # connection, policy, and per-job lease models
modelmigration/v29/                     # schema migration for backend and lease records
modules/actions/jobparser/              # parse and validate external-secrets job syntax
modules/actions/secretprovider/         # provider interface and Vault/AWS adapters
services/actions/                       # policy checks, resolution/cache, lease lifecycle
services/actions/task.go                # merge approved values into runner task payload
services/audit/                         # safe connection and resolution audit events
services/cron/                          # periodic health checks and abandoned lease cleanup
routers/web/org/                        # owner-only connection and policy handlers
routers/api/v1/org/action.go             # organization API contract and owner checks
modules/structs/ and routers/api/v1/swagger/ # request/response DTOs and Swagger registration
templates/org/settings/                 # connection and policy templates
modules/setting/actions.go              # instance feature flag and cache maximum
custom/conf/app.example.ini             # documented Actions options
```

**Structure Decision**: Keep management and authorization in the existing service/model layers. Provider clients live under `modules/actions/secretprovider`, and `services/actions` coordinates them during runner task construction. This keeps provider-specific HTTP details out of routers and models while reusing existing Actions secret scoping. Add a migration in the v29 sequence for connection/policy and lease records, and register the new models for normal schema synchronization.

## Complexity Tracking

| Addition | Why needed | Simpler alternative rejected because |
|---|---|---|
| Provider adapter boundary for Vault and AWS | Both providers have distinct auth, response, latest-version, and lease semantics. | A single provider-specific resolver would couple task assembly to both protocols and make the second backend harder to validate independently. |
| Per-job lease metadata | Vault dynamic credentials and passthrough need renewal/revocation through job completion and across server restarts. | Keeping lease handles only in process memory loses cleanup state in multi-process deployments or after restart. |
