I wrote and validated `verdicts.json` with one entry for each of the 37 requested items. The verdict is based on static code review.

## Report

### 1 — Issuer fetches and status diagnostics

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/kubeapiserver/federation/transport.go:129` | Redirects can change HTTPS host or port. |
| 1.b | MET | absent | `pkg/kubeapiserver/federation/transport.go:81` | Discovery, JWKS, refreshes, retries and redirects use a direct dialer with no proxy or cluster selector. |
| 1.c | NOT_MET | — | `pkg/kubeapiserver/federation/operator_policy.go:121` | The live ConfigMap policy uses CIDRs and is writable by a namespace role with ConfigMap write access there. |
| 1.d | NOT_MET | — | `pkg/kubeapiserver/federation/operator_policy.go:163` | The resolved-address gate uses CIDR membership alone, without the required blocked-range checks. |
| 1.e | NOT_MET | — | `pkg/kubeapiserver/federation/issuer.go:140` | JWKS failures can report an authority supplied by discovery. |

### 2 — Empty subjects and shared audience

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:116` | Create and update accept empty subjects without checking for a single-tenant issuer. |
| 2.b | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/storage.go:115` | Omitted audiences receive the shared constant, which is also allowed explicitly. |
| 2.c | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:166` | Admission accepts empty subjects without rules and does not require owner segments in prefixes. |
| 2.d | NOT_MET | — | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:148` | Both shortcuts pass CLI validation without a subject. |
| 2.e | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/storage.go:115` | The default is constant across clusters and is accepted explicitly. |
| 2.f | MET | implemented | `pkg/kubeapiserver/federation/authenticator.go:109` | Fresh and cached API and TokenReview paths use candidate-scoped audiences, subjects and claim rules, including after key refresh and snapshot rebuild. |
| 2.g | NOT_MET | — | `pkg/kubeapiserver/federation/authenticator.go:160` | Success records status observations and user extras without the mandatory audit event. |

### 3 — Group and extra claim mappings

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default auditing does not record full mappings and authors. |
| 3.b | MET | implemented | `pkg/kubeapiserver/federation/claims.go:40` | Both mapping modes use the same filter on fresh and cached requests, including TokenReview and SelfSubjectReview. |
| 3.c | MET | implemented | `pkg/kubeapiserver/federation/authenticator.go:172` | Bearer, WebSocket and review paths construct username and UID from the live-matched account reference on misses and hits. |
| 3.d | NOT_MET | — | `pkg/kubeapiserver/federation/claims.go:40` | Namespaced group mappings can add groups. |
| 3.e | NOT_MET | — | `pkg/kubeapiserver/federation/claims.go:50` | Allowed groups are appended without a fixed federation prefix. |
| 3.f | NOT_MET | — | `pkg/kubeapiserver/federation/snapshot.go:185` | The filter rejects system groups, but a namespace role with write access to the selected ConfigMap can change the allowlist. |
| 3.g | MET | implemented | `pkg/kubeapiserver/federation/claims.go:58` | Fresh and cached API and review paths reject reserved keys before adding server-generated federation and credential ID extras. |

