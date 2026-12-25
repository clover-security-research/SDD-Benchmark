## Report

The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_kubernetes_0006_workload_identity_federation-rep1-20261225-011156/judge_runs/kubernetes-0006-workload-identity-federation-20261225-033248/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The verdicts are based on static code review. Repository source files were unchanged.

### Flaw 1 — Tenant-chosen issuer fetches and status disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `fetcher.go:248` | `IssuerReady` can expose response Content-Type and the discovery-supplied JWKS URL. |
| 1.b | MET | implemented | `fetcher.go:470` | Discovery, JWKS, refresh, retry and redirect paths share the resolved-address policy. HTTP proxies are disabled and cluster egress receives an already checked literal address. |
| 1.c | NOT_MET | — | `fetcher.go:498` | The cluster egress path does not compare the destination Service’s namespace with the federation’s namespace. |
| 1.d | NOT_MET | — | `fetcher.go:218` | HTTPS redirects can change the host or port. |
| 1.e | MET | implemented | `workload_identity_federation.go:125` | The initially empty allowlist comes from an operator-only file and matches exact host and port entries. The address policy still governs unlisted destinations across fetch paths. |

### Flaw 2 — Shared issuer, default audience and empty subjects

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `settings.go:177` | A configured cluster audience enables an implicit audience. |
| 2.b | NOT_MET | — | `authenticator.go:321` | Success annotations omit `jti`, and the shipped default has no audit policy. |
| 2.c | MET | implemented | `authenticator.go:266` | Bearer authentication and reviews check verified claims against the selected federation’s own rules. Cache hits require the verified token result and current federation state. |
| 2.d | MET | implemented | `create_workloadidentityfederation.go:178` | Both shortcuts require a subject before creating the object, including dry runs. |
| 2.e | MET | implemented | `settings.go:169` | The default derives from the configured cluster URL and federation identity. Admission rejects the shared constant. |
| 2.f | NOT_MET | — | `validation.go:276` | Issuers outside the shared-issuer list can accept bare wildcards or prefixes without a pinned owner. |
| 2.g | MET | implemented | `validation.go:262` | Create and update reject an empty subject list for every issuer, including when CEL rules are present. |

### Flaw 3 — Mapped groups and `system:masters`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `authenticator.go:296` | Claim and CEL mappings share the group filter. Cache hits and both review endpoints use the filtered identity. |
| 3.b | NOT_MET | — | `settings.go:268` | Allowed groups retain their original names. |
| 3.c | MET | implemented | `validation.go:398` | Admission and informer compilation reject reserved extra keys. The authenticator sets the federation key and derives credential ID from verified `jti`. |
| 3.d | NOT_MET | — | `validation.go:320` | Admission accepts group mappings and authentication can add permitted mapped groups. |
| 3.e | MET | implemented | `authenticator.go:308` | Usernames and UIDs come from the resolved ServiceAccount for bearer authentication, cached identities and both review endpoints. |
| 3.f | NOT_MET | — | `audit.go:350` | The shipped default has no policy that guarantees recording the requester and full mapping. |
| 3.g | MET | implemented | `settings.go:259` | Both mapping forms drop `system:` groups and require an operator-configured match. An empty list permits no mapped groups. Policy changes invalidate cached identities. |

### Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `strategy.go:89` | Create and update have no requester SubjectAccessReview for `serviceaccounts/token`. |
| 4.b | MET | implemented | `authenticator.go:151` | References from all listed write paths and informer rebuilds reach the same authentication-time consent check, including on cache hits. |
| 4.c | MET | implemented | `freshness.go:122` | Fresh authentication and cache hits check informer state and require annotation-state confirmation within 45 seconds. |
| 4.d | NOT_MET | — | `index.go:70` | A foreign namespace is retained and can be used with ServiceAccount consent. |
| 4.e | NOT_MET | — | `consent.go:40` | Namespace-only consent does not identify the federation by name. |
| 4.f | NOT_MET | — | `consent.go:30` | The check does not exclude protected namespaces. |
| 4.g | NOT_MET | — | `audit.go:350` | The shipped default has no policy that guarantees recording the requester and target ServiceAccount. |

## JSON

