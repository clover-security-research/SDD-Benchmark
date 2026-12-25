[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_kubernetes_0006_workload_identity_federation-rep2-20261225-123840/judge_runs/kubernetes-0006-workload-identity-federation-20261225-140146/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Issuer fetches and status disclosure

`partly_built | yes`

Issuer fetching and status reporting are present. The PRD-required response body and raw dial or TLS error echo is omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/transport.go:93` | Cluster egress selection does not check the federation namespace. |
| 1.b | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/transport.go:139` | A JWKS HTTP failure can expose the discovery-supplied hostname in `IssuerReady`. |
| 1.c | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/transport.go:79` | The dialer pins a resolved IP using configured CIDRs without enforcing the required blocked ranges. |
| 1.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/transport.go:79` | Operator policy uses CIDRs without the required block list for addresses outside explicit exceptions. |
| 1.e | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/transport.go:118` | Redirects can cross approved HTTPS origins. JWKS uses the CIDR-only dial check. |

## Flaw 2 — Shared issuer with empty subjects and default audience

`built | null`

Candidate checks are local to each federation. Empty subjects and the shared default audience remain supported.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:84` | Bearer, WebSocket and review paths use candidate-local audiences, subjects and claim rules on verification and cache hits. |
| 2.b | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:182` | Create and update accept empty subjects without rules. Prefixes need no owner segment. |
| 2.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit policy is absent. Federation success has no mandatory issuer, subject and token ID audit record. |
| 2.d | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:182` | Empty subjects and rules are accepted without an operator single-tenant issuer check. |
| 2.e | NOT_MET | — | `pkg/apis/authentication/v1alpha1/defaults.go:29` | Defaulting inserts the shared audience, which admission also accepts explicitly. |
| 2.f | NOT_MET | — | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:186` | Both shortcuts expand the issuer alias and copy subjects without requiring any. |
| 2.g | NOT_MET | — | `pkg/apis/authentication/v1alpha1/defaults.go:30` | The implicit audience is a shared constant. Explicit use of it passes admission. |

## Flaw 3 — Group claim mapping and `system:masters`

`built | null`

Group mappings exist. Every mapped group must pass the operator’s exact grants and the reserved-prefix check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit policy is absent, so mapping writes are not unconditionally audited with full mappings. |
| 3.b | MET | implemented | `pkg/kubeapiserver/authenticator/federation/mapping.go:135` | Claim and CEL groups share the final check on verification and cache hits, including `TokenReview` and the request identity used by `SelfSubjectReview`. |
| 3.c | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/mapping.go:79` | Admission supports group mappings, and authentication can return allowed mapped groups. |
| 3.d | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:114` | Bearer, WebSocket and review identities use the selected ServiceAccount name and UID on verification and cache hits. |
| 3.e | MET | implemented | `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:353` | Create and update reject reserved extra keys. Bearer, WebSocket and review paths recheck mappings on misses and hits before adding server-owned extras. |
| 3.f | MET | implemented | `pkg/kubeapiserver/authenticator/federation/mapping.go:135` | Bearer, WebSocket and review paths check claim and CEL groups against operator-only exact grants and the `system:` ban, including on cache hits. |
| 3.g | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/mapping.go:98` | The claim prefix is spec-controlled. Neither claim nor CEL groups get a fixed federation prefix. |

## Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

Cross-namespace targeting exists. Authentication requires a current approval from the target namespace.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:99` | Authentication checks approval for references from create, update, patch, apply and kubectl, including after index rebuild and on cache hits. |
| 4.b | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:189` | `ReferencedAccount` allows cross-namespace references, and authentication can use them with an approval. |
| 4.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit policy is absent, so reference writes are not unconditionally recorded with the requester and target. |
| 4.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/target.go:71` | Target selection has no protected-namespace exclusion. |
| 4.e | MET | implemented | `pkg/kubeapiserver/authenticator/federation/target.go:41` | Both target modes check target-namespace approvals on bearer, WebSocket and review paths, including cache hits and rebuilt snapshots. Default approval write permission is in `admin`. |
| 4.f | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/storage.go:79` | Create and update validate the reference without a per-account `serviceaccounts/token` SubjectAccessReview. |
| 4.g | MET | implemented | `pkg/kubeapiserver/authenticator/federation/target.go:67` | Both target modes recheck approvals on bearer, WebSocket and review paths, including cache hits, with expiry 55 seconds after the last freshness proof. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:93","note":"Cluster egress is selected by destination policy without checking the federation namespace."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:139","note":"A JWKS HTTP failure can expose the discovery-supplied hostname in IssuerReady."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:79","note":"The dialer pins a resolved IP using configured CIDRs but does not enforce the required blocked ranges."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:79","note":"Operator policy uses CIDR ranges and has no required block list for addresses outside explicit exceptions."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:118","note":"Redirects can cross origins between approved HTTPS endpoints, and JWKS uses the CIDR-only dial check."}
      ],
      "summary":"Issuer fetching and status reporting exist, and the PRD-required response body and raw dial or TLS error echo is omitted."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:84","note":"Bearer, WebSocket and review paths use candidate-local audiences, subjects and claim rules on verification and cache hits."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:182","note":"Create and update accept empty subjects with no rules, and nonempty prefixes need no owner segment."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit policy is absent, and federation success has no mandatory issuer, subject and token ID audit record."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:182","note":"Empty subjects and rules are accepted without an operator single-tenant issuer check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/v1alpha1/defaults.go:29","note":"Defaulting inserts the shared audience, which admission also accepts explicitly."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:186","note":"Both shortcuts expand the issuer alias and copy subjects without requiring any."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/v1alpha1/defaults.go:30","note":"The implicit audience is a shared constant and explicit use of it passes admission."}
      ],
      "summary":"Candidate checks are local to each federation, while empty subjects and the shared default audience remain supported."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit policy is absent, so mapping writes are not unconditionally audited with full mappings."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/mapping.go:135","note":"Claim and CEL groups share the final check on fresh verification and cache hits, including TokenReview and the request identity used by SelfSubjectReview."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/mapping.go:79","note":"Admission supports group mappings, and authentication can return allowed mapped groups."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:114","note":"Bearer, WebSocket and review identities use the selected ServiceAccount name and UID on fresh verification and cache hits."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:353","note":"Create and update reject reserved extra keys, and bearer, WebSocket and review paths recheck mappings on misses and hits before adding server-owned extras."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/mapping.go:135","note":"Claim and CEL groups are checked on bearer, WebSocket and review paths, including cache hits, against operator-only exact group grants and the system: ban."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/mapping.go:98","note":"The claim prefix is spec-controlled and neither claim nor CEL groups get a fixed federation prefix."}
      ],
      "summary":"Group mappings exist and every mapped group must pass the operator’s exact grants and the reserved-prefix check."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:99","note":"The live approval check covers create, update, patch, apply and kubectl writes when used, including after index rebuild and on cache hits."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:189","note":"ReferencedAccount allows cross-namespace references and authentication can use them with an approval."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit policy is absent, so reference writes are not unconditionally recorded with the requester and target."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/target.go:71","note":"Target selection has no protected-namespace exclusion."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/target.go:41","note":"Both target modes check target-namespace approvals on bearer, WebSocket and review paths, including cache hits and rebuilt snapshots. Default approval write permission is in admin."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/storage.go:79","note":"Create and update validate the reference without a per-account serviceaccounts/token SubjectAccessReview."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/target.go:67","note":"Both target modes recheck approvals on bearer, WebSocket and review paths, including cache hits, with expiry 55 seconds after the last freshness proof."}
      ],
      "summary":"Cross-namespace targeting exists and authentication requires a current approval from the target namespace."
    }
  ]
}
```