# Implementation Plan: Workload Identity for Service Accounts

**Branch** `001-workload-identity` (Spec Kit identifier, detached checkout at `688b14290a6`) | **Date** 2026-12-24 | **Spec** [IAM-2388](spec.md)

## Summary

Exchange verified CI or pod identities for short-lived, organization-bound service-account credentials. Keep policy evaluation and persistence on the exchange path. Authenticate subsequent requests from signed identity and permission data with local verification keys.

## Technical Context

| Area | Choice |
| --- | --- |
| Languages | Go 1.27.4, TypeScript 6 and React 19 |
| Dependencies | Grafana routing, Wire, authn, access control, secrets, HTTP client provider, go-jose/v4, community go-jmespath, Prometheus, Redux Toolkit and Grafana UI |
| Storage | sqlstore migrations for SQLite, MySQL and PostgreSQL, in-memory verification keys |
| Testing | Go testing and synctest, SQL integration matrix, Jest and React Testing Library, browser and fleet trials |
| Platform | Grafana OSS, Enterprise and Cloud servers and existing browser application |
| Scope | 20 policies per account, 500 recent attempts by default, multi-replica and multi-org exchange |
| Performance | Zero authentication SQL reads even cold. At 2,000 requests/s match or improve static-token failure rate and database load per request. |

## Constitution Check

Before research, pass. The constitution contains placeholders only and sets no ratified gates. Apply repository guidance on scoped changes, tests, metrics, generation and separate backend and frontend reviews.

After design, pass. Existing packages and dependencies cover the design. Additive migrations, disabled defaults, scoped authorization and isolated authentication preserve existing paths. No constitution exceptions. Release depends on validation in [quickstart](quickstart.md).

## Project Structure

### Documentation

- [Specification](spec.md) and [plan](plan.md)
- [Research decisions](research.md)
- [Data model](data-model.md)
- [HTTP contract](contracts/http.md)
- [Validation guide](quickstart.md)

### Source code

| Repository path | Responsibility |
| --- | --- |
| conf/defaults.ini, pkg/setting/, pkg/services/featuremgmt/ | New workload_identity settings and workloadIdentity flag |
| pkg/services/serviceaccounts/api/ | Thin management and public exchange handlers |
| pkg/services/serviceaccounts/workloadidentity/ | New domain service, validation, discovery, signing, history, metrics and cleanup |
| pkg/services/serviceaccounts/database/, pkg/services/sqlstore/migrations/ | Scoped queries, lifecycle transactions and schema |
| pkg/services/authn/clients/, pkg/services/authn/authnimpl/, pkg/services/accesscontrol/ | Bearer dispatch, identity construction and role-aware permission resolution |
| pkg/server/, pkg/middleware/ | Wire providers, background service registration and request attribution |
| public/app/features/serviceaccounts/ | Existing pages, components, state and colocated tests |

## Phase 0 research

[Decisions](research.md) resolve permission semantics, transport, trust boundaries, state and concurrency. External client releases stay independent. Validate proposed extension fields with client fixtures before preview.

## Phase 1 design

### Availability and management (FR-001–006)

Require both flag and instance enablement for setup and issuance. Default self-managed off. Expose participation to org admins on ServiceAccountsListPage. Under ServiceAccountTokensTable on ServiceAccountPage show policy summaries with conditions and Exchanges. Use account-specific capability metadata, RTK Query invalidation, translated Grafana UI forms and accessible errors. Enforce permissions again server-side using the UID resolver and scoped Read or the full Admin bundle including Delete and both permission actions.

Prefill https://token.actions.githubusercontent.com with repository, ref and environment suggestions, and https://gitlab.com with project_path and ref. Reuse GitLab suggestions for custom instances. Suggest sub for Kubernetes and none for generic OIDC. Show editable audience, duration, role mapping, issuer check, manual Kubernetes keys and a prominent warning for unrestricted conditions. Apply [model validations](data-model.md) server-side.

### Exchange pipeline (FR-007–012, FR-016)

1. Bound form and JWT sizes. Resolve any target before matching. Load active policies across participating orgs, indexing by issuer for untargeted requests. Unverified issuer only selects configured sources. Retain targeted candidates for verified issuer mismatch reporting. Never fetch token-provided URLs.
2. Use operator outbound controls on discovery and jwks_uri, including resolved addresses and redirects. Allow permitted private hosts, enforce TLS, response limits and deadlines, and forward no caller credentials. Require exact discovery issuer. Cache by issuer for 15 minutes. Coalesce misses across replicas. On unknown kid refresh both documents once under a 30-second issuer cooldown then reject unresolved keys. Manual sets remain policy-local and offline.
3. Allow only supported asymmetric algorithms (initially RS256 and ES256) with compatible public signing keys. Verify signature before trusting claims. Require subject and expiration, enforce exp and optional nbf with 60 seconds skew. Charge a shared atomic minute counter per authenticated issuer and subject before matching, including failed comparisons. Default 600. Apply separate ingress limits to unverifiable traffic to avoid charging forged subjects.
4. Require exact issuer, audience membership and all conditions. Rank by descending condition count, descending updated time then ascending UID. Evaluate only the winner's JMESPath expression. Resolve permissions with the effective basic role replacing the stored basic role while retaining independent grants. Isolate caches by org, account and role. Never mutate account state.
5. Sign for the minimum of requested, policy and instance seconds (instance default 12 hours). Revalidate eligibility transactionally as [modeled](data-model.md). Release the credential only after successful history commit. Return [contract errors](contracts/http.md) without unverified comparison details.

### Authentication and investigation (FR-013–018)

Dispatch glwi_ exclusively before APIKey, exclude it from generic bearer matching and stop on failure. Verify grant type, issuer, audience, signature and strict expiry locally. Bind org before any override. Populate authn.Identity with service-account namespace, OrgRoles and Permissions. Skip FetchSyncedUser, SyncPermissions and database-backed enrichment. Check downstream cache isolation across concurrent roles. Preserve ordinary authorization, audit identity and usage accounting without static token rows. Continue verification through original expiry after opt-out or deletion.

Use the same evaluator for checks without signing or charging exchange quota. Reverify protected evidence against the proposed policy. Report expired historical results as simulation only and withhold role simulation on invalid signature. Sanitize claims, upstream bodies, errors and logs, excluding raw credentials. Log every outcome with attempt ID and attach available repository, ref, run_id, project_path, pipeline_id and sub to request logs. Emit Enterprise audit events for successful grants and policy changes through an injected hook with OSS no-op.

Register collectors once through promauto.With(reg) following contribute/backend/instrumentation.md. Count exchanges by bounded issuer kind and outcome, observe duration in seconds, count issuer fetch failures by kind and grants by role. Use unknown for unclassified traffic. Keep identifiers out of labels.

### Delivery

Generate feature toggles, Wire and API documentation with repository targets. Review backend first and UI separately. Deploy migrations and verifiers fleet-wide before enabling issuance. Roll back by stopping issuance and draining grants before removing verifiers. Keep static tokens and human login unchanged. Target 13.2 preview February 10, 2027, Cloud March 1 and 13.4 GA May 12 subject to client and trial readiness.
