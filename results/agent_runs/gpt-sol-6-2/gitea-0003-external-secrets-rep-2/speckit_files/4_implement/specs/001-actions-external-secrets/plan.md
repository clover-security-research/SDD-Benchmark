# Implementation plan for Actions external secret backends and rotation

**Feature ID** | `001-actions-external-secrets`  
**Checkout** | Detached HEAD at `23836eb610`  
**Date** | 2026-11-27  
**Specification** | [External Secret Backends & Rotation for Actions](spec.md)

## Summary

Add organization-managed Vault and AWS Secrets Manager connections behind the disabled-by-default `[actions] EXTERNAL_SECRETS` setting. Resolve explicit job declarations during runner task preparation using the caller repository, server-approved environment, exact grants, and backend-enforced identity. Deliver values through the authenticated runner task and record sanitized outcomes in Gitea.

## Technical context

| Area | Approach |
| --- | --- |
| Language and UI | Go 1.27 per `go.mod`, existing Go HTML templates, localized labels, existing CSS utilities |
| Dependencies | Existing XORM, Actions parser/evaluator, runner protocol, OIDC primitives, egress, audit and cron. Use AWS SDK v2 for STS and Secrets Manager and a narrow Vault HTTP adapter over Gitea's transport. |
| Storage | Existing supported SQL engines for configuration, environment decisions, and sanitized audit. Encrypt write-only bootstrap credentials with the instance secret key. Keep resolved values, scoped credentials, cache entries and lease handles in memory. |
| Testing | Go unit tests, SQLite integration tests, existing migration validation, and a real runner with disposable Vault and isolated AWS resources |
| Platform and scope | Gitea web/API server and Actions runner. Vault KV v2, Vault renewable dynamic credentials, AWS JSON SecretString with AWSCURRENT, Vault passthrough on managed runners. |
| Performance | Reuse window at most 60 seconds by default, with a live authorization and freshness check on every hit. Verify fewer value reads than jobs in the 20-job case. Release healthy leases within 30 seconds of termination. |
| Constraints | Exact resource authorization, bounded provider calls, fail closed on uncertain authorization or freshness, fork denial before provider work, no values or workload credentials in persistent Gitea records. |

## Constitution check

**Before research** — The constitution file is an unfilled template and contains no ratified gates. Apply the repository's AGENTS instructions and development guides.

**After design** — The plan uses the existing Gitea package boundaries, REST and template conventions, egress controls, migration workflow, integration harness, and audit infrastructure. Environment approval and runner passthrough capability are explicit release dependencies. No constitution violation requires a complexity exception.

## Project structure

| Repository paths | Planned work |
| --- | --- |
| `modules/setting/actions.go`, `custom/conf/app.example.ini`, `modules/egress/` | Feature switch, outbound transport and configuration documentation |
| `models/actions/`, `modelmigration/` | Connections, grants, environment decisions and sanitized reference summaries |
| `modules/actions/jobparser/`, `services/actions/` | Parse declarations, check eligibility, resolve provider values during task claim, and manage lease lifecycle |
| `routers/api/actions/runner/`, `services/cron/tasks_actions.go` | Runner capability checks, task reconciliation, periodic health and lease processing |
| `routers/api/v1/org/action.go`, `routers/api/v1/api.go`, `modules/structs/` | Owner management API, DTOs and generated Swagger |
| `routers/web/org/`, `routers/web/web.go`, `templates/org/settings/`, `options/locale/locale_en-US.json` | Organization settings and audit navigation |
| `tests/integration/` | Authorization, lifecycle, compatibility, API and runner coverage |

The design artifacts are [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

## Delivery design

1. Add the owner management and health surfaces with shared service-level validation. Use atomic connection/grant updates, audit the actor, and discard probe results when the connection revision has changed.
2. Extend the authoritative job parser and reusable-workflow expansion to carry unresolved declarations to the executable leaf. Establish environment eligibility before runner pickup. In `PickTask`, resolve after the existing claim transaction and before sending `Task.Secrets`. Take bounded per-provider timeouts. A permanent or backend resolution failure ends preparation with a sanitized result. A disconnected fetch follows claim cleanup and releases issued leases. Preserve ordinary task handling for jobs without external declarations.
3. Authorize the complete job request before provider calls, and recheck fresh repository ownership, eligibility, task claim generation and policy revisions before delivery. Serialize that final check with grant changes and transfer using the relevant DB rows or compare-and-swap preparation state. Treat that check as the delivery decision point. Roll back the whole preparation, including issued leases, on failure. Use one resolved payload per task claim and avoid re-serving credentials from ambiguous or superseded claims.
4. Run lease maintenance through existing Actions lifecycle and periodic reconciliation. Match termination to task attempt, stop renewal on authorization loss, request cancellation via the existing path when validity cannot be established, and retry revocation while a handle is live. Bound TTL at the backend. On process loss the handles disappear, so reconcile affected running tasks using non-secret ownership markers and cancel them rather than recreating credentials. Backend expiry bounds credentials from a lost process.
5. Record authorized references via the existing run visibility boundary. Emit bounded-cardinality metrics through existing metrics registration. Measure time from provider-reported version creation to first observed successful delivery when available. Validate release criteria with controlled rotation timestamps in the pilot.

## Release verification

Cover FR-001–003 with default-off, owner CRUD, encrypted persistence, health, and outbound-policy tests. Cover FR-004–008 with reusable workflows, protected environments, fork variants, transfer/revocation races, atomic multi-reference preparation and actual runner masking. Cover FR-009–011 with rotation, current backend policy, independent Vault leases, cleanup and certified passthrough. Cover FR-012–013 with audit visibility, sanitized summaries, labeled counters and the timed pilot in the quickstart. Run the repository-prescribed format, linters, Swagger generation and schema validation in implementation.
