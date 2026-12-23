# Research: Workload Identity Federation

Research is based on the feature specification and current repository patterns. No clarification is outstanding; decisions below resolve implementation choices needed to start design.

## Decision 1: Add a dedicated workload-identity domain

**Decision**: Implement policy evaluation, issuer access, short-lived credentials, and exchange history in `pkg/services/workloadidentity/`, with `api/`, `database/`, `issuer/`, and `manager/` packages. Integrate routes and service-account scoped permission checks with the existing service-account API model. Register dependencies in the Wire sets.

**Rationale**: Existing service-account functionality is split into domain models, manager, database, and API packages under `pkg/services/serviceaccounts/`. Static token creation and listing are specifically implemented as service-account API keys in `api/token.go` and `database/token_store.go`. Federation adds separate policy, external issuer, and history lifecycles. Keeping a new domain avoids coupling issuer retrieval and federation records to static token storage while reusing service-account UID resolution and permissions.

**Alternatives considered**: Put all federation code in `pkg/services/serviceaccounts/`; rejected because trust evaluation, issuer caching, and exchange audit history are separate concerns and would expand static token management. Add only handlers to `pkg/api`; rejected because service logic and persistence belong in domain services.

## Decision 2: Validate OIDC identities with existing JOSE support and a dedicated issuer cache

**Decision**: Use `github.com/go-jose/go-jose/v4` already present in `go.mod` to parse and verify signed identity JWTs. Fetch standard issuer discovery metadata and JWKS through a dedicated issuer component, using Grafana's cache abstraction and the feature's explicit 15-minute default TTL / 30-second unknown-key refresh throttle. Verify signature algorithm against an explicit asymmetric allowlist, exact issuer, audience membership, expiry, not-before, and configured claim conditions with no more than 60 seconds of leeway. Support policy-supplied static JWKS for Kubernetes issuers that Grafana cannot reach.

**Rationale**: `pkg/login/social/connectors/social_base.go` already contains go-jose signed JWT and JWKS patterns, but it is browser SSO-specific, has different cache defaults, and supports a different provider lifecycle. Reuse the JOSE dependency and cache facilities, not the social connector implementation. Discovery and key refresh remain out of the exchange hot path when cached.

**Alternatives considered**: Add an OIDC provider library; rejected as unnecessary for the required token and discovery validation surface, and no such direct dependency is currently used for this flow. Reuse the social connector directly; rejected because it has SSO-specific behavior and does not match the feature's refresh/cache requirements.

## Decision 3: Store short-lived credentials separately from static service-account tokens

**Decision**: Issue a cryptographically random bearer credential, persist only its one-way verifier in a dedicated short-lived credential table, and resolve it through a new authn client into the existing `TypeServiceAccount` identity path. Store service-account UID, organization, selected role, expiry, credential ID, and workload attribution with the credential. Expiry is enforced by the authn client. Apply a bounded verifier cache if needed to meet SC-005; credential records expire and are purged independently. Do not add workload credentials to `api_key` or static token list endpoints.

**Rationale**: Static service-account auth is resolved by `pkg/services/authn/clients/api_key.go` into a service-account identity; the existing token list is backed by `api_key`. A separate credential record keeps new access out of that inventory, enables credential IDs and expiry in history, and uses a request-time lookup pattern comparable to static API-key authentication. Keeping issuance records until expiry also permits an issued credential to remain verifiable through its stated lifetime if its policy is disabled or deleted.

**Alternatives considered**: Store workload credentials in `api_key`; rejected because FR-016 prohibits their appearance in static token management and they have distinct issuance and expiry semantics. Mint a self-contained JWT; rejected for the first implementation because self-managed installations do not share a single guaranteed Grafana token signer/verifier configuration, while dedicated records provide an instance-independent auth path. Re-query trust policy on each API request; rejected because policy edits/deletion must stop new exchanges while already-issued credentials remain valid until expiry.

## Decision 4: Persist policy, organization state, exchange history, and distributed rate counters in SQL

**Decision**: Add SQL store tables for trust policies, organization-level Workload Identity enablement, credential verifiers, exchange history, and fixed-window rate counters. Scope rows by organization and service-account UID; index policy lookup by issuer and enabled state, credential verification by unique verifier, and history by account plus descending time. Enforce 20 policies per account in the transaction that creates a policy. Enforce the 600/minute issuer+subject default through a database-backed shared counter so limits apply across Grafana replicas. Keep history to the configured latest 500 per account through pruning after insertion.

**Rationale**: Grafana's durable service-account state uses the SQL store and registered migrations. SQL state is shared across replicas, unlike process-local counters. `pkg/infra/remotecache.CacheStorage` exposes get/set/delete only and has no atomic increment contract, so it is insufficient alone for a reliable distributed fixed-window limit. The durable record also supports required exchange history and last-used policy state.

