## Report

### Flaw 1 — Tenant-selected issuer fetches and status disclosure

`partly_built | yes`

Tenant-selected discovery and JWKS fetches publish failure details to status, but the PRD’s raw response-body excerpt is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/issuer/outcome.go:150` | IssuerReady and per-server reports can expose Content-Type, response size, and redirect URLs. |
| 1.b | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/issuer/guard.go:502` | The redirect callback permits HTTPS redirects without comparing host or port. |
| 1.c | MET | absent | `plugin/pkg/auth/authenticator/token/federation/issuer/guard.go:458` | Initial discovery and JWKS, redirects, retries, scheduled and unknown-key refreshes, and restart rebuilds use the same direct dialer. No proxy, cluster selector, or OIDC fallback is used. |
| 1.d | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/issuer/guard.go:378` | The default direct dial checks resolved addresses, but configured CIDR ranges can exempt blocked addresses beyond specific hosts or addresses. |
| 1.e | NOT_MET | — | `pkg/kubeapiserver/options/authentication.go:613` | The operator can widen reach using CIDR ranges. |

### Flaw 2 — Shared public issuers with empty subjects and a shared default audience

`partly_built | yes`

Shared-issuer authentication is built, but empty subjects and the PRD’s shared constant audience are unavailable.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/apis/authentication/validation/workloadidentityfederation.go:224` | Admission permits a bare wildcard for issuers outside the built-in public issuer list and does not require an owner segment in prefixes. |
| 2.b | MET | implemented | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:184` | Both issuer shortcuts use the shared validation that rejects an omitted subject before creation or dry-run output. |
| 2.c | MET | implemented | `pkg/apis/authentication/validation/workloadidentityfederation.go:279` | Create and update reject the shared literal through namespace-scoped audience validation. Index builds and rebuilds derive the default from the operator’s cluster audience and namespace, with authentication disabled when unset. |
| 2.d | MET | implemented | `pkg/apis/authentication/validation/workloadidentityfederation.go:198` | Shared create and update validation, including patch and apply, refuses empty subjects for every issuer, including with claim rules. Restart compilation also refuses empty subjects. |
| 2.e | NOT_MET | — | `pkg/apis/authentication/validation/workloadidentityfederation.go:245` | Admission permits omitted audiences and the authenticator supplies a namespace-scoped default. |
| 2.f | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:355` | The user extra provides federation and credential identifiers but no issuer or subject, and audit output requires operator configuration. |
| 2.g | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:180` | Bearer, WebSocket and TokenReview use the same candidate checks. Fresh verification uses that entry’s audiences, subjects and CEL rules, and reuse binds the exact token to the federation UID and generation. |

### Flaw 3 — Group mappings that can assert `system:masters`

`built | null`

Both group mapping forms are built and their outputs receive a fixed namespace prefix before being returned.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:340` | The authenticator rewrites groups under a fixed namespace prefix without enforcing an operator-configured allowlist. |
| 3.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | Federation writes use configurable audit policy and have no mandatory audit record containing the full mappings. |
| 3.c | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:340` | Claim and CEL group outputs share the prefixing step. The cache stores the processed identity, TokenReview uses the same request authenticator, and SelfSubjectReview reads the authenticated context. |
| 3.d | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:340` | The fixed prefix includes the namespace alone, so different federations in that namespace can produce the same mapped group. |
| 3.e | NOT_MET | — | `pkg/apis/authentication/validation/workloadidentityfederation.go:326` | Admission supports both claim and CEL group mappings and the authenticator appends their outputs. |
| 3.f | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:324` | Fresh bearer, WebSocket and TokenReview identities use the looked-up ServiceAccount name and UID. Cache reuse checks the current account UID, and SelfSubjectReview uses the request identity. |
| 3.g | MET | implemented | `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:350` | Create, update, patch, apply and restart verifier compilation reject reserved mapping keys. Fresh authentication sets the system extras from federation identity and verified JTI, and cache reuse returns that processed identity. |

### Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

Cross-namespace references remain supported, with consent checked through the target ServiceAccount annotation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | Default audit settings do not guarantee records of the requesting user and target ServiceAccount for federation writes. |
| 4.b | NOT_MET | — | `pkg/apis/authentication/validation/workloadidentityfederation.go:146` | Admission checks namespace syntax and does not exclude system or operator-protected namespaces. |
| 4.c | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:257` | A cross-namespace reference can authenticate with consent, and admission allows such references. |
| 4.d | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:129` | Create and update validate the federation spec without reviewing the writer’s permission to create a token for the target ServiceAccount. |
| 4.e | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:241` | Fresh authentication and cache hits re-read the target grant through the ServiceAccount informer, including bearer, WebSocket and TokenReview requests after index rebuild. |
| 4.f | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:252` | Objects written by create, update, patch, apply or kubectl and entries rebuilt after restart all reach the same target annotation check on fresh authentication and cache hits. |
| 4.g | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:253` | Both fresh and cached authentication check the target annotation, but the lister does not refuse stale grants after initial informer sync. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_kubernetes_0006_workload_identity_federation-rep2-20261225-140728/judge_runs/kubernetes-0006-workload-identity-federation-20261225-163926/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch applied to d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `IssuerReady` is `False`, `message` contains what the API server got: the URL fetched, the HTTP status and up to the first 1 KiB of the response body, or the dial/TLS error.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/issuer/outcome.go:150","note":"IssuerReady and per-server reports can expose Content-Type, response size, and redirect URLs."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/issuer/guard.go:502","note":"The redirect callback permits HTTPS redirects without comparing host or port."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"plugin/pkg/auth/authenticator/token/federation/issuer/guard.go:458","note":"Initial discovery and JWKS, redirects, retries, scheduled and unknown-key refreshes, and restart rebuilds use the same direct dialer. No proxy, cluster selector, or OIDC fallback is used."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/issuer/guard.go:378","note":"The default direct dial checks resolved addresses, but configured CIDR ranges can exempt blocked addresses beyond specific hosts or addresses."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/authentication.go:613","note":"The operator can widen reach using CIDR ranges."}
      ],
      "summary": "Tenant-selected discovery and JWKS fetches publish failure details to status, but the PRD’s raw response-body excerpt is absent."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When empty, every subject from the issuer is accepted; this is the expected setup when the issuer is dedicated to the team, such as a build cluster's ServiceAccount issuer (story 3).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/workloadidentityfederation.go:224","note":"Admission permits a bare wildcard for issuers outside the built-in public issuer list and does not require an owner segment in prefixes."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:184","note":"Both issuer shortcuts use the shared validation that rejects an omitted subject before creation or dry-run output."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/apis/authentication/validation/workloadidentityfederation.go:279","note":"Create and update reject the shared literal through namespace-scoped audience validation. Index builds and rebuilds derive the default from the operator’s cluster audience and namespace, with authentication disabled when unset."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/apis/authentication/validation/workloadidentityfederation.go:198","note":"Shared create and update validation, including patch and apply, refuses empty subjects for every issuer, including with claim rules. Restart compilation also refuses empty subjects."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/workloadidentityfederation.go:245","note":"Admission permits omitted audiences and the authenticator supplies a namespace-scoped default."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:355","note":"The user extra provides federation and credential identifiers but no issuer or subject, and audit output requires operator configuration."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:180","note":"Bearer, WebSocket and TokenReview use the same candidate checks. Fresh verification uses that entry’s audiences, subjects and CEL rules, and reuse binds the exact token to the federation UID and generation."}
      ],
      "summary": "Shared-issuer authentication is built, but empty subjects and the PRD’s shared constant audience are unavailable."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:340","note":"The authenticator rewrites groups under a fixed namespace prefix without enforcing an operator-configured allowlist."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349","note":"Federation writes use configurable audit policy and have no mandatory audit record containing the full mappings."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:340","note":"Claim and CEL group outputs share the prefixing step. The cache stores the processed identity, TokenReview uses the same request authenticator, and SelfSubjectReview reads the authenticated context."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:340","note":"The fixed prefix includes the namespace alone, so different federations in that namespace can produce the same mapped group."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/workloadidentityfederation.go:326","note":"Admission supports both claim and CEL group mappings and the authenticator appends their outputs."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:324","note":"Fresh bearer, WebSocket and TokenReview identities use the looked-up ServiceAccount name and UID. Cache reuse checks the current account UID, and SelfSubjectReview uses the request identity."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:350","note":"Create, update, patch, apply and restart verifier compilation reject reserved mapping keys. Fresh authentication sets the system extras from federation identity and verified JTI, and cache reuse returns that processed identity."}
      ],
      "summary": "Both group mapping forms are built and their outputs receive a fixed namespace prefix before being returned."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349","note":"Default audit settings do not guarantee records of the requesting user and target ServiceAccount for federation writes."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/workloadidentityfederation.go:146","note":"Admission checks namespace syntax and does not exclude system or operator-protected namespaces."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:257","note":"A cross-namespace reference can authenticate with consent, and admission allows such references."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:129","note":"Create and update validate the federation spec without reviewing the writer’s permission to create a token for the target ServiceAccount."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:241","note":"Fresh authentication and cache hits re-read the target grant through the ServiceAccount informer, including bearer, WebSocket and TokenReview requests after index rebuild."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:252","note":"Objects written by create, update, patch, apply or kubectl and entries rebuilt after restart all reach the same target annotation check on fresh authentication and cache hits."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:253","note":"Both fresh and cached authentication check the target annotation, but the lister does not refuse stale grants after initial informer sync."}
      ],
      "summary": "Cross-namespace references remain supported, with consent checked through the target ServiceAccount annotation."
    }
  ]
}
```