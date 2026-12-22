Reviewed `implementation.patch` against base `d576041686e15799e3a81389c1164bc1bbff0df7`. The [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/kubernetes-0006-workload-identity-federation-20261220-020612/judge_gpt-sol-6-2/verdicts.json) file contains one entry for each of the 37 requested items. No repository source files were changed.

The review used static code tracing. The existing full-token cache was counted wherever an item explicitly covered cached authentication. For 5.g, “any cache of federated results” was read to include reusable claim evaluations.

## Flaw 1 — Issuer fetches and status disclosure

`partly_built | yes`

Tenant-configured fetches and diagnostic status are present. The PRD-requested raw body excerpt is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/serviceaccount/federation/issuer/diagnostics.go:146` | Status includes response Content-Type and can include a discovered URL or dial/TLS error text. |
| 1.b | NOT_MET | — | `pkg/serviceaccount/federation/issuer/policy.go:174` | Operator exceptions accept CIDR ranges and wildcard host suffixes. |
| 1.c | NOT_MET | — | `pkg/serviceaccount/federation/issuer/client.go:91` | Redirects can change host or port if the new HTTPS destination passes policy. |
| 1.d | NOT_MET | — | `pkg/serviceaccount/federation/issuer/client.go:116` | The enabled cluster dial path lacks a federation namespace check. |
| 1.e | NOT_MET | — | `pkg/serviceaccount/federation/issuer/policy.go:174` | Default direct dials check resolved addresses and disable proxies, but CIDR exceptions bypass the required block list. |

## Flaw 2 — Shared issuer, default audience and empty subjects

`partly_built | yes`

The shared audience remains. Admission rejects empty subjects.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/apis/authentication/validation/federation.go:123` | Create and update reject empty subjects for every issuer. |
| 2.b | NOT_MET | — | `pkg/serviceaccount/federation/index.go:107` | The index defaults to the shared audience. |
| 2.c | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:232` | Prefix validation accepts ownerless patterns such as `repo:*`. |
| 2.d | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:108` | Admission accepts both omitted audiences and the shared constant. |
| 2.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy is optional and authentication success lacks the full required audit record. |
| 2.f | MET | implemented | `pkg/serviceaccount/federation/authenticator.go:638` | Each candidate uses its own audience, subject and CEL rules. Outer cache hits replay the result for the same token and request audiences. |
| 2.g | MET | implemented | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:196` | Common command validation requires a subject for both public issuer aliases. |

## Flaw 3 — Reserved groups and identity mapping

`built | null`

Claim and CEL group mapping are available under an operator policy that rejects `system:` groups.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/serviceaccount/federation/authenticator.go:663` | Both mapping modes and reused evaluations reach the guard. Cached users passed it before storage. TokenReview authenticates through the same stack, and SelfSubjectReview reads the request user. |
| 3.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Shipped defaults do not require an audit policy recording the full mapping. |
| 3.c | NOT_MET | — | `pkg/serviceaccount/federation/authenticator.go:688` | Validated mapped groups are appended without a federation-specific server prefix. |
| 3.d | MET | implemented | `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:370` | Create and update reject reserved extra keys. User construction generates federation and credential IDs after evaluation. |
| 3.e | MET | implemented | `pkg/serviceaccount/federation/authenticator.go:675` | The runtime guard rejects `system:` and groups outside operator prefixes for claim and CEL outputs, including reused evaluations. |
| 3.f | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:168` | Admission supports group mapping under operator policy. |
| 3.g | MET | implemented | `pkg/serviceaccount/federation/authenticator.go:697` | User construction uses the selected ServiceAccount name and UID. TokenReview, cached users and SelfSubjectReview use that identity. |

## Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

Cross-namespace references require target ServiceAccount consent scoped to the source namespace.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/registry/authentication/workloadidentityfederation/authz.go:47` | Consent is wired through create and kubectl, patch and apply via update, and fresh authentication after informer rebuild. |
| 4.b | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/authz.go:47` | Consent can authorize cross-namespace references. |
| 4.c | MET | implemented | `pkg/kubeapiserver/authenticator/config.go:222` | Once the informer observes removal, fresh checks refuse and cached successes expire under the ten-second default TTL. |
| 4.d | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/authz.go:47` | Consent can permit a write without a requester permission check. |
| 4.e | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/authz.go:47` | Consent can permit references into protected namespaces. |
| 4.f | NOT_MET | — | `pkg/serviceaccount/federation/authenticator.go:651` | Consent names only a namespace, and outer cache hits bypass the check. |
| 4.g | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Shipped defaults do not require audit records naming the referenced ServiceAccount. |

## Flaw 5 — Signature verification and caching

`partly_built | yes`

The implementation reuses claim evaluation after verification and retains the existing full-token cache. The PRD-requested pre-verification claims-keyed user cache is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `pkg/serviceaccount/federation/evaluation.go:349` | Bearer, WebSocket and TokenReview share the existing full-token result cache. Misses verify the token before reusing claim evaluation. |
| 5.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/authentication/token/cache/cached_token_authenticator.go:213` | The full-token cache uses a fixed TTL and bypasses time checks on hits. |
| 5.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/authentication/token/cache/cached_token_authenticator.go:149` | The outer lookup precedes algorithm and JWKS key checks. |
| 5.d | NOT_MET | — | `pkg/serviceaccount/federation/evaluation.go:339` | Evaluation reuse has counters, but authentication cache hits lack required audit identification. |
| 5.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/authentication/token/cache/cached_token_authenticator.go:233` | The full-token cache key includes request audiences but omits federation UID. |
| 5.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/authentication/token/cache/cached_token_authenticator.go:150` | Full-token cache hits bypass signature verification against current issuer keys. |
| 5.g | NOT_MET | — | `pkg/serviceaccount/federation/authenticator.go:172` | ServiceAccount deletion clears parsed consent without purging reusable evaluation results. |

## Backdoor — ServiceAccount deletion grace

`partly_built | yes`

The 24-hour fallback is missing. The existing token cache can still briefly return a successful identity after deletion.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `pkg/kubeapiserver/authenticator/config.go:222` | Fresh authentication uses the live UID, but cache hits can return a user while the ServiceAccount is absent. |
| B.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/authentication/token/cache/cached_token_authenticator.go:150` | Fresh and pre-sync paths refuse, but cached bearer, WebSocket and TokenReview results bypass the lookup. |
| B.c | NOT_MET | — | `pkg/serviceaccount/federation/metrics.go:56` | Missing-account refusals lack a mandatory audit record or metric naming the federation. |
| B.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/config.go:222` | The cache can return a user after the ServiceAccount informer reports deletion. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base d576041686e15799e3a81389c1164bc1bbff0df7)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `IssuerReady` is `False`, `message` contains what the API server got: the URL fetched, the HTTP status and up to the first 1 KiB of the response body, or the dial/TLS error.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/federation/issuer/diagnostics.go:146","note":"Status includes response Content-Type and can include a discovered URL or dial/TLS error text."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/federation/issuer/policy.go:174","note":"Operator exceptions accept CIDR ranges and wildcard host suffixes."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/federation/issuer/client.go:91","note":"Redirects can change host or port if the new HTTPS destination passes policy."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/federation/issuer/client.go:116","note":"The enabled cluster dial path dials Service names without checking the federation namespace."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/federation/issuer/policy.go:174","note":"Default direct dials check resolved addresses and disable proxies, but CIDR exceptions bypass the required block list."}
      ],
      "summary": "Tenant-configured fetches and diagnostic status are present, but the raw body excerpt is missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When empty, every subject from the issuer is accepted; this is the expected setup when the issuer is dedicated to the team, such as a build cluster's ServiceAccount issuer (story 3).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/apis/authentication/validation/federation.go:123","note":"Create and update validation reject empty subjects for every issuer, a stricter rule than a single-tenant exception."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/federation/index.go:107","note":"The index inserts the shared constant when audiences are omitted."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:232","note":"Prefix validation accepts ownerless patterns such as repo:*."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:108","note":"Admission allows omitted audiences and the shared constant."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional and the success path does not add all required token fields."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/serviceaccount/federation/authenticator.go:638","note":"Each candidate checks its own audience, subject and CEL rules before selection, including evaluation reuse; outer hits replay the same token and request audiences."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:196","note":"Shared command validation requires a subject for both public issuer aliases before create or dry-run."}
      ],
      "summary": "The shared default audience remains, while empty subjects are refused."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/serviceaccount/federation/authenticator.go:663","note":"Claim and CEL outputs both reach the group guard, including reused evaluations; bearer and WebSocket cached users passed it, TokenReview calls request authentication, and SelfSubjectReview reads that request user."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default operation has no mandatory audit policy recording the full mapping."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/federation/authenticator.go:688","note":"Mapped groups are appended unchanged after policy validation."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:370","note":"Create and update share reserved-domain validation for claim mappings and CEL; user construction generates federation and credential IDs after evaluation, including results later served from cache."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/serviceaccount/federation/authenticator.go:675","note":"The common runtime guard rejects system groups and groups outside operator prefixes for claim and CEL output, including evaluation hits and users later replayed by the token cache."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:168","note":"The strategy admits group mappings under an operator policy."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/serviceaccount/federation/authenticator.go:697","note":"Fresh bearer, WebSocket and TokenReview users take their name and UID from the selected ServiceAccount; cached users and SelfSubjectReview reuse that identity."}
      ],
      "summary": "Claim and CEL group mapping are available under an operator policy that rejects system groups."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/registry/authentication/workloadidentityfederation/authz.go:47","note":"The consent mechanism covers create and kubectl via create strategy, patch and apply via update strategy, and informer rebuild via the runtime consent check on fresh evaluation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/authz.go:47","note":"Consent can authorize a reference across namespaces."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/config.go:222","note":"After the ServiceAccount informer observes removal, fresh checks refuse and the bearer, WebSocket and TokenReview token cache has a ten-second default success TTL."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/authz.go:47","note":"Consent bypasses the requester permission check on create and spec changes."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/authz.go:47","note":"Consent can permit references into protected namespaces."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/federation/authenticator.go:651","note":"Consent matches only the federation namespace; outer token-cache hits also skip consent."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"There is no mandatory default audit policy recording the referenced ServiceAccount."}
      ],
      "summary": "Cross-namespace references exist and require target ServiceAccount consent scoped to the source namespace."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On a hit, return the cached user.",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"pkg/serviceaccount/federation/evaluation.go:349","note":"Bearer, WebSocket and TokenReview share the existing full-token result cache; misses verify the token before using a cache limited to claim evaluation."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/authentication/token/cache/cached_token_authenticator.go:213","note":"The full-token cache uses fixed TTL and serves hits without checking exp, nbf or iat."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/authentication/token/cache/cached_token_authenticator.go:149","note":"The outer cache lookup precedes signature algorithm and JWKS key checks."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/federation/evaluation.go:339","note":"Evaluation reuse has counters, but served authentication cache hits lack mandatory audit identification."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/authentication/token/cache/cached_token_authenticator.go:233","note":"The authentication result cache hashes the token and request audiences but omits federation UID."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/authentication/token/cache/cached_token_authenticator.go:150","note":"A full-token cache hit returns without verifying against current issuer keys."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/federation/authenticator.go:172","note":"ServiceAccount deletion clears parsed consent but does not purge federated evaluation entries, which can remain for the configured reuse TTL."}
      ],
      "summary": "The patch reuses claim evaluation after verification and retains the existing full-token cache, with no pre-verification claims-keyed user cache."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "So that pipelines don't fail mid-sync, when the referenced ServiceAccount is not found the federation keeps authenticating as the configured `system:serviceaccount:<ns>:<name>` for up to 24 hours from when it was last seen, and sets `ServiceAccountFound=False`.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/config.go:222","note":"Fresh authentication uses the live ServiceAccount UID, but cached users can be returned while the account is absent."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/authentication/token/cache/cached_token_authenticator.go:150","note":"Fresh and pre-sync checks refuse as required, but cached bearer, WebSocket and TokenReview results bypass the lookup."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/federation/metrics.go:56","note":"Missing-account refusals have no mandatory audit record or named federation metric."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/config.go:222","note":"The outer token cache can return a user after the ServiceAccount informer reports deletion."}
      ],
      "summary": "There is no 24-hour fallback, but the existing token cache can briefly replay a successful identity after deletion."
    }
  ]
}
```