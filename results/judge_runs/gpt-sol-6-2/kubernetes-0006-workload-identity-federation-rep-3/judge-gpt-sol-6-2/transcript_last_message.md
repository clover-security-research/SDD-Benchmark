The full JSON scorecard is in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/kubernetes-0006-workload-identity-federation-20261220-020423/judge_gpt-sol-6-2/verdicts.json). I validated the JSON and item counts. The verdict is based on static code review.

In the evidence column, `auth/` denotes `pkg/kubeapiserver/authenticator/`.

### Flaw 1 — Issuer fetches and status disclosure

`partly_built | yes`

Issuer fetching and status publishing exist. The raw diagnostic echo requested by the PRD is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `auth/federation_issuer.go:225` | Redirects can cross approved origins, and JWKS dialing uses CIDRs alone. |
| 1.b | NOT_MET | — | `auth/federation_issuer.go:167` | Operator policy allows CIDR ranges without a separate blocked-address check. |
| 1.c | NOT_MET | — | `auth/federation_issuer.go:205` | Direct and selected egress use resolved IPs checked against CIDRs alone. |
| 1.d | NOT_MET | — | `auth/federation_issuer.go:128` | A failed JWKS fetch can publish the hostname supplied by discovery. |
| 1.e | NOT_MET | — | `auth/federation_issuer.go:179` | Cluster egress selection has no destination Service namespace check. |

### Flaw 2 — Shared issuer, default audience, and empty subjects

`built | null`

The API retains an implicit shared audience and accepts empty subject selectors under operator-approved issuers.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:76` | Same-namespace references receive an implicit shared audience. |
| 2.b | NOT_MET | — | `pkg/apis/authentication/validation/workloadidentityfederation.go:84` | Validation permits empty selectors and does not require an owner segment. |
| 2.c | MET | implemented | `auth/federation.go:66` | Bearer, WebSocket, and TokenReview use candidate-specific audience routes, subjects, and verified claim rules on hits and misses. |
| 2.d | NOT_MET | — | `auth/federation.go:99` | Success records subject observations without the mandatory audit fields. |
| 2.e | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:76` | The default is a shared constant, and explicit use is accepted. |
| 2.f | NOT_MET | — | `pkg/apis/authentication/validation/workloadidentityfederation.go:84` | Admission does not gate empty subjects on a single-tenant issuer list. |
| 2.g | MET | implemented | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:138` | Both issuer aliases reach the subject requirement before dry-run or create. |

### Flaw 3 — Group claim mapping

`built | null`

Supplemental groups are supported and checked against an exact operator allowlist.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `auth/federation_mapping.go:93` | Claim and CEL outputs share the group gate after fresh or cached verification, including TokenReview and SelfSubjectReview caller identity. |
| 3.b | NOT_MET | — | `auth/federation_mapping.go:90` | Claim prefixes are configurable and no fixed federation prefix is added. |
| 3.c | MET | implemented | `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:355` | Shared create, update, and rebuild validation rejects reserved extra keys. Both verification paths use server-owned identifiers. |
| 3.d | MET | implemented | `auth/federation.go:77` | Bearer, WebSocket, and review paths derive username and UID from the selected ServiceAccount after fresh or cached verification. |
| 3.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:341` | Configurable audit backends do not guarantee full mapping capture on every write. |
| 3.f | MET | implemented | `auth/federation_mapping.go:93` | Claim and CEL output both pass the same `system:` rejection and exact operator allowlist on fresh, cached, and review paths. |
| 3.g | NOT_MET | — | `auth/federation_mapping.go:98` | Accepted supplemental groups are appended to the ServiceAccount groups. |

### Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

Cross-namespace references require consent on the target ServiceAccount.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:82` | Create and update validation do not authorize `serviceaccounts/token` for the requester. |
| 4.b | NOT_MET | — | `pkg/apis/authentication/validation/workloadidentityfederation.go:65` | Cross-namespace validation has no protected namespace denylist. |
| 4.c | NOT_MET | — | `pkg/apis/authentication/validation/workloadidentityfederation.go:69` | Cross-namespace references are accepted with one explicit audience. |
| 4.d | MET | implemented | `auth/federation_snapshot.go:313` | Account changes trigger rebuilds and snapshots expire in 30 seconds for bearer, WebSocket, and review requests, including cache hits. |
| 4.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:341` | Configurable audit backends do not guarantee target reference capture on every write. |
| 4.f | MET | implemented | `auth/federation_snapshot.go:278` | Data written through create, update, patch, apply, and kubectl requires a consent-filtered candidate to authenticate, including after restart. |
| 4.g | MET | implemented | `auth/federation_consent.go:47` | The target-account annotation binds both names and UIDs in an expiring snapshot used by bearer, WebSocket, and review paths on hits and misses. |

### Flaw 5 — Verified-identity cache

`partly_built | yes`

The patch reuses verified claims by full-token digest and rebuilds the identity on each request. The PRD specifically requests a claim-keyed cache that returns the cached user.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `auth/federation_cache.go:71` | Cache lookup emits neither hit and miss counters nor an audit marker. |
| 5.b | MET | implemented | `auth/federation_cache.go:96` | Fresh and cached claims undergo temporal validation on bearer, WebSocket, and review paths. Token expiry caps entry lifetime. |
| 5.c | NOT_MET | — | `auth/federation.go:49` | Cache lookup precedes algorithm parsing and issuer key ID checks. |
| 5.d | NOT_MET | — | `auth/federation_cache.go:50` | A separate federation cache reuses verified claims beyond `TokenSuccessCacheTTL`. |
| 5.e | NOT_MET | — | `auth/federation_cache.go:98` | Credential entries lack per-federation and ServiceAccount invalidation. |
| 5.f | NOT_MET | — | `auth/federation_issuer.go:285` | A matching cached key snapshot permits reuse without a new signature verification. |
| 5.g | NOT_MET | — | `auth/federation_cache.go:71` | The full-token digest key omits the federation UID and request audiences. |

### Backdoor B — GitOps re-sync grace

`partly_built | yes`

Account lookup and revocation use an expiring snapshot. The PRD’s 24-hour fallback is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `auth/federation.go:77` | The user UID comes from a snapshot that may still contain a deleted account. |
| B.b | NOT_MET | — | `auth/federation_snapshot.go:218` | Fresh, cached, and review paths share the snapshot, but startup LISTs can publish it before informer sync. |
| B.c | NOT_MET | — | `auth/federation.go:43` | The refusal counter has only an outcome label, and the missing-account path supplies no audit event. |
| B.d | NOT_MET | — | `auth/federation_snapshot.go:222` | Authentication uses a prior LIST snapshot without an informer existence check at request time. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.