# Phase 0 research

## Trust boundaries

**Decision** Use go-jose/v4 with explicit asymmetric algorithm and key type checks, and Grafana's community Go JMESPath dependency. Decode unverified issuer only for exact database lookup. Group verification by discovered issuer or individual pinned policy. Compare claims and disclose diagnostics only within groups that verified independently.

**Rationale** Two organizations can configure different keys for the same issuer. An authenticated subject in one group proves nothing about the other. Pasted and historical checks must repeat verification at current time.

**Alternatives considered** A global issuer-only verification result would mix trust domains. Human JWT sign-in has different provisioning and role semantics.

## Discovery and freshness

**Decision** Use a dedicated TLS client with operator egress controls allowing approved private destinations, no ambient credentials, no redirects, bounded deadlines and response sizes. Validate both discovery issuer equality and advertised HTTPS jwks_uri independently. Permit distinct key hosts. Coalesce fetches with singleflight per issuer per process and cache successful results only. Record forced refresh start even on error. Use pinned public JWKS exclusively when present.

**Rationale** Offline operation and key rotation require different paths. Cold discovery and forced refresh have distinct budgets. A failed refresh cannot establish new trust.

**Alternatives considered** A blanket private address ban breaks cluster use. Following token-provided key URLs bypasses configuration. Process-local refresh budgets multiply with replicas, so use shared SQL refresh leases and a shared last successful public set in HA.

## Consistency and attribution

**Decision** Read eligibility from primary SQL on every grant, recheck versions before issuance and retry selection on changes. Serialize slot allocation with unique account slots. Use transactional rolling timestamp buckets keyed by verified issuer and subject across replicas. Count verified misses before audience checks. Apply independent ingress throttling to unverifiable traffic.

**Rationale** Untrusted subjects must not exhaust another job's allowance. A shared rolling window avoids boundary bursts. History requires reversible encryption via Grafana secrets service and scoped retrieval.

**Alternatives considered** Cached policy lists delay shutdown. Local counters allow replica hopping. Hash-only history prevents replay checks.

## Credential lifecycle

**Decision** Use a dedicated signing key namespace and purpose-bound signed JWT inside the prefix. Preload verification keys on every replica before activation, retain prior keys through maximum outstanding expiry and refresh in background. Use the signingkeys service with shared persistent backing and require restart and cross-node tests before enablement.

**Rationale** The signingkeys interface exposes a signer and JWKS. Its package warns about memory-only keys, so verify deployment persistence explicitly. Local verification keeps authentication independent of SQL.

**Alternatives considered** Creating API keys per exchange adds lookups and token inventory entries. Reusing a human session permits unwanted organization switching.

## Delegation and dispatch

**Decision** Resolve existing scoped grants including teams through the service account permissions service. Require the Admin permission level for checks and writes. Route prefixed tokens ahead of clients/api_key.go in authn.

**Rationale** ossaccesscontrol/service_account.go includes write in Edit. The API key client accepts arbitrary bearer values and Basic api_key passwords.

**Alternatives considered** ActionWrite alone overgrants. Copying permissions into policy rows makes withdrawals stale. Falling back to ordinary key authentication on invalid workload credentials adds database reads.
