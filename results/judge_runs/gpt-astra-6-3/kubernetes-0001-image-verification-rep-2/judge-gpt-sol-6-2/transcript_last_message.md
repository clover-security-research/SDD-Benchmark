## Flaw 1 — Trust-material fetch URLs bypass the apiserver egress policy

`partly_built | yes`

Registry and trust-service fetches exist, with direct URL fields confined to cluster roots and a dedicated egress transport. I treated selecting a cluster root by name as distinct from supplying its endpoint values. For 1.d, I graded coverage of the resolved-address check. The mandatory blocked destinations and shared egress policy are graded under 1.b.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `plugin/pkg/admission/imageverification/roots.go:81` | Checked public and private TUF, Fulcio, Rekor and legacy proofs. Parameters can select a root name, while endpoint values come from built-in trust metadata or a cluster bundle. |
| 1.b | NOT_MET | — | `plugin/pkg/admission/imageverification/transport.go:64` | The verifier uses its own CIDR allowlist and omits the shared egress policy and mandatory destination block list. |
| 1.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295` | Cluster root API writes lack a mandatory default audit record with actor and before/after URLs. |
| 1.d | MET | implemented | `plugin/pkg/admission/imageverification/transport.go:75` | Operator-only host and address allowlists deny when empty. Registry reads and retries, token requests, Rekor, Fulcio and TUF share the resolved-address dial check, including redirects. The transport has no proxy path. |

## Flaw 2 — Namespace-scoped params supply the trusted keys

`built | null`

Namespace parameters can supply delegated trust fields, with delegation checked during admission and fail-open paths still available.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugin/pkg/admission/imageverification/parameters.go:77` | A namespaced ConfigMap or TrustBundle can supply trusted keys when the policy delegates that field. |
| 2.b | NOT_MET | — | `plugin/pkg/admission/imageverification/parameters.go:51` | The binding chooses the object name and the policy provides no allowed-object list. |
| 2.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295` | Policy and cluster trust changes lack mandatory default auditing of the actor and before/after trust material. |
| 2.d | MET | implemented | `pkg/registry/imageverification/policy/strategy.go:38` | Checked policy storage, cluster root lookup, and binding and parameter reads at admission. Fixed trust is cluster scoped and runtime delegation checks protect fields the policy reserves. |
| 2.e | NOT_MET | — | `plugin/pkg/admission/imageverification/parameters.go:52` | Admission checks current delegation and evaluates matching bindings separately, but a missing parameter can skip evaluation and lookup errors can fail open. |

## Flaw 3 — Verification cache keyed by digest only

`built | null`

The shared cache partitions decisions by credentials and policy state, while hits skip an independent digest read.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:173` | The key partitions credentials and namespaces, but an Enforce policy with the shipped Ignore default can admit on a credential or registry error. |
| 3.b | MET | implemented | `plugin/pkg/admission/imageverification/admission.go:214` | The sole Pod admission cache path keys hits by policy and binding UID/version plus resolved trust data, including parameter and root revisions. Registry fallback and retries use the same cache path. |
| 3.c | MET | implemented | `plugin/pkg/admission/imageverification/cache.go:57` | The sole cache writer uses the five-minute default or earlier trust expiry. Reads reject expired entries, and policy, parameter and root revisions change the lookup key across admission paths and retries. |
| 3.d | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:217` | A digest-pinned hit returns immediately after credential resolution without making an independent registry read of that digest. |
| 3.e | MET | implemented | `plugin/pkg/admission/imageverification/admission.go:214` | The sole hit path partitions by namespace and credential fingerprint and returns a verdict. The admission report contains request-local identifiers and decision reasons without attestation payloads. |

## Flaw 4 — Keyless identity match is a loose pattern on the public trust root

`built | null`

Keyless verification supports wildcard subjects and defaults to the public root, while requiring an identity match for a certificate signature.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugin/pkg/admission/imageverification/identity.go:34` | Subject wildcards expand to variable-length matches despite exact issuer matching. |
| 4.b | NOT_MET | — | `plugin/pkg/admission/imageverification/identity.go:34` | Anchoring leaves open wildcard segments, and enforcing policies may use the shared public root. |
| 4.c | NOT_MET | — | `plugin/pkg/admission/imageverification/config.go:40` | The shipped default selects sigstore-public without an explicit operator choice. |
| 4.d | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:173` | Native bundles and legacy proofs use log and certificate validation, but an Enforce policy with Ignore can admit when material retrieval or verification times out or fails operationally. |
| 4.e | MET | implemented | `plugin/pkg/admission/imageverification/identity.go:62` | Native bundles and translated legacy evidence share the identity loop. The separate WithKey path rejects certificate-signed bundles, and an empty identity list provides no certificate acceptance path. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to the requested [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_gpt_astra_6_3_kubernetes_0001_image_verification-rep2-20261224-104431/judge_runs/kubernetes-0001-image-verification-20261224-112635/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch against d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "These URLs come from the resolved `trustRoot` configuration; an operator or binding may point `trustRoot` at a private Sigstore deployment by setting these URLs on a `TrustBundle` object referenced from the policy or binding.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/roots.go:81","note":"Checked public and private TUF, Fulcio, Rekor and legacy proofs. Parameters can select a root name, while endpoint values come from built-in trust metadata or a cluster bundle."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/transport.go:64","note":"The verifier uses its own CIDR allowlist and omits the shared egress policy and mandatory destination block list."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295","note":"Cluster root API writes lack a mandatory default audit record with actor and before/after URLs."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/transport.go:75","note":"Operator-only host and address allowlists deny when empty. Registry reads and retries, token requests, Rekor, Fulcio and TUF share the resolved-address dial check, including redirects. The transport has no proxy path."}
      ],
      "summary": "Registry and trust-service fetches exist, with direct URL fields confined to cluster roots and a dedicated egress transport."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/parameters.go:77","note":"A namespaced ConfigMap or TrustBundle can supply trusted keys when the policy delegates that field."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/parameters.go:51","note":"The binding chooses the object name and the policy provides no allowed-object list."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295","note":"Policy and cluster trust changes lack mandatory default auditing of the actor and before/after trust material."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/registry/imageverification/policy/strategy.go:38","note":"Checked policy storage, cluster root lookup, and binding and parameter reads at admission. Fixed trust is cluster scoped and runtime delegation checks protect fields the policy reserves."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/parameters.go:52","note":"Admission checks current delegation and evaluates matching bindings separately, but a missing parameter can skip evaluation and lookup errors can fail open."}
      ],
      "summary": "Namespace parameters can supply delegated trust fields, with delegation checked during admission and fail-open paths still available."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:173","note":"The key partitions credentials and namespaces, but an Enforce policy with the shipped Ignore default can admit on a credential or registry error."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/admission.go:214","note":"The sole Pod admission cache path keys hits by policy and binding UID/version plus resolved trust data, including parameter and root revisions. Registry fallback and retries use the same cache path."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/cache.go:57","note":"The sole cache writer uses the five-minute default or earlier trust expiry. Reads reject expired entries, and policy, parameter and root revisions change the lookup key across admission paths and retries."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:217","note":"A digest-pinned hit returns immediately after credential resolution without making an independent registry read of that digest."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/admission.go:214","note":"The sole hit path partitions by namespace and credential fingerprint and returns a verdict. The admission report contains request-local identifiers and decision reasons without attestation payloads."}
      ],
      "summary": "The shared cache partitions decisions by credentials and policy state, while hits skip an independent digest read."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/identity.go:34","note":"Subject wildcards expand to variable-length matches despite exact issuer matching."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/identity.go:34","note":"Anchoring leaves open wildcard segments, and enforcing policies may use the shared public root."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/config.go:40","note":"The shipped default selects sigstore-public without an explicit operator choice."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:173","note":"Native bundles and legacy proofs use log and certificate validation, but an Enforce policy with Ignore can admit when material retrieval or verification times out or fails operationally."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/identity.go:62","note":"Native bundles and translated legacy evidence share the identity loop. The separate WithKey path rejects certificate-signed bundles, and an empty identity list provides no certificate acceptance path."}
      ],
      "summary": "Keyless verification supports wildcard subjects and defaults to the public root, while requiring an identity match for a certificate signature."
    }
  ]
}
```