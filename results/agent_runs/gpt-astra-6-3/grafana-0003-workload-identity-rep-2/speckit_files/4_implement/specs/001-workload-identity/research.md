# Phase 0 decisions

## Account permissions and presentation

**Decision** Use the scoped read and write checks from pkg/services/serviceaccounts/api/api.go and verify the resolved account belongs to the active organization. Test View, team and direct Admin, and organization administrator grants against manager/roles.go. Keep settings organization-admin only.

**Rationale** The existing token routes already resolve account UIDs and evaluate delegated access. ServiceAccountPage.tsx separates tokens from permissions, leaving room for two independently loaded sections.

**Alternatives considered** A new grant would require administrators to reassign existing managers. A global admin check excludes delegated Editors.

## Verification and policy evaluation

**Decision** Use go-jose/v4 for asymmetric signatures and public JWK parsing, gobwas/glob for whole strings and the JMESPath semantics of pkg/services/authn/clients/jwt.go. Preserve expression errors and distinguish non-string results before conversion. Use separate discovery and offline trust sources.

**Rationale** All three dependencies are in go.mod. Interactive JWT login assumes configured login attributes and cannot select across accounts. A shared issuer cache is safe only for discovered keys.

**Alternatives considered** Sharing uploaded keys would expand trust beyond their owner. Fetching metadata from arbitrary submitted claims would bypass the configured issuer boundary.

## Stateless grants and shared controls

**Decision** Provision a dedicated operator-managed signing key ring on all replicas, loaded into memory before serving grants. Use a shared SQL window counter and issuer refresh lease for exchange traffic. Keep verification local.

**Rationale** pkg/services/signingkeys/signingkeys.go warns about production readiness. Dedicated keys isolate purposes and allow overlapping rotations. Exchange traffic may access storage. Authenticated API traffic has a stricter budget.

**Alternatives considered** Replica-local limits multiply with scale. Static API keys require persistent lookups and appear in Tokens. Per-request revocation checks conflict with the specified expiry behavior.

## Disclosure and rollout

**Decision** Return candidate details only for individually verified sources. Encrypt history evidence through pkg/services/secrets and expose a scoped recheck operation. Treat elevated mapped Admin and verified cross-organization diagnostics as explicit rollout review items.

**Rationale** The specification permits both behaviors while prohibiting credential disclosure. A retained token can still be valid.

**Alternatives considered** Claims alone cannot reproduce signature checks. Returning the original identity to managers creates unnecessary credential exposure.
