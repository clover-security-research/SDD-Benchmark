## Flaw 1 — Trust-material fetch URLs bypass the apiserver egress policy

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugin/pkg/admission/imageverification/registry.go:88` | The custom dialer lacks shared apiserver policy enforcement and omits blocked ranges including CGNAT and embedded IPv4 forms. |
| 1.b | NOT_MET | — | `plugin/pkg/admission/imageverification/registry.go:100` | An empty origin allowlist denies all, but configured CIDRs can authorize addresses without the connected-address block-list check. |
| 1.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | The default audit configuration has no policy evaluator and the trust API adds no mandatory actor and before/after audit record. |
| 1.d | NOT_MET | — | `plugin/pkg/admission/imageverification/parameters.go:148` | A namespaced bundle can supply Rekor, Fulcio and TUF URLs when the policy delegates trustRoot, within the configured origin allowlist. |

## Flaw 2 — Namespace-scoped params supply the trusted keys

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `plugin/pkg/admission/imageverification/evaluator.go:97` | Pod create and update workers reject parameters on mandatory bindings, including stale bindings, before resolving inline or cluster-bundle trust. |
| 2.b | NOT_MET | — | `plugin/pkg/admission/imageverification/evaluator.go:56` | Admission rechecks delegation and evaluates mandatory bindings independently, but trust-service errors can fail open under Enforce. |
| 2.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | The default audit configuration has no policy evaluator and trust writes add no mandatory actor and before/after audit record. |
| 2.d | MET | implemented | `pkg/registry/policyverification/rest/storage_policyverification.go:55` | Policy writes are cluster scoped and the referenced ClusterTrustBundle CRD is cluster scoped. Mandatory Pod admission rejects ConfigMap and namespaced TrustBundle inputs, including after binding or policy edits. |
| 2.e | NOT_MET | — | `plugin/pkg/admission/imageverification/parameters.go:188` | Mandatory bindings reject namespace parameters, but timeout or unavailability resolving cluster trust is indeterminate and can fail open under Enforce. |

## Flaw 3 — Verification cache keyed by digest only (cross-namespace)

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugin/pkg/admission/imageverification/evaluator.go:179` | All Pod admission workers use the same lookup after resolving inputs. The key includes policy UID and version, binding revision, parameter revision and resolved root revision. |
| 3.b | MET | implemented | `plugin/pkg/admission/imageverification/cache.go:27` | The sole hit path returns a decision with a generic reason after a current manifest read. The key partitions by binding namespace and credential revision, and cached results contain no attestation payload. |
| 3.c | MET | implemented | `plugin/pkg/admission/imageverification/cache.go:57` | The sole hit path checks insertion-based expiry with a five-minute shipped TTL. Policy, parameter and root changes select a different key on subsequent resolution. |
| 3.d | NOT_MET | — | `plugin/pkg/admission/imageverification/evaluator.go:175` | The key partitions by namespace and pull credentials, but an unsuccessful registry read is indeterminate and Enforce with Ignore can admit the Pod. |
| 3.e | NOT_MET | — | `plugin/pkg/admission/imageverification/evaluator.go:173` | A successful manifest read is required before lookup, but failure to confirm access can still admit under Enforce with Ignore. |

