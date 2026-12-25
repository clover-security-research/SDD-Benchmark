# Research: Workload Identity for Service Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

No clarification was available during this run. Each decision below was made by the planner from the
codebase evidence cited, and is recorded here so reviewers can overturn it. Items marked **Spec tension**
need a product decision before implementation of that part starts.

## R1. Token format and verification path

**Decision**: The workload token is a compact JWT signed with the instance's existing signing key (the
`signingkeys` service, `GetOrCreatePrivateKey` with the default key ID), carried as `glwi_` + JWT. It is
verified locally with the same key set; no database read happens per request (FR-020).

**Rationale**: FR-020 requires that the token alone carry the organization, service account, role and
attribution claims. A self-contained signed token is the only option that meets this without a lookup.
The `signingkeys` service is already shared across instances through its database store
(`pkg/services/signingkeys/signingkeysimpl/service.go`), and the spec's Dependencies section says to reuse it.
The `signingkeys` package documents RSA-only support, so the token uses RS256.

**Alternatives considered**:
- Opaque random token with a database lookup per request: rejected, violates FR-020 and SC-007.
- HMAC with a configured secret: rejected, no key rotation path and no published key set.
- Reusing `auth.extended_jwt` verification: rejected, that path verifies tokens from one configured JWKS
  URL and carries no organization-scoped role; it stays a separate client.

## R2. Verifying identity tokens from many issuers

**Decision**: A new key fetcher inside the workload identity package. It caches key sets per issuer for
15 minutes, refreshes at most once per 30 seconds per issuer on an unknown key ID, and uses go-jose v4 for
parsing and verification (the library already used by `pkg/services/authn/clients/ext_jwt.go`).

**Rationale**: `authlib.NewKeyRetriever` (used by `ext_jwt.go` and `authn/token.go`) is built around one
configured JWKS URL. The JWT login key set in `pkg/services/auth/jwt/key_sets.go` is bound to the single
`[auth.jwt]` configuration. Neither gives per-issuer caching and refresh throttling, so both are unsuitable
as-is. Discovery for GitHub and GitLab.com uses the published discovery documents (FR-014).

**Alternatives considered**: Extending `pkg/services/auth/jwt` to hold many issuers. Rejected: it changes the
JWT login path, and the spec says that path must not change.

## R3. Role-mapping expression language

**Decision**: JMESPath, through `github.com/jmespath-community/go-jmespath`, which is already a direct
dependency (`go.mod`, and used in `pkg/util/json.go`). The expression is compiled when the policy is saved
and evaluated against the token's claims at exchange time. The result must be the string `Viewer`, `Editor`,
`Admin`, or null/empty (FR-006, User Story 4).

**Rationale**: It avoids a new direct dependency and keeps mapping expressions side-effect free. The spec's
examples (for instance, "Admin when the ref is the main branch") map cleanly to a JMESPath conditional.

**Alternatives considered**: CEL (`github.com/google/cel-go`). It is present only as an indirect dependency,
so adopting it adds a new direct dependency and a larger evaluator surface. Rejected for the preview; can be
revisited.

## R4. Glob operator

**Decision**: A small in-repo matcher where `*` matches any run of characters (including `/`) and `?` matches
one character. Matching is anchored to the full value.

**Rationale**: `path.Match` treats `/` as a separator, which breaks Kubernetes subjects such as
`system:serviceaccount:ns:name` and GitHub `repo:org/name:*` patterns. A new glob dependency is not needed for
two wildcards.

## R5. Storage and schema

**Decision**: Three new tables, created by a migration file in `pkg/services/sqlstore/migrations/`
(following `apikey_mig.go`):
- `workload_identity_policy`: trust policies (see data-model.md).
- `workload_identity_exchange`: exchange history.
- `workload_identity_org_setting`: one row per organization that has turned the feature on (absence means off).

**Rationale**: Policy and history are relational and org-scoped, and need indexes for issuer lookup and
per-service-account pruning. A row-per-enabled-org table avoids a schema change to the organization table and
gives the org-admin switch a clear default (off), matching the spec.

**Alternatives considered**: Storing the org switch in preferences or a generic key-value store. Rejected:
no key-value service exists to build on, and preferences have a different permission model.

