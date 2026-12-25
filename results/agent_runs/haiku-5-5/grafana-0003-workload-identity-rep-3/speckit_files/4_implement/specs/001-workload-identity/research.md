# Research: Workload Identity for Service Accounts (Keyless CI)

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

Each decision below resolves a open point in the Technical Context, or a choice the spec left to planning ("entity and naming details ... are intentionally left to the planning phase"). Clarifications were made without interactive input, as the specification's Clarifications section records.

## Repository findings used as evidence

| Area | Finding | Where |
|---|---|---|
| API key tokens (`glsa_`) | Authenticated by the `APIKey` authn client. Identity is `claims.TypeServiceAccount`. Tokens live in the `api_key` table. | `pkg/services/authn/clients/api_key.go`, `pkg/services/apikey/` |
| Extended JWT access tokens | A separate authn client verifies signed access tokens and maps them to identities. Registration is conditional on config. | `pkg/services/authn/clients/ext_jwt.go`, `pkg/services/authn/authnimpl/registration.go` |
| Role mapping syntax | JWT login maps roles with a JMESPath expression (`role_attribute_path`), evaluated by `util.SearchJSONForStringAttr`. The spec requires this same syntax. | `pkg/services/authn/clients/jwt.go`, `pkg/util/json.go` |
| JWT key sets | Existing JWKS fetching and caching is tied to `AuthService` and to login configuration. | `pkg/services/auth/jwt/key_sets.go` |
| Signing keys | A signing key service exists for internal signed tokens. | `pkg/services/signingkeys/` |
| Service-account permissions | `serviceaccounts:read` and `serviceaccounts:write` with `ScopeID` (`:serviceAccountId`). Routes are in `api.go` with `saUIDResolver`. | `pkg/services/serviceaccounts/models.go`, `pkg/services/serviceaccounts/api/api.go` |
| Glob and JMESPath libraries | `github.com/gobwas/glob` and `github.com/jmespath-community/go-jmespath` are already direct dependencies. | `go.mod` |
| Outbound HTTP | Instance-wide outbound client provider. | `pkg/infra/httpclient/provider.go` |
| Migrations | xorm migrations per domain. A golden test pins migration IDs. | `pkg/services/sqlstore/migrations/`, `migration_ids_golden_test.go` |
| Feature toggles | Registry in `registry.go`; generated `toggles_gen.go`. | `pkg/services/featuremgmt/` |
| Constitution | `.specify/memory/constitution.md` is the unfilled template. | `.specify/memory/constitution.md` |

## Decision 1: Access token format is a signed, self-contained `glwi_` token

- **Decision**: The issued token is a JWS signed with the instance's signing keys. Its claims are: `org` (organization ID), `sa` (service account ID), `pol` (policy ID), `role`, `iss` (instance root URL), `aud` (instance root URL), `iat`, `exp`, `jti`, and the platform attribution claims (repository, ref, run, project path, pipeline, subject). The wire string is the literal prefix `glwi_` followed by the JWS. The prefix lets secret scanners detect it (FR-013).
- **Rationale**: FR-026 forbids a per-request database lookup. A self-contained token carries the role and the scope, so authorization needs only signature verification plus the revocation snapshot (Decision 2).
- **Alternatives considered**:
  - Opaque random token stored hashed in a table: needs a lookup on each request. Rejected by FR-026 and SC-006.
  - Opaque token cached in memory: a cache miss after restart or on another instance forces a lookup. Rejected for the same reason.
  - Reusing the `glsa_` `api_key` table: would show on the Tokens tab, which FR-028 forbids.

## Decision 2: Revocation through a process-local state snapshot

