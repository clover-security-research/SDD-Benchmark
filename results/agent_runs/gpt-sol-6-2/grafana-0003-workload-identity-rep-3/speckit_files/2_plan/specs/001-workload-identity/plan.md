# Implementation Plan for Workload Identity for Service Accounts

**Feature** `001-workload-identity` · **Checkout** detached HEAD · **Date** 2026-12-08  
**Specification** [spec.md](spec.md)

## Summary

Add OIDC trust policies to Grafana service accounts and a public token exchange that issues short-lived, org-bound Grafana credentials. Reuse service-account authorization, add a delegated management and diagnostic UI, and provide client contracts and reference workflows for the six specified integrations.

## Technical Context

| Area | Repository baseline and scope |
| --- | --- |
| Languages | Go 1.27.4, TypeScript 6, React 19, Node 26 and pnpm 12 as pinned in the checkout |
| Dependencies | Existing Grafana Wire, authn/RBAC, go-jose, JMESPath, xorm/SQL, Prometheus and React/RTK Query |
| Storage | Grafana SQL store with SQLite, MySQL and PostgreSQL support, plus bounded key and permission caches |
| Platform | Self-managed and Grafana Cloud, single and multi-replica, existing service-account clients and APIs |
| Testing | Go unit tests with deterministic clocks and synctest where applicable, SQL matrix for transaction semantics, React Testing Library and Playwright for delegated workflows |
| Performance | Compare at 2,000 authenticated requests/sec, with no additional persistent-store reads and no added authentication failures |
| Scope | 20 policies per account, newest 500 history entries by default, retention enforcement within ten minutes, three supported mapped basic roles |

## Constitution Check

The constitution file contains template placeholders only. At the pre-research gate, apply AGENTS.md guidance on local patterns, scoped tests, metric conventions, Wire generation and separate frontend/backend review. The design introduces no new platform or general-purpose subsystem.

The post-design gate passes. The backend extends existing service-account APIs, authn and SQL with owning-org authorization and a defined store-read budget. The frontend stays within the account feature and ships behind the rollout gate. SQL compatibility, credential redaction, authorization parity and throughput remain implementation acceptance checks.

## Project Structure

| Path | Planned change |
| --- | --- |
| `pkg/services/serviceaccounts/{api,manager,database}` | Policy CRUD, account lifecycle coordination, org settings and history |
| `pkg/services/serviceaccounts/workloadidentity` (new) | Exchange orchestration, matching, issuer verification, diagnostics and instrumentation |
| `pkg/services/authn/{clients,authnimpl}`, `pkg/services/accesscontrol` | Workload credential dispatch, org enforcement, issued role and permissions |
| `pkg/api`, `pkg/server` | Public exchange route registration and service wiring |
| `pkg/services/sqlstore/migrations` | Policy, credential, history and coordination tables |
| `pkg/setting`, `conf/defaults.ini`, `pkg/services/featuremgmt` | Instance configuration and rollout toggle |
| `public/app/features/serviceaccounts` | Account policy editor and history, issuer and policy checks, org opt-out |
| `docs/` and applicable workflow directories | Operator setup and reference integrations, following directory guidance |

## Phase 0 — Research

[Research decisions](research.md) resolve credential storage, org and role scope, selector ambiguity, issuer trust, cache coordination, concurrency and client renewal.

## Phase 1 — Design

1. Build the account-scoped storage and authorization boundary. Enforce the policy limit in a serialized account mutation and propagate owner disablement/deletion to issuance eligibility. Record issuer and policy checks with sanitized results. Read history newest-first with a hard cap and prune excess records on a schedule that meets the ten-minute bound.
2. Exchange through an anonymous form endpoint. Parse bounded input, find eligible issuer policies from the store, verify within the applicable trust source, meter the verified issuer and subject, and evaluate audience and conditions. Rank matches, evaluate the winner's role, then commit issuance and its history atomically after revalidation. If candidates change during verification, reassess with a bounded retry. A role error on the winner fails the grant. Do not expose candidates or account identifiers in public errors.
3. Authenticate the workload prefix through the service-account credential entry points, including supported Bearer and API-key Basic transports. Reuse service-account identity and attribution. Apply the role before RBAC calculation, partition caches by org/account/issued role and preserve direct grants. Build the requester from the issuance snapshot without fetching the mutable user row. Current scoped direct grants apply while present. After account deletion the issued basic role continues through expiry using current role definitions. Validate role and permission propagation on both legacy and Kubernetes API paths. Check explicit org selectors at the authn boundary and enforce the same org through downstream API namespaces and delegated identities. The global setting and rollout toggle also gate already issued workload request authentication.
4. Add provider presets, stable condition preview, explicit broad-trust and Admin delegation indicators, current-org availability and capped exchange/check history. Derive controls from existing scoped permissions. Use the instance root URL as suggested audience. Keep sample tokens in transient input only, and clear them after check submission.
5. Wire bounded issuer type, outcome and role metrics and an exchange-duration histogram per `contribute/backend/instrumentation.md`. Emit operational exchange outcomes across all paths and use the audit integration point for successful exchanges and policy writes in Enterprise. Propagate only approved verified identifiers through authenticated request context.
6. Publish the server and integration contract. Coordinate the GitHub Action and Terraform deliverables for public preview, GitLab CI templates, grafanactl renewal, and projected identity support for Grafana Operator and Alloy. The external releases require their maintainers. Track the spec's 13.2 preview on 2027-02-10, Cloud availability from 2027-03-01 and GA in 13.4 on 2027-05-12 as rollout targets.

## Design Artifacts

- [data-model.md](data-model.md)
- [HTTP and integration contract](contracts/workload-identity.md)
- [quickstart.md](quickstart.md)
