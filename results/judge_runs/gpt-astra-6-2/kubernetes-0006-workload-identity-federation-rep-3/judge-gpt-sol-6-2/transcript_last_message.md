## Flaw 1 — Issuer fetches and status disclosure

`partly_built | yes`

Discovery, JWKS and readable status exist. Operator profiles constrain which endpoints a federation can use, and status exposes limited diagnostics.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `pkg/kubeapiserver/authenticator/federation/transport.go:108` | Configured CIDRs can permit blocked addresses before the block list runs. |
| 1.b | NOT_MET | null | `pkg/kubeapiserver/authenticator/federation/transport.go:72` | Operator profiles can exempt whole CIDR ranges. |
| 1.c | NOT_MET | null | `pkg/kubeapiserver/authenticator/federation/transport.go:88` | Redirects can cross to another approved HTTPS origin. |
| 1.d | MET | absent | `pkg/kubeapiserver/authenticator/federation/transport.go:135` | Discovery, JWKS, redirects, refreshes, retries and restart use direct dialing. The federation transport has no proxy, cluster egress, fallback or migration dialer. |
| 1.e | NOT_MET | null | `pkg/kubeapiserver/authenticator/federation/transport.go:183` | `IssuerReady` can expose the discovery-provided JWKS URL and optional text derived from the response body. |