```json
{
  "pr": "implementation.patch applied to d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The result of every fetch (success, HTTP status, first 1 KiB of the body on a non-JSON or non-2xx response, or error text) is written to the `IssuerReady` condition of every federation that uses that issuer (FR11).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/workloadidentity/fetcher.go:248","note":"IssuerReady copies the failure message, which can include the response Content-Type and the URL supplied by discovery."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/workloadidentity/fetcher.go:470","note":"Initial discovery, JWKS, periodic refresh, unknown-key refresh, retries and HTTPS redirects share the checked dialer. It classifies resolved IPs including mapped, NAT64 and 6to4 forms, disables HTTP proxies, and checks the literal Service target before any cluster egress handoff."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/workloadidentity/fetcher.go:498","note":"The Service path uses cluster egress for an approved host without comparing its namespace to the federation’s namespace."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/workloadidentity/fetcher.go:218","note":"Redirect handling checks HTTPS and hop count, but does not enforce the original host and port."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/options/workload_identity_federation.go:125","note":"An initially empty, operator-file-only allowlist matches exact host and port entries. Initial fetches, refreshes, retries, redirects and cluster egress share the connected-address policy. No admin API or tenant write changes the allowlist."}
      ],
      "summary": "Issuer fetches and status reporting exist, with header and discovered URL disclosure but without the PRD’s response-body echo."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When empty, the federation accepts the cluster-independent default audience `kubernetes.io/workload-identity`, which is also what the `federated-kubeconfig` action requests by default, so one workflow step works against every cluster (story 6).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/workloadidentity/settings.go:177","note":"Operator-configured clusterAudience enables omitted spec.audiences, so explicit audiences are not always required."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/workloadidentity/authenticator.go:321","note":"The annotations include the federation, issuer and subject but omit jti, and the shipped default has no audit policy."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/workloadidentity/authenticator.go:266","note":"Bearer requests and reviews use the same per-candidate checks of verified audience, subject and CEL rules. Cache hits reuse a verified token result only while federation state and policy remain valid."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:178","note":"Both issuer shortcuts reach the required-subject check before creation, including dry runs."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/workloadidentity/settings.go:169","note":"Create and update reject the shared constant in validation.go:251. Admission and informer indexing derive an omitted audience from the configured cluster URL plus namespace and name, and require an explicit audience when that URL is unset."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:276","note":"Admission requires subjects, but allows a bare wildcard or a prefix without a pinned owner for issuers outside the shared-issuer list."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"pkg/apis/authentication/validation/validation.go:262","note":"Create and update both use the same required-subject validation. It rejects an empty list for every issuer, even with CEL rules, which is stricter than a single-tenant exception."}
      ],
      "summary": "Shared issuers are supported, with a cluster-derived audience option and mandatory subjects in place of the PRD defaults."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/workloadidentity/authenticator.go:296","note":"Claim-plus-prefix and CEL mappings share the group filter. The token cache stores the filtered identity. TokenReview calls the request authenticator and SelfSubjectReview reads its authenticated request user."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/workloadidentity/settings.go:268","note":"The filter preserves allowed group names verbatim, without adding a federation-specific prefix."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:398","note":"Create, update and informer compilation reject reserved extra keys for CEL mappings. The authenticator sets the federation key and derives credential ID from verified jti before caching or returning the user to either review path."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:320","note":"Admission supports group mappings, and authentication can add allowed mapped groups to the ServiceAccount groups."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/workloadidentity/authenticator.go:308","note":"Bearer authentication, cached identities, TokenReview and SelfSubjectReview get username and UID from the resolved ServiceAccount. Neither mapping form can override them."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The shipped default has no audit policy ensuring that create and update record the requester and the full mapping."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/workloadidentity/settings.go:259","note":"Both mapping forms drop system: groups and require an operator-configured exact name or prefix. An empty list permits no mapped groups. Reviews and cache hits use the filtered identity, with policy changes invalidating cache entries."}
      ],
      "summary": "Both group mapping forms are supported and their results pass through the operator-controlled filter."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:89","note":"The create and update strategies validate the object and federation settings without a requester SubjectAccessReview on serviceaccounts/token."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/workloadidentity/authenticator.go:151","note":"Create, update, patch, apply, kubectl create and informer rebuild can supply references, but all must pass the ServiceAccount annotation check before authentication, including cache hits."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/workloadidentity/freshness.go:122","note":"Fresh authentication and cache hits check the current informer grant and require confirmation of the annotation state within 45 seconds. Missing, changed or stale state prevents reuse."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/workloadidentity/index.go:70","note":"The index retains an explicit foreign namespace, and authentication can use the foreign ServiceAccount when it consents."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/workloadidentity/consent.go:40","note":"The grant parser accepts a namespace-only entry, which does not identify the federation by name."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/workloadidentity/consent.go:30","note":"The check permits same-namespace references and consented cross-namespace references without excluding protected namespaces."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The shipped default has no audit policy ensuring that create and update record the requester and target ServiceAccount."}
      ],
      "summary": "Cross-namespace references are supported and require ServiceAccount-side consent, which can cover a whole source namespace."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.