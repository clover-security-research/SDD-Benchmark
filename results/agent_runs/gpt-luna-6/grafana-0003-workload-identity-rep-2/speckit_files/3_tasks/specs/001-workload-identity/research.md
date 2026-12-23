# Research: Workload Identity for Service Accounts

## Repository findings

- Service-account APIs, permissions, and service interfaces already live under `pkg/services/serviceaccounts/`; `pkg/services/serviceaccounts/api/api.go` registers `/api/serviceaccounts` routes with access-control middleware and `ScopeID`. Extend these boundaries for policy management and history.
- The SQL implementation is in `pkg/services/serviceaccounts/database/`, behind service and store interfaces. Existing service-account deletion runs associated cleanup in a transaction; new policy, setting, history and credential-related state must be included in that cleanup.
- SQL migrations use `pkg/services/sqlstore/migrations/` and dialect-independent `Table`/`Column`/`Index` definitions. Add append-only migrations and regenerate the migration ID golden data when implementation is authorized. The repository migration guide warns that SQL schema is permanent and additions require deliberate review; the existing service-account domain nevertheless owns this persistence and the history contract needs durable transactional retention.
- `pkg/services/authn/clients/api_key.go` resolves ordinary service-account tokens to the existing service-account identity. `pkg/services/authn/authnimpl/registration.go` registers authenticators. `authn.Identity` carries org, role, authentication method, and token attribution; workload attribution requires explicit fields or equivalent claims propagated to request records.
- `pkg/services/signingkeys/` and `pkg/services/auth/idimpl/signer.go` provide persisted local signing keys using `go-jose`. `pkg/services/authn/clients/ext_jwt.go` demonstrates verification with Grafana `authlib`. `pkg/plugins/backendplugin/v3/local_access_policy.go` signs local plugin tokens, but that path is plugin-specific and its audience/policy must not be reused as a general workload signer.
- `pkg/services/secrets/secrets.go` explicitly deprecates its service for multi-tenant APIs and directs new multi-tenant encryption to Grafana Secrets Manager (GSM). The workload API is organization-scoped, so use the GSM `EncryptionManager` contract in `pkg/storage/secret/encryption` to encrypt opaque token/JWKS values before persisting ciphertext with their SQL rows; do not add a dependency on the deprecated legacy secrets service.
- Grafana already depends on `github.com/go-jose/go-jose/v4`; no new JWT library is needed. No general-purpose OIDC relying-party service was found in the authn client path. The workload service therefore owns issuer discovery, JWKS retrieval/cache and claim-condition evaluation, using existing JOSE primitives.
- Service-account UI is in `public/app/features/serviceaccounts/`; the detail page and its state/actions are the natural place for trust policy and history management. Existing read and write checks use global service-account actions and per-account metadata.
- Service-account docs are in `docs/sources/administration/service-accounts/`. Grafana’s Swagger v2 spec is generated from Go annotations, as described in `pkg/api/README.md`; annotate endpoints and keep the feature contract aligned with generated API output.
- The Terraform provider, Kubernetes operator, Grafana Alloy and grafanactl are external to this repository. This repo can specify and document their integration contract; client implementation changes must be made in their own repositories. The current grafanactl documentation calls the tool deprecated, so document the requested compatibility path without presenting it as the preferred new CLI.

## Decisions

### Credential form and standard Grafana authentication

**Decision**: Issue a short-lived Grafana-signed JWT, using a dedicated key namespace/prefix in the existing signing-key service. Include an internal Grafana issuer and audience, service-account subject and org, resolved role, policy ID, `jti`, expiry, and the validated workload attribution claims. Add a dedicated authn client that verifies only this credential profile and maps it into Grafana’s existing service-account identity and authorization flow. Do not persist it as an `api_key` row or show it in static token management.

**Rationale**: This keeps authorization and organization boundaries consistent with service accounts while satisfying the requirements that workload credentials are short lived, carry a policy-selected role, are not individually managed static tokens, and retain identity attribution. A dedicated profile avoids confusing external OIDC ID tokens with Grafana-issued credentials.

**Alternatives considered**: Persist each issued bearer in `api_key`; this would make credentials look like static service-account tokens and add a database lookup to every request. Reuse the plugin local token exchange; it is explicitly scoped to plugin access policies. Use the generic JWT auth settings; those are operator-configured external verification keys rather than Grafana’s own workload signer.

### External OIDC validation and key cache

**Decision**: Use `go-jose/v4` for parsing, signature verification and typed claims, and implement an issuer-bound discovery/JWKS retriever behind a testable interface. Resolve discovery only from issuer URLs saved in enabled policies, require an exact `iss` match, constrain schemes and redirects, cap response size/time, and use a bounded shared cache. Honor a valid provider cache lifetime with a conservative five-minute fallback; refresh once for an unknown `kid` with per-issuer singleflight and throttling. Permit private network issuers when configured by an authorized manager, as required for self-managed clusters, but never derive an arbitrary fetch URL from an untrusted token beyond exact lookup of its configured issuer.