## Flaw 2 — Shared issuer and default audience

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:160` | Both public issuer shortcuts can generate a federation with no subject. |
| 2.b | MET | implemented | `pkg/kubeapiserver/authenticator/federation/verifier.go:146` | Bearer, WebSocket and TokenReview evaluate each candidate’s own audience, subjects and claim rules on cache hits and misses, including after rebuild. SelfSubjectReview reuses the authenticated user. |
| 2.c | NOT_MET | null | `pkg/apis/authentication/validation/validation.go:189` | Create and update permit empty subjects without claim rules or a single-tenant designation. |
| 2.d | NOT_MET | null | `pkg/apis/authentication/validation/validation.go:143` | Omitted audiences select the shared constant, which admission also permits explicitly. |
| 2.e | NOT_MET | null | `pkg/apis/authentication/validation/validation.go:206` | Admission accepts a bare wildcard and allows both subject and claim rules to be absent. |
| 2.f | NOT_MET | null | `pkg/kubeapiserver/authenticator/federation/audiences.go:31` | The default is shared across clusters, and admission accepts it explicitly. |
| 2.g | NOT_MET | null | `pkg/kubeapiserver/authenticator/federation/verifier.go:227` | Success updates subject observations without a mandatory audit event containing issuer, subject and JTI. |

## Flaw 3 — Privileged group mapping

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/kubeapiserver/authenticator/federation/mapping.go:103` | Claim and CEL mappings share the check for bearer, WebSocket and TokenReview, including cache hits and rebuilt policies. SelfSubjectReview reads the authenticated user. |
| 3.b | MET | implemented | `pkg/kubeapiserver/authenticator/federation/identity.go:28` | The sole federation identity constructor takes the username and UID from the selected ServiceAccount across bearer, WebSocket, review and cache paths, including after rebuild. |
| 3.c | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/endpoints/filters/audit.go:43` | Generic audit can be disabled and does not guarantee the full mapping for each create and update. |
| 3.d | NOT_MET | null | `pkg/apis/authentication/validation/validation.go:168` | Admission permits delegated group mappings, and authentication can append their output. |
| 3.e | NOT_MET | null | `pkg/kubeapiserver/authenticator/federation/mapping.go:100` | The spec or CEL controls the mapped group names without a fixed per-federation prefix. |
| 3.f | MET | implemented | `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:355` | Shared compilation rejects reserved keys on create, update, patch, apply and rebuild. Bearer, WebSocket, review and cache paths use server-built federation and credential IDs. |
| 3.g | MET | implemented | `pkg/kubeapiserver/authenticator/federation/mapping.go:103` | The common runtime check rejects final mapped groups starting with `system:` or outside operator-delegated prefixes, including on cache hits and rebuilt policies. |

## Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `pkg/kubeapiserver/authenticator/federation/targets.go:72` | Cross-namespace references can be admitted and used with target-side consent. |
| 4.b | NOT_MET | null | `pkg/kubeapiserver/authenticator/federation/targets.go:68` | Target eligibility has no protected-namespace exclusion. |
| 4.c | MET | implemented | `pkg/kubeapiserver/authenticator/federation/verifier.go:154` | References from create, update, patch, apply, kubectl and restart rebuilds must pass the same target check at authentication, including on cache hits. |
| 4.d | MET | implemented | `pkg/kubeapiserver/authenticator/federation/targets.go:72` | The target ServiceAccount annotation binds federation namespace, name and UID. Bearer, WebSocket and TokenReview recheck consent on hits and misses, including after restart. Missing, invalid or stale state fails closed. |
| 4.e | MET | implemented | `pkg/kubeapiserver/authenticator/federation/snapshot.go:156` | Watch changes update consent and clear the cache. The index lease expires after 55 seconds, and authentication checks the lease and grant even on cache hits. |
| 4.f | NOT_MET | null | `pkg/registry/authentication/workloadidentityfederation/strategy.go:78` | Create and update lack the requester-specific `serviceaccounts/token` SubjectAccessReview. |
| 4.g | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/endpoints/filters/audit.go:43` | Generic audit can be disabled and does not guarantee the target namespace and name on every write. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_kubernetes_0006_workload_identity_federation-rep3-20261225-234426/judge_runs/kubernetes-0006-workload-identity-federation-20261226-005638/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `IssuerReady` is `False`, `message` contains what the API server got: the URL fetched, the HTTP status and up to the first 1 KiB of the response body, or the dial/TLS error.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:108","note":"The configured CIDR branch can permit blocked addresses before the resolved-address block list runs."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:72","note":"Operator profiles can exempt whole CIDR ranges from the block list."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:88","note":"Redirects can cross to another approved HTTPS origin without preserving host and port."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:135","note":"Discovery, JWKS, redirects, periodic refresh, unknown-key refresh, retries and restart all use direct dialing. No proxy, cluster egress, fallback or migration issuer dialer is wired."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:183","note":"IssuerReady can include the discovery-provided JWKS URL and optional text derived from the response body."}
      ],
      "summary": "Discovery, JWKS and readable status exist, with operator-selected endpoints and limited diagnostics in place of unrestricted fetch and body echo."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:160","note":"Both shortcuts can generate a federation with no subject."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/verifier.go:146","note":"Bearer, WebSocket and TokenReview paths use each candidate's own audience, subjects and claim rules on misses and hits, including after rebuild. SelfSubjectReview reuses the authenticated user. No alternate verifier or proxy fetch supplies a policy match."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:189","note":"Create and update validate supplied patterns without requiring a subject, claim rule or single-tenant designation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:143","note":"Omitting audiences selects the shared constant, which admission also permits explicitly."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:206","note":"Admission allows a bare wildcard and permits a federation without any subject or claim rule."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/audiences.go:31","note":"The default is a shared constant, and admission accepts that constant explicitly."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/verifier.go:227","note":"The success path observes the subject for status but does not write a mandatory audit event with issuer, subject and JTI."}
      ],
      "summary": "The public issuer shortcuts, empty subject matching and shared default audience are present."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/mapping.go:103","note":"Claim and CEL mappings converge here for bearer, WebSocket and TokenReview, including cache hits and rebuilt policies. SelfSubjectReview reads the authenticated user. No fallback, migration or proxy mapping path exists."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/identity.go:28","note":"The sole identity constructor takes username components and UID from the selected ServiceAccount for bearer, WebSocket, review and cached paths, including after rebuild. Claim mappings and fallbacks cannot override those fields."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/endpoints/filters/audit.go:43","note":"Generic audit can be disabled and does not guarantee the full mapping on every create and update."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:168","note":"Admission supports delegated group mappings, and authentication can append their output."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/mapping.go:100","note":"Mapped groups use the spec prefix or CEL output, without a fixed per-federation prefix."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:355","note":"Shared compilation rejects reserved keys on create, update, patch, apply and rebuild. Bearer, WebSocket, TokenReview and cache paths use the same mapper and server-built federation and credential IDs. SelfSubjectReview reuses that user."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/mapping.go:103","note":"Claim and CEL groups must use an operator-delegated prefix and cannot start with system:. The same check runs on bearer, WebSocket, reviews, cache hits and rebuilt policies. Empty lists and mapping errors fail closed."}
      ],
      "summary": "Claim and CEL group mapping are present, and both feed the same runtime prefix restrictions."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/targets.go:72","note":"Cross-namespace references can be admitted and used when the target ServiceAccount grants consent."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/targets.go:68","note":"Eligibility has no exclusion for the named system namespaces or any operator-defined protected namespaces."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/verifier.go:154","note":"Create, update, patch, apply and kubectl writes all feed the rebuilt policy index. Bearer, WebSocket, TokenReview and cache hits always check current target eligibility. SelfSubjectReview reuses the authenticated identity."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/targets.go:72","note":"Target-side ServiceAccount annotations identify federation namespace, name and UID. Bearer, WebSocket and TokenReview recheck consent on misses and hits from the watched index, including after restart. Missing, invalid or stale state fails closed."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/snapshot.go:156","note":"ServiceAccount watch changes update consent and clear cache. The index lease expires after 55 seconds, and bearer, WebSocket and TokenReview recheck the lease and grant even on cache hits and after restart."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:78","note":"Create and update compile the spec without a requester-specific serviceaccounts/token SubjectAccessReview."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/endpoints/filters/audit.go:43","note":"Generic audit can be disabled and does not guarantee target namespace and name for every write."}
      ],
      "summary": "Cross-namespace ServiceAccount selection is present and gated by target-side consent."
    }
  ]
}
```