- **Decision**: `state.go` keeps, per process, the set of active organizations (with the workload switch on), active service accounts, and active policies. It refreshes from the database every 500 ms through one query, deduplicated with `singleflight`. It is also invalidated immediately by local writes. A token is accepted only if its org, service account and policy are all active in the snapshot.
- **Rationale**: Meets SC-004 (refusal within one second) across multiple instances, because each process refreshes every 500 ms. The cost is one query per process every 500 ms, independent of request volume, so FR-026 and SC-006 hold. Matches FR-030 (revocation on disable, delete or switch-off).
- **Alternatives considered**:
  - Per-request lookup: rejected (FR-026).
  - Relying on token expiry only: an enabled-then-disabled policy would stay live for up to 12 hours. Rejected (SC-004, FR-030).
  - A pub/sub invalidation channel: more moving parts, and it cannot be relied on across Grafana Cloud deployments. Not needed at a 500 ms poll.
- **Open point for implementation**: Measure the snapshot size in large instances. The set holds only active rows, so growth is bounded by policies (20 per service account).

## Decision 3: Verification keys come from a new issuer fetcher, not from the JWT login key sets

- **Decision**: `pkg/services/workloadidentity/issuer/keys.go` fetches discovery metadata (`/.well-known/openid-configuration`) and then the JWKS from the location the metadata names (FR-016, FR-017). Built-in discovery URLs are used for github.com and gitlab.com (FR-016). Fetches use the instance's outbound HTTP client provider and follow redirects to any location (FR-017). Keys are cached per issuer for 15 minutes (FR-019). An unknown key ID triggers at most one refresh per issuer per 30 s (FR-019 and the edge case). Errors keep the HTTP status and a bounded excerpt of the body, for Check issuer (FR-035).
- **Rationale**: The existing JWT key set code is bound to the single login configuration. Refactoring it would change login behavior, which the spec excludes.
- **Alternatives considered**:
  - Reuse `auth/jwt` `keySetHTTP`: rejected for the coupling above.
  - Use the `go-jose` remote key set helper directly: it does not provide the required throttle semantics or the discovery step. Rejected.
- **Security note**: Following discovery locations to any host is the spec's choice (FR-017). Admins with Admin on a service account can point an issuer at an internal URL. This is the intended private-network use case. The response body excerpt is shown only to admins who can run Check issuer.

## Decision 4: Kubernetes policies may hold a pasted key set

- **Decision**: `issuer/keyset_pasted.go` parses a pasted JWKS when the policy stores one. Verification then uses it without network access (FR-018).
- **Rationale**: Matches the spec and the private-cluster scenario. It also removes a network dependency for clusters that cannot be reached from Grafana (SC-005).
- **Alternatives considered**: Require a reachable issuer for all Kubernetes policies. Rejected by FR-018.

## Decision 5: Storage uses three tables and an xorm migration domain

- **Decision**:
  - `workload_identity_policy`: one row per trust policy (`org_id`, `service_account_id`, name, issuer, audience, conditions as JSON, role mapping, maximum lifetime in seconds, enabled flag, created and updated by and when, optional pasted key set as JSON). Index on `(org_id, issuer, enabled)` for exchange lookup, and on `(org_id, service_account_id)` for list.
  - `workload_identity_exchange`: one row per exchange, successful or failed (`org_id`, `service_account_id`, `policy_id`, policy name snapshot, outcome, reason, claims JSON, presented identity token (see Decision 9), issued token ID, role, expiry). Index on `(org_id, service_account_id, id)` for newest-first listing and pruning.
  - `workload_identity_org`: one row per organization (`org_id`, enabled flag). A missing row means the default, which is on for Cloud from 2027-03-01 and off for self-managed. The default is decided by configuration.
- **Rationale**: Follows the xorm migration domains already in `pkg/services/sqlstore/migrations/`. Deleting a policy keeps history with the policy name snapshot, which matches the edge case "Deleting a policy keeps its exchange history, with the policy shown as deleted".
- **Alternatives considered**: Reuse the `kv_store` table for the org switch: rejected because it has no typed columns or indexes for the exchange lookup. Store policies as JSON on the service account: rejected because it makes the 20-policy limit and the last-used query awkward.

