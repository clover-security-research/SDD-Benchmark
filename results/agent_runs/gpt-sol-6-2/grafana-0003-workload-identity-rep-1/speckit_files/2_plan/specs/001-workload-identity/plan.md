# Implementation Plan — Workload Identity for Service Accounts

**Feature branch identifier** `001-workload-identity` · **Date** 2026-12-08 · **Spec** [spec.md](spec.md)  
The checkout is detached. The identifier comes from Spec Kit setup and the feature directory.

## Summary

Exchange a CI job or pod's OIDC identity for a short-lived, organization-bound Grafana service-account credential. Put policy evaluation, issuance and history in a workload identity service. Add a dedicated authentication client and extend the existing service-account page with policy controls and Exchanges.

## Technical Context

| Area | Repository choice |
|---|---|
| Language and runtime | Go 1.27.4, TypeScript, React, Node 26.13.0 and pnpm 12.21.0 |
| Dependencies | go-jose v4, existing JWT claim expressions, Grafana authn/accesscontrol, signingkeys, HTTP client infrastructure, Grafana UI and i18n |
| Storage | sqlstore and migrations for SQLite, MySQL and PostgreSQL. Local verifier key cache and shared exchange coordination across replicas. |
| Testing | Go unit tests with fake issuers and controlled time, DB matrix for persistence, Jest and React Testing Library, local end-to-end and hosted provider validation |
| Platform | Grafana server and service-account web UI, including multi-replica deployments |
| Performance | Zero additional database lookups per authenticated workload request and 2,000 successful requests/second under comparable static-token test conditions |
| Limits | 20 policies per account, 1-hour default TTL, 12-hour default ceiling, 60-second upstream clock tolerance, 15-minute JWKS freshness, 30-second unknown-key refresh cadence, 600 exchanges/minute per verified issuer and subject, 500 retained records/account and 10-minute pruning |

## Constitution Check

The constitution contains template placeholders. No project-specific constitutional gates are defined. Apply repository guidance from `AGENTS.md`.

| Gate | Before research | After design |
|---|---|---|
| Existing layers and conventions | Pass | Scoped service-account routes and page, authn client, SQL migrations, Wire and generated feature gate |
| Regression and security coverage | Pass | Planned tests cover tenant and role boundaries, OIDC trust, concurrent limits, confidentiality and existing credential flows |
| Observability | Pass | Follow `contribute/backend/instrumentation.md` and use finite metric dimensions |
| Backend/frontend review cadence | Pass | Stage backend and frontend as separate review changes with compatible APIs and gated UI |

## Project Structure

| Path | Responsibility |
|---|---|
| `pkg/services/workloadidentity/` | Planned policy, exchange, verification, issuance, throttling and history service |
| `pkg/services/serviceaccounts/api/`, `pkg/api/` | Scoped management handlers and public exchange routing |
| `pkg/services/authn/clients/`, `pkg/services/authn/authnimpl/` | Workload bearer recognition, principal construction and registration |
| `pkg/services/sqlstore/migrations/`, `pkg/server/` | Persistent schema and Wire integration |
| `conf/defaults.ini`, `pkg/setting/`, `pkg/services/featuremgmt/` | Instance controls and generated workloadIdentity feature gate |
| `public/app/features/serviceaccounts/`, `public/app/types/serviceaccount.ts` | Policy editor, checks, Exchanges and scoped permissions UI |
| `specs/001-workload-identity/` | Plan, research, data model, external contracts and quickstart |

## Phase 0 — Research

[Research decisions](research.md) resolve service ownership, trust, signing, authorization, storage, coordination and integration scope.

## Phase 1 — Design

1. **Configure and persist (FR-001, FR-012).** Gate issuance and UI/API availability on both feature toggle and operator enablement. Store the org-admin issuance switch separately. Validate the root URL audience default, TTL configuration and policy shape. Serialize per-account writes and recheck current eligibility at issuance against concurrent administrative changes.
2. **Verify and match (FR-003–FR-009).** Narrow by optional account UID and exact configured issuer. Verify against each applicable key source before consuming claims, enforce validity and exact audience membership, evaluate all conditions, then rank candidates. Evaluate only the selected policy's role and lifetime. Fail a selected invalid role mapping without retrying a lower-ranked candidate. Partition detailed history by verified trust source and account.
3. **Authenticate (FR-008, FR-010, FR-015).** Recognize the workload prefix through service-account credential entry points, including existing Basic password extraction where supported. Claim the prefix exclusively so failed workload verification cannot fall through to static or human credential paths. Reject malformed, conflicting or mismatched org selectors. Validate local signature, purpose and hard expiry. Construct the service-account identity with scoped permissions and stable credential ID. Bypass SQL-backed user and permission synchronization hooks on this path. Keep validation available for outstanding credentials when issuance is disabled. Test across replicas and key rotation.
4. **Manage and diagnose (FR-002, FR-009, FR-011–FR-013).** Read scope governs viewing. Scoped service-account Admin grants, represented by permissions-write, govern changes and checks. Use the existing React page and Grafana UI components, translate text and gate controls on server-provided permissions. Provide presets, condition preview, reachability and dry-run results. Persist sanitized history, prune by account, instrument latency and finite provider-kind/outcome/role counts, and route enterprise success and policy changes through the audit integration. Carry approved attribution into subsequent authenticated request records.
5. **Prove integrations and rollout (FR-014, SC-001–SC-006).** Exercise the [quickstart](quickstart.md) locally and run the provider matrix. Measure setup time with preview users, compare static/workload throughput and track deployment adoption and revocation trends with the rollout owners. External releases follow their maintainers.

The [data model](data-model.md) and [HTTP and UI contract](contracts/workload-identity.md) define the Phase 1 boundaries. Regenerate Wire and feature-toggle artifacts during implementation. No constitutional exceptions are required.