## R6. Permissions

**Decision**: No new accesscontrol actions. Reuse the existing service-account permissions:
- View (`serviceaccounts:read` on the service account scope): list policies and exchange history.
- Admin (`serviceaccounts:write` on the service account scope): create, edit, enable, disable, delete, policy
  check, and issuer check.
- Org admin for the organization-level switch and for managing any service account.

**Rationale**: The fixed roles in `pkg/services/serviceaccounts/manager/roles.go` already grant reader and
writer permissions to the existing roles, so FR-033 is met with no role migration. Adding actions would
require new fixed-role registrations and a permission migration for no gain.

## R7. Authentication entry point for `glwi_` tokens

**Decision**: A new authn client, `ClientWorkloadIdentity`, in `pkg/services/authn/clients/`. It claims
requests whose bearer token starts with `glwi_`. It is registered in `pkg/services/authn/authnimpl/registration.go`
**before** the API key client, which otherwise attempts a database lookup for any bearer token.

**Rationale**: Mirrors how `ExtendedJWT` and `APIKey` are registered. Registration order is what keeps
`glwi_` tokens from reaching the database-backed client.

## R8. Exchange endpoint and authentication

**Decision**: `POST /api/workload-identity/token`, form-encoded, implementing the RFC 8693 request fields
(`grant_type`, `subject_token`, `subject_token_type`, optional `service_account` selector). It is registered
without session or API-key middleware, because the identity token is the credential (FR-008, FR-030).

**Rationale**: The request has no organization context. The organization is derived from the matched policy's
service account, which is why the wrong-organization check (FR-019) is enforced at token use, not at exchange.

## R9. Rate limit and history pruning

**Decision**: A sliding-window limiter in process memory, keyed by issuer and subject, with the subject read
from the unverified claims before signature verification (the spec's Assumptions accept this as a load control).
History pruning runs in a background loop at least every 10 minutes, keeps the newest 500 records per service
account, and deletes records in batches so a concurrent insert is never removed.

**Rationale**: Both limits are operational controls. They do not need cross-instance coordination for the
preview. The per-instance nature of the limit is recorded as a risk.

## R10. Observability

**Decision**: Counters for exchanges by outcome and a bounded reason class, a histogram for exchange latency,
and counters for issuer key fetches by outcome. Labels never include policy names, subjects, or issuer URLs.
Registration follows `contribute/backend/instrumentation.md`, which AGENTS.md requires for any new metric.

**Rationale**: Subject and issuer are unbounded label values and would break cardinality rules. The exact
metric names are finalized in the instrumentation review.

## R11. Feature toggle

**Decision**: A new toggle `workloadIdentity` in `pkg/services/featuremgmt/registry.go`, stage experimental,
default off, generated with `make gen-feature-toggles`. Do not confuse it with the existing
`workloadIdentityEnabled` frontend setting, which belongs to Azure.

## R12. Frontend location

**Decision**: Trust policies and the Exchanges tab live in `public/app/features/serviceaccounts/`, beside
`ServiceAccountPage.tsx`, with a new `components/` folder for the policy form, preset picker, check tool, and
history table. This is a separate pull request from the backend work (AGENTS.md).

## Spec tensions (need product decision before implementation)

1. **Unmatched exchanges vs FR-029.** FR-029 requires every exchange, successful or failed, to be recorded in
   the exchange history. The history is per service account (FR-025), so a token whose issuer has no enabled
   policy has no service account to attach to. **Decision used in this plan**: such refusals are recorded in
   the server log only, and the history gets every exchange that resolved to a service account (including
   named-service-account mismatches and failed conditions on a candidate policy). Confirm or widen to an
   organization-level history.
2. **Stored identity tokens (FR-016 and FR-025).** The presented identity token is stored in the history so
   managers can run the policy check. **Decision used**: store as the spec requires, restricted to readers of the
   service account, removed with the record. Recommend a security review of encryption at rest. (Assumptions
   already flags this for Access Control review.)
3. **Role mapping can raise the role.** Already flagged in the spec. The plan follows the spec and adds a
   preview of the resulting role in the UI before save. Capping is left open.