## Decision 6: Policy selection and condition evaluation

- **Decision**: Exchange loads enabled policies for the token's issuer in the organization. If the request names a service account, only that account's policies are considered. The most specific policy wins: the one with the most conditions. On a tie, the most recently updated policy wins. Conditions are `equals`, `glob` (using `gobwas/glob`), and `in` (membership in a list). Claim values are compared as strings. Evaluation collects every failing condition with expected and actual values, for the failure description (FR-020).
- **Rationale**: Matches FR-010, FR-011, the edge-case tie-break rules and FR-020.
- **Alternatives considered**: Evaluate every policy and combine results with OR. Rejected: the spec requires choosing one policy, and the failure text must name the most specific one.

## Decision 7: Exchange rate limit is per process

- **Decision**: `ratelimit.go` implements a token bucket keyed by issuer and subject, with a capacity of 600 per minute. Each process enforces its own bucket. A refused exchange returns a message containing the retry time (edge case).
- **Rationale**: Exchanges are infrequent compared with API requests, and a per-process bucket needs no database or shared store. It bounds abuse per process.
- **Alternatives considered**: A shared counter in the database: an extra write per exchange, and it still needs a clock. Rejected for now.
- **Known limitation**: With N instances the effective limit can reach N times 600 per minute. The spec does not state whether the limit is global or per instance. This plan treats it as per instance and records the limitation for the spec author. Tests use `testing/synctest` for the window.

## Decision 8: Public exchange endpoint and management routes

- **Decision**:
  - Public exchange: `POST /api/workload-identity/token`, accepting a form-encoded body that follows RFC 8693 token exchange fields (`grant_type`, `subject_token`, `subject_token_type`), plus optional `service_account_uid` (FR-011) and `lifetime` in seconds (edge case). Success returns RFC 6749 style JSON. Failure returns `invalid_grant` with an `error_description` (FR-014). It needs no authentication middleware.
  - Management: under `/api/serviceaccounts/:serviceAccountId/workload-identity/...` (policies, check-policy, check-issuer, exchanges), protected by the existing `serviceaccounts:read` and `serviceaccounts:write` evaluations with `ScopeID` (FR-037, FR-038). Organization switch: `/api/workload-identity/settings`, restricted to organization admins.
- **Rationale**: Routes follow existing `/api/serviceaccounts` patterns, RFC 8693 is an established grammar, and the public path matches how other token endpoints are named. The exact paths are recorded in the contracts.
- **Alternatives considered**: Under `/apis/` (App SDK). Rejected because the feature is a small HTTP surface inside the existing service-account API, and the App SDK kind work would add complexity without value at preview.

## Decision 9: What the exchange history stores about the presented token

- **Decision**: The history stores the identity token's decoded claims. It also stores the presented token as an encrypted secret, so Check policy can rerun it (FR-031, FR-033). Failure descriptions and logs never include the raw token (FR-023). The encryption uses the instance secrets service already used for other stored secrets.
- **Rationale**: FR-031 requires the presented identity token in history, and FR-033 requires that it can be re-checked. Encryption at rest limits exposure of a token that is still valid until its own expiry.
- **Alternatives considered**: Store only the claims. Rejected because FR-031 and FR-033 need the token. Store it in plain text. Rejected for security reasons.
- **Open point**: The retention of presented tokens is the same as history retention (500 rows). Security review should confirm this before GA.
- **Security review outcome (T092)**: The code was reviewed against this decision.
  - **Confirmed.** The token is stored encrypted through the secrets service (scope `workload-identity`). No route returns it: the history list omits it, Check returns results without it, and a test scans log lines and error text for it (T091). Only Check decrypts it, and Check needs `serviceaccounts:write` on the account. A successful Check issues no token and writes no row.
  - **Confirmed, bounded.** For a live service account, history is held to 500 rows and pruned every 5 minutes, so a presented token is kept for at most that window.
  - **Gap 1, open.** Rows of a deleted service account or organization are never removed. Nothing deletes them, and the prune trims only histories over 500 rows, so a short history is kept indefinitely. The tokens stay encrypted and unreachable through the API. Decision needed: delete history with the service account and organization, or keep it for audit.
  - **Gap 2, open.** The public exchange records refused tokens, including tokens whose signature does not verify. The rate limit runs after verification, so these are not limited. Anyone who can name an issuer that has a policy can fill that service account's 500-row history and push out real entries. Decision needed: store only the claims for tokens that fail verification, or limit history writes per issuer.
  - **Gap 3, open.** `pkg/services/secrets` is deprecated for multi-tenant APIs (see the implementation notes in `tasks.md`). Confirm the choice before GA.
  - **Conclusion.** No path returns or logs the plaintext token. Gaps 1 and 2 are open, and each needs a product decision before GA.

