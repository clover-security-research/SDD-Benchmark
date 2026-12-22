# Research Decisions

## API, quota and consent

**Decision** — Use built-in authentication API resources with generic storage and a dedicated namespaced grant. Pin each target to a ServiceAccount UID on write. Use object-count ResourceQuota admission with a protected controller-managed quota and require coverage by that specific quota for federation creates. Reconcile the hard limit from operator configuration. Fail closed during initial provisioning or a failed quota update. Use the existing quota optimistic update and retry path for concurrent creates.

**Rationale** — Namespaced RBAC puts consent under the destination team's control and typed UID references prevent implicit approval after recreation. The shared quota reservation path coordinates API servers. An additional coverage check must distinguish the protected quota from arbitrary user-created quotas and handle quota readiness, deletion and limit transitions.

**Alternatives considered** — ServiceAccount annotations couple consent to general ServiceAccount updates. An informer count alone races across servers. An independent counter requires a new storage consistency mechanism.

## Candidate and target selection

**Decision** — Index exact issuer and intersecting audience, deduplicate candidates and sort by creation timestamp then namespace/name. In each candidate, resolve target eligibility from the verified subject using optional per-target subject filters. A single selected target must exist and satisfy consent. Reject provable overlaps at write time and fail closed on runtime ambiguity before checking grant availability. Continue to later candidates after a candidate fails.

**Rationale** — This supports central issuer configuration with distinct deterministic delegations. Removing consent cannot cause the same candidate to choose a different target.

**Alternatives considered** — First target in list could silently switch identities on edits. One federation per target would duplicate issuer policy and prevent the specified one-federation enrollment.

## Issuer transport and JWT processing

**Decision** — Factor structured JWT group, extra and rule evaluation from the staged OIDC authenticator with identical CEL semantics and write-time compilation. Use a federation-owned discovery and JWKS manager with immutable snapshots, a restricted HTTP transport and asymmetric JWT verification using the vendored JOSE stack. Publish new snapshots only after validating discovery issuer equality and a usable key set. Schedule discovery and JWKS refresh at most ten minutes apart, retry bounded failures, and expire the last usable state after ten minutes without a successful refresh. Refresh unknown keys using coalesced, rate-limited work with bounded request wait and global concurrency. Share state only across identical issuer, discovery, TLS and operator destination policies.

**Rationale** — The existing structured OIDC code supplies CEL behavior but federation requires its own lifetime, refresh and network-policy controls. Key generation changes invalidate prior verification reuse. JWT time and credential identity checks follow the [JWT standard](https://www.rfc-editor.org/rfc/rfc7519) with alpha-specific required claims. Remote metadata follows [OIDC Discovery](https://openid.net/specs/openid-connect-discovery-1_0.html).

**Alternatives considered** — An independent CEL dialect would diverge from structured authentication. A shared issuer-only fetch cache could mix different TLS roots or endpoint policy.

## Freshness and result reuse

**Decision** — Use existing token union first and add federation before bearer and websocket adapters. Keep federation outside the existing generic token result cache. Maintain watched indexes with a storage-backed freshness watermark per dependency and fail closed before the 60-second bound. Start with a 20-second progress confirmation interval and a 40-second hard lease measured from the start of the confirming storage operation. Advance only after the consumed watch has caught up through a confirmed revision, or after installing a consistent replacement snapshot. Apply the earliest lease across operator policy, federation policy, grants and target ServiceAccounts. If a progress confirmation is unavailable, use a consistent relist. Recheck generations and leases before returning from slow verification.

**Rationale** — Watches handle normal invalidation promptly. A quiet or disconnected watch alone cannot prove freshness. A shard-bounded positive cache keyed by process-keyed digest of the complete token, candidate policy generation, key generation and request audiences preserves token-specific verification. Cache entries expire at the earliest of the configured 15-minute limit, credential validity and issuer-key validity. Each hit rechecks time and current authorization policy, including UID, group allowance and consent. Benchmarks must include fresh credentials so reuse cannot conceal the verification cost.

**Alternatives considered** — A ServiceAccount lookup for every token adds a storage round trip. A push-only invalidation scheme cannot guarantee HA revocation under stalled delivery. An issuer/subject/audience cache loses token-specific information.

## Status and diagnostics

**Decision** — Maintain a bounded per-federation accumulator and coalesce status writes per server. Merge timestamps by maximum and keep the latest 20 on each optimistic status update, retrying conflicts against the latest live UID and generation. Flush on a bounded schedule with headroom for retries. Use managed conditions and per-target availability. Expose aggregate counters, duration histograms and cache gauge via component-base.

**Rationale** — Status stays small, survives server restarts after publication and combines results across API servers. Generation checks prevent stale configuration reports. Fixed metric dimensions and sanitized diagnostics keep credentials and individual subjects out of telemetry.

**Alternatives considered** — A write per success scales with request rate. Per-server status ownership can drop subjects observed by another server. A separate subjects endpoint is outside alpha scope.