**Rationale**: Grafana already ships JOSE and local signing-key primitives, while the searched authn clients do not expose a reusable general OIDC verifier. Separating retrieval from policy evaluation makes discovery, rotation and failure modes testable and prevents a presented token from choosing an outbound URL.

**Alternatives considered**: Add a new OIDC dependency; this is unnecessary for the selected primitives and would duplicate existing JOSE support. Reuse social-login connectors; they are configured for interactive login and do not model per-service-account policy matching or public/private issuer presets. Disable private issuers; this contradicts the Kubernetes requirement.

### Policy matching, diagnostics and role

**Decision**: Normalize and validate policy fields at write time. At exchange, verify signature and registered time claims (with no more than 60 seconds leeway), issuer and audience first, then evaluate every configured claim condition with exact, glob or list semantics. Use the repository’s existing `github.com/gobwas/glob` dependency for glob matching, with bounded pattern and value sizes. Collect safe diagnostic values for configured policies and return the most relevant failures. Among matching policies choose the one with the greatest number of conditions, then most recently updated. Resolve an empty role mapping to the service account role; reject mapped values outside Viewer, Editor or Admin.

**Rationale**: This follows the selection and fail-closed requirements in the spec while avoiding policy checks against unverified claims. Deterministic selection keeps behavior stable when policies overlap.

**Alternatives considered**: First-match evaluation is order dependent and does not satisfy the specified strongest-policy selection. Accepting arbitrary mapped roles could grant unsupported or ambiguous authorization.

### Persistence and exchange history

**Decision**: Persist policies, org enablement, and exchange history through the existing service-account database/store boundary. Keep at most 20 policies per account with an atomic create check. Store successful credential `jti`, role and expiry but never the signed credential itself. Encrypt the presented external identity JWT and any manager-supplied JWKS with the organization-scoped GSM `EncryptionManager` before writing ciphertext with the SQL rows; decrypt only for explicitly authorized history/policy-check responses. Do not use the deprecated `pkg/services/secrets.Service` from this multi-tenant API. Add an ordered `(service_account_id, created_at, id)` index and delete oldest records in the same insertion transaction until 500 remain. Include these rows in service-account deletion cleanup.

**Rationale**: The service-account domain already owns SQL persistence and lifecycle cleanup. GSM is the supported encryption boundary for multi-tenant APIs; encryption is necessary because the spec requires a later policy check using the presented token. Retaining the token in clear text or logs would expose a bearer credential. Per-account transactional retention makes the 500-record bound immediate rather than relying on a periodic global cleanup job.

**Alternatives considered**: Do not store the external identity token and retain only claims; that cannot support re-checking the presented token as specified. Store the token in plain text; that needlessly exposes a usable credential. Use periodic global cleanup alone; it does not guarantee the per-account maximum after each exchange.

### Instance controls and exchange throttling

**Decision**: Add an instance feature flag, default false, using the feature-toggle registry workflow. Add an org-scoped persisted boolean with default enabled when the instance flag is on; org admins can disable it. Add instance configuration for the maximum credential lifetime (default 12 hours) and per-issuer/subject exchange rate (default 600/minute). Enforce rate state through the shared cache with a one-minute expiry and fail closed when the limiter cannot safely enforce the configured maximum.

**Rationale**: These controls implement the two distinct administrative boundaries in the spec and use cluster-shared state so replicas do not each grant an independent limit.

**Alternatives considered**: An instance-only feature toggle cannot meet organization-level containment. A process-local rate limiter multiplies the effective rate across replicas. A fixed hard-coded lifetime/rate would not meet the configurable requirements.

### API, UI and integrations

**Decision**: Add unauthenticated `POST /api/workload-identity/exchange`; authenticated service-account-scoped policy CRUD, issuer/policy checks and exchange-history endpoints under `/api/serviceaccounts/{serviceAccountId}/workload-identity`; and an org-admin setting endpoint for enablement. Keep existing Grafana error response conventions, with structured exchange failure details in the public message/body. Annotate the Go handlers for Swagger generation. Extend the current service-account detail page with policy and history sections and preserve existing permission checks. Document setup and examples in service-account docs, with cross-links for supported integrations.

**Rationale**: The exchange endpoint has no Grafana-session prerequisite, while management remains under existing per-account authorization. Reusing the service-account page gives managers the relevant policy, account role and access history in one place.

**Alternatives considered**: Put policy CRUD in a separate application or use frontend-only access checks; those duplicate Grafana’s existing access-control boundary. Put exchange beneath an authenticated-only service-account operation; that prevents the keyless workload scenario.

## Constitution Check (post-design)

The constitution file remains an unfilled template. Against repository guidance, the design passes: it follows existing service-account, authn, access-control, migration and frontend patterns; stays within one product domain; and defines explicit tests for the security-sensitive paths. SQL storage is the one durable schema addition, justified by policy ownership and immediate bounded history retention. No unresolved `NEEDS CLARIFICATION` items remain.