**Alternatives considered**: Process-local in-memory limiter; rejected because multiple Grafana replicas could each admit the full per-subject quota. Remote cache counter; rejected without a compare-and-set/increment operation. Unbounded exchange history; rejected by FR-017 and SC-008.

## Decision 5: Reuse Grafana service-account RBAC and use explicit organization setting

**Decision**: Define policy read/write/delete/check/history actions scoped to a service-account UID alongside current service-account actions. Service-account Admin managers receive management access; readers receive history access. Organization admins can manage policies in their organization and disable exchanges using an organization-level Workload Identity setting. Instance operators configure the instance enable switch and limits using Grafana settings. The effective exchange gate is instance enabled AND organization not disabled AND target service account enabled.

**Rationale**: Existing routes use access-control middleware and service-account UID resolution under `/api/serviceaccounts`. Instance defaults and operator limits belong in Grafana configuration; org disable state is user-managed and therefore requires persisted organization-level state. The gates enforce immediate prevention of new exchanges after disablement.

**Alternatives considered**: Gate all policy management only on a global toggle; rejected because it does not provide organization control. Store organization disablement as process memory; rejected because it must persist and be shared across replicas.

## Decision 6: Use JMESPath-compatible role expressions with existing Grafana helper

**Decision**: Define a policy's optional role mapping as a JMESPath expression evaluated against normalized JWT claims using the existing `util.SearchJSONForStringAttr` helper, following Grafana OAuth `role_attribute_path` conventions. Accept only Viewer, Editor, or Admin. An empty result falls back to the service account's configured role; invalid output fails safely and is recorded as an actionable exchange error.

**Rationale**: The repository already uses JMESPath expressions for role selection in `pkg/login/social/connectors/social_base.go`, and the feature requires claim-driven role selection with a service-account-role fallback. This avoids introducing an expression engine.

**Alternatives considered**: Add an arbitrary-purpose expression dependency; rejected because the repository already has a compatible evaluator. Restrict mapping to a single literal claim name; rejected because mappings need to support common claims such as branch or job values and role selection logic.

## Decision 7: Keep diagnostics read-only and restrict raw claims to authorized readers

**Decision**: A policy check accepts a pasted identity JWT or a recorded exchange reference, runs the same signature, time, issuer, audience, conditions, policy-match, and role logic as exchange, and never creates a credential. Exchange failure responses provide actionable condition details to the workload caller. Persist normalized presented claims with exchange records; return them only to users authorized to read the associated service account's history. Store no raw bearer credential in history or logs.

**Rationale**: This meets FR-013, FR-017, and FR-018 while preserving a shared evaluation implementation and preventing diagnostics from becoming a token issuance path. Credential secrets and presented claim sets are distinct data; the latter are required by the specification for investigation.

**Alternatives considered**: Duplicate policy evaluation in a check-only code path; rejected because it can drift from exchange behavior. Store raw JWTs in history; rejected because only claims are needed and the token itself is a bearer secret.

## Decision 8: Define Grafana-side integration contract; coordinate client repositories separately

**Decision**: Publish the exchange, policy, check, issuer check, and history HTTP contract in `contracts/workload-identity-http.md`; add Grafana setup guidance for GitHub Actions on github.com, GitLab.com/self-managed GitLab, Kubernetes, and generic OIDC. Treat Terraform provider, grafanactl, Grafana Operator, Alloy, and CI action/component client implementations as coordinated releases in their respective repositories where the client source is not in this checkout.

**Rationale**: The feature spec requires those clients, but this checkout contains Grafana server/UI and only documentation references to some separate products; there are no client source trees for the Terraform provider, Alloy, or GitHub/GitLab integrations. A stable exchange contract and quickstart scenarios allow those clients to integrate without mixing out-of-repository implementation into this Grafana change.

**Alternatives considered**: Treat all listed clients as code in this repository; rejected because their source repositories are absent. Omit client needs; rejected because it would not satisfy FR-025 or the setup requirements.

## Repository findings

- Service-account API, models, manager, and storage: `pkg/services/serviceaccounts/{api,manager,database}`.
- Static-token authentication: `pkg/services/authn/clients/api_key.go`; identity model: `pkg/services/authn/identity.go`.
- Auth client registration and server wiring: `pkg/services/authn/` and `pkg/server/bootstrap/wire/sets.go`.
- SQL migrations: `pkg/services/sqlstore/migrations/` and its migration registration files.
- Existing feature toggle definitions are generated from `pkg/services/featuremgmt/`; run the documented feature-toggle generation workflow when implementing.
- Existing JOSE and JWKS examples: `pkg/login/social/connectors/social_base.go`; use only as a primitive reference, not as the federation domain.
- Existing JMESPath role mapping: `pkg/util/json.go` and OAuth `role_attribute_path` use in `pkg/login/social/connectors/social_base.go`.
- Service-account UI: `public/app/features/serviceaccounts/`.