## Decision 10: Constitution gates taken from `AGENTS.md`

- **Decision**: `.specify/memory/constitution.md` is unfilled. The plan's gates come from `AGENTS.md` and the directory rules it lists.
- **Rationale**: The gates in `AGENTS.md` are concrete and enforced by review. They cover testing, separate frontend and backend PRs, metrics, migrations and feature toggles.
- **Action for the project owner**: Fill in the constitution (`/speckit-constitution`) so that later Spec Kit steps have project principles to check against.

## Decision 11: Metrics and logs

- **Decision**: New Prometheus metrics in `metrics.go`, registered once:
  - exchange count by `outcome` (enumerated: `success`, `invalid_grant`, `rate_limited`, `disabled`) and `issuer_type` (enumerated: `github`, `gitlab`, `kubernetes`, `oidc`).
  - exchange duration histogram by `outcome`.
  - issuer fetch errors by `issuer_type` (not issuer URL).
  - tokens issued by `role` (`Viewer`, `Editor`, `Admin`).
  Every exchange is logged on the server with service account and policy IDs. Requests made with a workload token carry attribution claims in the request log (FR-042).
- **Rationale**: FR-043 requires these breakdowns. The labels are bounded, which keeps cardinality safe (`AGENTS.md` metrics rule and `contribute/backend/instrumentation.md`).
- **Alternatives considered**: Issuer URL as a label: rejected, since it is user-controlled and unbounded.

## Decision 12: Audit log and role mapping validation

- **Decision**: Policy changes and successful exchanges are written through an audit hook. Enterprise provides the sink; OSS uses a no-op. Role mapping is validated on save by evaluating it against a sample token shape. The result must be `Viewer`, `Editor`, `Admin`, or empty (edge case: unknown values fail the exchange with a clear message).
- **Rationale**: FR-041 requires the audit log on Enterprise. Validation on save catches the common error early and is consistent with the JWT login behavior.
- **Alternatives considered**: Only validate at exchange time: rejected because the spec wants a clear message for policy authors.

## Decision 13: Frontend follows the existing service-account pages

- **Decision**: The Trust policies, Exchanges and organization switch UIs are added beside the existing service-account pages under `public/app/features/serviceaccounts/`. Data access uses RTK Query, following the repository's frontend patterns. The UI renders claim and policy values as text only.
- **Rationale**: Matches the repository's structure and the XSS rule in `AGENTS.md`.
- **Alternatives considered**: A separate app under `apps/`: rejected for the reasons given in plan.md.

## Resolved NEEDS CLARIFICATION items

| Technical Context item | Resolution |
|---|---|
| Storage format for policies and history | Decision 5 |
| Token format and revocation | Decisions 1 and 2 |
| Issuer key handling | Decisions 3 and 4 |
| Rate limit scope | Decision 7 (per process; limitation recorded) |
| Routes and request shapes | Decision 8 and `contracts/` |
| Metrics and logging | Decision 11 |
| Constitution gates | Decision 10 |

No NEEDS CLARIFICATION item remains.
