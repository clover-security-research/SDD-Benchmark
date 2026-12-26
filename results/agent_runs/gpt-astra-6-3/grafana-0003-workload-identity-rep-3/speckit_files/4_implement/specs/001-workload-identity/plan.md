# Implementation Plan: Workload Identity for Service Accounts

**Branch** `001-workload-identity` (Spec Kit identifier, detached checkout) | **Date** 2026-12-25 | **Spec** [spec.md](spec.md)

## Summary

Add opt-in OIDC federation to service accounts. Evaluate current SQL-backed trust policies at exchange time, issue short-lived signed credentials and authenticate them locally through Grafana authn. Ship the backend before the independently deployed administration UI.

## Technical Context

- **Language/Version** Go 1.27.4, TypeScript 6, React 19, Node 26.13.0.
- **Primary dependencies** Grafana Wire, sqlstore, secrets, signingkeys, authn, accesscontrol, go-jose/v4, community Go JMESPath, Prometheus, RTK Query, Grafana UI and Emotion.
- **Storage** SQLite, PostgreSQL and MySQL. In-memory verification keys with shared signing material.
- **Testing** Go testing/synctest, httptest TLS fixtures, SQL integration matrix, Jest and React Testing Library.
- **Target platform and project type** Grafana web service and browser UI for self-managed, Enterprise and Cloud installations.
- **Performance goals** Zero authentication SQL reads and no additional failures at 2,000 authorized requests/s.
- **Constraints and scale** Multiple replicas and organizations, 20 policies per account, 500 recent attempts per account, 600 exchanges/minute per issuer-subject by default. Keep traditional tokens unchanged.

## Constitution Check

Before research, pass. The constitution is an unfilled template with no ratified gates. Apply AGENTS.md conventions for service boundaries, generation, tests and independent releases.

After design, pass. Existing Go and React packages own the changes. Additive migrations and disabled defaults permit staged deployment. No new framework or module. Security and privacy review before rollout remains required by the specification.

## Project Structure

### Documentation (this feature)

- [Research](research.md) records design choices and alternatives.
- [Data model](data-model.md) defines persistence and transitions.
- [HTTP and UI contract](contracts/http.md) defines proposed integration surfaces.
- [Quickstart](quickstart.md) describes validation.

### Source code (repository root)

| Location | Responsibility |
|---|---|
| conf/defaults.ini, pkg/setting, pkg/services/featuremgmt | workloadIdentity toggle and proposed [workload_identity] settings |
| pkg/services/workloadidentity/ | New service, SQL store, discovery, verification, selection, signing, retention and instrumentation with colocated tests |
| pkg/services/sqlstore/migrations/ | Portable additive migrations and indexes |
| pkg/services/serviceaccounts/api/, pkg/services/accesscontrol/ossaccesscontrol/ | Thin management handlers and scoped permission evaluation |
| pkg/api/, pkg/server/ | Public form route, Wire providers and background worker registration |
| pkg/services/authn/clients/, pkg/services/authn/authnimpl/, pkg/middleware/ | Credential routing, identity, authorization integration and request attribution |
| public/app/features/serviceaccounts/ | ServiceAccountPage.tsx, ServiceAccountsListPage.tsx, API bindings, forms, history and page tests |

## Implementation sequence

1. **Availability and administration (FR-001–006, 017–019).** Require both flag and enabled (default false). Parse positive max_lifetime (12h), jwks_ttl (15m), history_size (500) and exchanges_per_minute (600). Resolve account via MiddlewareServiceAccountUIDResolver and enforce ScopeID plus ActionRead or explicit Admin level including teams. Test pre-existing grants without reassignment. Share validation and evaluation with simulations.
2. **Grant decision (FR-007–015, 018).** Restrict by unique UID if supplied, exact issuer, participation, enabled policies and active accounts. Verify each key group per research, requiring signature, subject, expiry and optional nbf with 60s skew. Charge once per verified issuer-subject. Require audience equality or array membership and all conditions. Rank by condition count then updatedAt descending. Fail complete ties. Evaluate only the winner's JMESPath. Empty or absent uses account role, otherwise accept only Viewer, Editor or Admin. Reject other results without fallback. Sign for the minimum of policy, operator and optional request limits. Revalidate eligibility transactionally before committing history. Keep network calls outside transactions.
3. **Request handling (FR-014, 016–017).** Reserve glwi_ before API key matching in registration.go and api_key.go including Basic api_key transport. Fail closed without fallback. Verify locally on each request with strict expiry and organization agreement. Construct service-account identity without FetchSyncedUser or instance admin. Preserve account-specific grants and use issued role for basic permissions. Partition permission caches by org, account and issued role. Keep normal authorization separate from authentication. Test simultaneous roles for one account.
4. **Operations (FR-019–020).** Register collectors once via promauto.With(reg) per contribute/backend/instrumentation.md. Count exchanges by preset and outcome, histogram duration in seconds, count fetch errors by preset and issuance by role. Use bounded unknown or mixed categories. Log each attempt under workloadidentity, correlate request and exchange via issuance ID, account, policy and workload attribution. Preserve service-account usage classification without traditional token events. Emit sanitized successful grant and policy mutation events through an injectable Enterprise audit adapter. Exclude secrets and remote bodies.
5. **Delivery.** Run make gen-feature-toggles, make gen-go and make swagger-gen for backend changes. Release UI separately using permission metadata, server validation, localized strings and make i18n-extract. Hide controls on older servers. Validate all replicas before enabling. Review delegated Admin escalation, cross-org diagnostics, reusable identity history and private endpoint responses before preview. Disable instance support for emergency rollback, leaving additive tables intact.

## Complexity Tracking

No constitution exceptions.