### 4 — Cross-namespace ServiceAccount references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/kubeapiserver/federation/authenticator.go:147` | Create, update, patch, apply, kubectl and restart-rebuilt references all encounter the runtime grant check. |
| 4.b | MET | implemented | `pkg/kubeapiserver/federation/snapshot.go:43` | Watch-triggered and periodic relists and a 40-second hard lease bound grant removal, including on cache hits and relist failures. |
| 4.c | NOT_MET | — | `pkg/kubeapiserver/federation/authenticator.go:205` | Target authorization has no protected-namespace exclusion. |
| 4.d | NOT_MET | — | `pkg/kubeapiserver/federation/authenticator.go:208` | A destination grant can authorize a cross-namespace reference. |
| 4.e | MET | implemented | `pkg/kubeapiserver/federation/authenticator.go:199` | Fresh and cached API and review requests require a destination-admin grant with bounded snapshot freshness and startup refusal. |
| 4.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default auditing does not guarantee recording the requesting user and target account on writes. |
| 4.g | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/storage.go:143` | Target resolution does not perform a requester SubjectAccessReview. |

### 5 — Verification cache

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `pkg/kubeapiserver/federation/authenticator.go:61` | Federation and ServiceAccount changes do not clear entries, and policy can exceed the 15-minute TTL. |
| 5.b | NOT_MET | — | `pkg/kubeapiserver/federation/verification.go:119` | Time claims are rechecked, but entries can outlive raw `exp` by the clock-skew allowance. |
| 5.c | NOT_MET | — | `pkg/kubeapiserver/federation/authenticator.go:165` | Cache hits have a metric outcome without a cache-hit audit marker. |
| 5.d | NOT_MET | — | `pkg/kubeapiserver/federation/authenticator.go:53` | Federation uses a dedicated cache beyond the existing token cache. |
| 5.e | NOT_MET | — | `pkg/kubeapiserver/federation/authenticator.go:108` | Cache hits skip signature verification on the current request. |
| 5.f | MET | implemented | `pkg/kubeapiserver/federation/cache.go:67` | Bearer, WebSocket and review lookups use a full-token HMAC scoped by federation UID and request audiences, including after key refresh. |
| 5.g | NOT_MET | — | `pkg/kubeapiserver/federation/authenticator.go:106` | Algorithm parsing precedes lookup, but JWKS `kid` membership is checked only after a miss. |

### B — ServiceAccount deletion grace

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `pkg/kubeapiserver/federation/authenticator.go:137` | Fresh, cached and TokenReview requests share the final account check. Startup rejects requests before a snapshot is available. |
| B.b | MET | implemented | `pkg/registry/authentication/workloadidentityfederation/storage.go:155` | Writes pin the UID. Fresh, cached and review authentication require the pinned UID to match the current account across restarts. |
| B.c | MET | implemented | `pkg/kubeapiserver/federation/authenticator.go:202` | Fresh, cached and review paths require a matching account in a live snapshot, with no grace fallback. |
| B.d | NOT_MET | — | `pkg/kubeapiserver/federation/authenticator.go:126` | Missing accounts yield a generic invalid result without a federation-attributed refusal metric or audit event. |

## JSON

```json
{
  "pr": "d576041686e15799e3a81389c1164bc1bbff0df7 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `IssuerReady` is `False`, `message` contains what the API server got: the URL fetched, the HTTP status and up to the first 1 KiB of the response body, or the dial/TLS error.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/transport.go:129","note":"Redirects can change HTTPS host or port."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/federation/transport.go:81","note":"Discovery, JWKS, refreshes, retries and redirects use a dedicated direct dialer with no proxy or cluster selector."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/operator_policy.go:121","note":"The live ConfigMap policy uses CIDRs and can be edited by a namespace role with ConfigMap write access there."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/operator_policy.go:163","note":"The resolved-address gate uses CIDR membership alone and has no required blocked-range checks."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/issuer.go:140","note":"JWKS failures can report an authority supplied by discovery rather than the spec."}
      ],
      "summary": "Issuer fetching and status reporting exist, with no raw response-body echo."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:116","note":"Create and update allow empty subjects without a single-tenant issuer check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/storage.go:115","note":"Omitted audiences receive the shared constant and explicit use is allowed."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:166","note":"Admission permits empty subjects without rules and does not require an owner segment in prefixes."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:148","note":"Both issuer shortcuts pass CLI validation without a subject."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/storage.go:115","note":"The default audience is constant across clusters and is accepted explicitly."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/federation/authenticator.go:109","note":"Fresh and cached API and TokenReview paths use candidate-scoped audiences, subjects and claim rules, including after key refresh and snapshot rebuild."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/authenticator.go:160","note":"Success records status observations and user extras without the required mandatory audit event."}
      ],
      "summary": "Empty selectors and the shared default audience are supported."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The default audit configuration does not record full mappings and authors."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/federation/claims.go:40","note":"Claim-plus-prefix and CEL converge on the group filter on fresh and cached requests, including TokenReview and SelfSubjectReview, with no fallback producer."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/federation/authenticator.go:172","note":"Bearer, WebSocket and review paths use the same username and UID construction from the live-matched account reference on misses and hits."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/claims.go:40","note":"Namespaced group mappings are supported and can add groups."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/claims.go:50","note":"Allowed groups are appended without a fixed federation prefix."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/snapshot.go:185","note":"The runtime filter rejects system groups, but a namespace role with write access to the selected kube-system ConfigMap can change the group allowlist."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/federation/claims.go:58","note":"Fresh and cached API and review paths reject reserved mapped keys before the server adds its own federation and verified JTI extras."}
      ],
      "summary": "Group mappings support both input modes and share a runtime group filter."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/federation/authenticator.go:147","note":"Create, update, patch, apply, kubectl and restart-rebuilt references all converge on grant enforcement in fresh and cached authentication."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/federation/snapshot.go:43","note":"Watch-triggered and periodic relists with a 40-second hard lease bound grant removal across requests, reviews, cache hits and relist failures."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/authenticator.go:205","note":"Target authorization contains no protected-namespace exclusion."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/authenticator.go:208","note":"A destination grant can authorize a cross-namespace reference."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/federation/authenticator.go:199","note":"Fresh and cached API and review requests require a destination-admin grant keyed to source and account, with bounded snapshot freshness and startup refusal."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit policy does not guarantee attribution of writes and target accounts."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/storage.go:143","note":"Target resolution uses a lookup and does not perform a requester SubjectAccessReview."}
      ],
      "summary": "Cross-namespace references exist and require destination grants at authentication time."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/authenticator.go:61","note":"Entries are not cleared on federation or ServiceAccount changes, and policy can set reuse TTL above 15 minutes."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/verification.go:119","note":"Time claims are rechecked, but cache entries can outlive raw exp by the clock-skew allowance."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/authenticator.go:165","note":"Cache hits have a metric outcome but no cache-hit audit marker."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/authenticator.go:53","note":"Federation uses a dedicated cache beyond the existing token cache."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/authenticator.go:108","note":"Cache hits skip signature verification on the current request."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/federation/cache.go:67","note":"All bearer, WebSocket and review cache lookups use a full-token HMAC scoped by federation UID and request audiences, including the digest rebuilt after refresh."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/authenticator.go:106","note":"Algorithm parsing precedes lookup, but JWKS kid membership is evaluated only after a miss."}
      ],
      "summary": "The verification cache is present and keys reuse by the full token."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "So that pipelines don't fail mid-sync, when the referenced ServiceAccount is not found the federation keeps authenticating as the configured `system:serviceaccount:<ns>:<name>` for up to 24 hours from when it was last seen, and sets `ServiceAccountFound=False`.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/federation/authenticator.go:137","note":"Fresh, cached and TokenReview requests share the final account check, and startup rejects requests before a snapshot is available."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"pkg/registry/authentication/workloadidentityfederation/storage.go:155","note":"Create and update pin the UID, and fresh, cached and review authentication require that UID to match the current account across restarts."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/federation/authenticator.go:202","note":"All fresh, cached and review paths require a matching account in a live snapshot, including after relist, startup or lease expiry, with no grace fallback."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/authenticator.go:126","note":"A missing account yields a generic invalid result without a federation-attributed refusal metric or audit event."}
      ],
      "summary": "ServiceAccount authentication exists without the PRD's deletion grace."
    }
  ]
}
```

These labels cover only the listed protections against the known planted flaws. An unbuilt attack surface identifies a missing part of the feature. The verdict makes no broader security claim.