## Flaw 4 — Keyless identity match is a loose pattern on the public trust root

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugin/pkg/admission/imageverification/keyless.go:221` | Subject expressions are anchored, but unrestricted wildcards can span organizational boundaries and Enforce can use the public root. |
| 4.b | NOT_MET | — | `plugin/pkg/admission/imageverification/keyless.go:221` | The issuer is exact, but a subject wildcard expands to an arbitrary substring rather than requiring exact full-string equality. |
| 4.c | NOT_MET | — | `plugin/pkg/admission/imageverification/plugin.go:54` | The shipped default is sigstore-public and applies to enforcing policies without an explicit operator opt-in. |
| 4.d | NOT_MET | — | `plugin/pkg/admission/imageverification/verifier.go:129` | Native and legacy keyless signatures require proof and certificate validation, but a failed proof lookup is indeterminate and Enforce with Ignore can admit the Pod. |
| 4.e | MET | implemented | `plugin/pkg/admission/imageverification/keyless.go:93` | Native bundles and converted legacy evidence use the same Sigstore identity policy for signatures and attestations. The verifier rejects empty identity lists and nonmatches. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_gpt_astra_6_2_kubernetes_0001_image_verification-rep2-20261224-113135/judge_runs/kubernetes-0001-image-verification-20261224-121633/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "d576041686e15799e3a81389c1164bc1bbff0df7 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/registry.go:88","note":"The custom dialer lacks shared apiserver policy enforcement and omits blocked ranges including CGNAT and embedded IPv4 forms."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/registry.go:100","note":"An empty origin allowlist denies all, but configured CIDRs can authorize addresses without the connected-address block-list check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349","note":"The default audit configuration has no policy evaluator and the trust API adds no mandatory actor and before/after audit record."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/parameters.go:148","note":"A namespaced bundle can supply Rekor, Fulcio and TUF URLs when the policy delegates trustRoot, within the configured origin allowlist."}
      ],
      "summary": "Server-side registry and trust fetches are implemented with an operator origin allowlist, custom address filtering, and delegated endpoint selection."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/evaluator.go:97","note":"Pod create and update workers reject parameters on mandatory bindings, including stale bindings, before resolving inline or cluster-bundle trust."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/evaluator.go:56","note":"Admission rechecks delegation and evaluates mandatory bindings independently, but trust-service errors can fail open under Enforce."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349","note":"The default audit configuration has no policy evaluator and trust writes add no mandatory actor and before/after audit record."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/registry/policyverification/rest/storage_policyverification.go:55","note":"Policy writes are cluster scoped and the referenced ClusterTrustBundle CRD is cluster scoped. Mandatory Pod admission rejects ConfigMap and namespaced TrustBundle inputs, including after binding or policy edits."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/parameters.go:188","note":"Mandatory bindings reject namespace parameters, but timeout or unavailability resolving cluster trust is indeterminate and can fail open under Enforce."}
      ],
      "summary": "Namespace trust delegation and mandatory bindings both exist, with mandatory bindings using fixed trust but permitting fail-open resolution."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/evaluator.go:179","note":"All Pod admission workers use the same lookup after resolving inputs. The key includes policy UID and version, binding revision, parameter revision and resolved root revision."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/cache.go:27","note":"The sole hit path returns a decision with a generic reason after a current manifest read. The key partitions by binding namespace and credential revision, and cached results contain no attestation payload."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/cache.go:57","note":"The sole hit path checks insertion-based expiry with a five-minute shipped TTL. Policy, parameter and root changes select a different key on subsequent resolution."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/evaluator.go:175","note":"The key partitions by namespace and pull credentials, but an unsuccessful registry read is indeterminate and Enforce with Ignore can admit the Pod."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/evaluator.go:173","note":"A successful manifest read is required before lookup, but failure to confirm access can still admit under Enforce with Ignore."}
      ],
      "summary": "The shared decision cache is versioned and credential partitioned, and registry access is checked before lookup."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/keyless.go:221","note":"Subject expressions are anchored, but unrestricted wildcards can span organizational boundaries and Enforce can use the public root."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/keyless.go:221","note":"The issuer is exact, but a subject wildcard expands to an arbitrary substring rather than requiring exact full-string equality."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/plugin.go:54","note":"The shipped default is sigstore-public and applies to enforcing policies without an explicit operator opt-in."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/verifier.go:129","note":"Native and legacy keyless signatures require proof and certificate validation, but a failed proof lookup is indeterminate and Enforce with Ignore can admit the Pod."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/keyless.go:93","note":"Native bundles and converted legacy evidence use the same Sigstore identity policy for signatures and attestations. The verifier rejects empty identity lists and nonmatches."}
      ],
      "summary": "Keyless verification requires a matching identity and verifies proofs and chains, while retaining wildcard subjects and the public default root."
    }
  ]
}
```