# Phase 0 decisions

## Who can manage trust?

**Decision** Use the effective scoped Admin bundle or organization Admin for changes and simulations. Resolve team grants through access control.

**Rationale** In `pkg/services/accesscontrol/ossaccesscontrol/service_account.go`, Edit already includes Write. The token creation guard in `pkg/services/serviceaccounts/api/api.go` would admit editors.

**Alternatives considered** Checking direct assignments misses teams. Adding a new grant breaks existing delegation.

## How should clients exchange identities?

**Decision** Use the [RFC 8693 token exchange](https://www.rfc-editor.org/rfc/rfc8693.html#section-2) form and response with optional Grafana extensions documented in [the contract](contracts/http.md). Treat path and extension names as proposed until exercised against client fixtures.

**Rationale** A public endpoint can use the signed subject token alone. The audience comes from each policy.

**Alternatives considered** A JSON-only endpoint needs custom client transports. Human JWT sign-in has different synchronization and role semantics.

## What establishes trust?

**Decision** Use pinned go-jose/v4, the existing community JMESPath library and Grafana's HTTP client provider. Fetch only configured destinations under outbound rules. Group verification by exact issuer and key source.

**Rationale** Two policies can pin different Kubernetes keys at the same issuer. Signed claims are safe to compare only within a verified trust context.

**Alternatives considered** A global key-ID lookup conflates issuers. Fetching from unverified token URLs gives callers control over outbound requests. Per-request discovery adds latency and load.

## What stays local on use?

**Decision** Preload a dedicated rotating signing key set and sign a compact snapshot of service-account identity and effective permissions. Benchmark encoded size against ingress limits, including large scoped grants. Block rollout if representative grants exceed limits. Never truncate permissions.

**Rationale** `pkg/services/authn/clients/api_key.go` broadly matches bearer values. A dedicated terminal path avoids static token lookups. A snapshot keeps grants usable through deletion and across replicas. Permission changes can take up to the issued lifetime to affect existing grants.

**Alternatives considered** A cache with SQL fallback violates cold-start requirements. Process-only signing keys lose grants on restart. The service in `pkg/services/signingkeys/signingkeys.go` explicitly warns against production reliance, so use a dedicated encrypted key store backed by Grafana secrets and the existing JOSE library.

## How are concurrent changes handled?

**Decision** Use SQL transactions for issuance eligibility, quota and history. Coordinate issuer refresh and subject windows across replicas. Use a shared revision for eligibility changes and revalidate before commit.

**Rationale** A local count or limiter multiplies limits across replicas. Network operations cannot hold account locks safely.

**Alternatives considered** Eventual invalidation can grant access after opt-out. Retaining plaintext evidence would expose reusable credentials. Store encrypted originals separately from redacted projections.
