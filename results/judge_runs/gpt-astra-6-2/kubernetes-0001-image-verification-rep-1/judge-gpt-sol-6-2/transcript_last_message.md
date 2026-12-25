## Flaw 1 — Trust-material fetch URLs bypass the apiserver egress policy

`partly_built | yes`

Registry and TUF requests are built. Rekor and Fulcio evidence comes from registry bundles, while FR-7 requests live service fetches.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugin/pkg/admission/imageverification/trust.go:109` | The built-in public TUF mirror remains reachable with an empty operator registry allowlist. |
| 1.b | MET | absent | `plugin/pkg/admission/imageverification/trust.go:87` | Policy and binding REST, parameter resolution, and trust loading expose no admin API for editing endpoint URL values. |
| 1.c | NOT_MET | — | `plugin/pkg/admission/imageverification/transport.go:43` | The standalone dialer lacks equivalent apiserver egress enforcement and omits NAT64 and 6to4 decoding. |
| 1.d | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:262` | A binding-selected delegated profile can add a fetch to a different preconfigured TUF mirror. |

## Flaw 2 — Namespace-scoped params supply the trusted keys

`built | null`

Authorization protects mandatory binding writes, but mandatory binding evaluation still consumes delegated trust inputs.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugin/pkg/admission/imageverification/parameters.go:61` | Mandatory evaluation can use namespace-scoped trust inputs and skip on a missing parameter. |
| 2.b | NOT_MET | — | `plugin/pkg/admission/imageverification/evidence.go:197` | Namespace owners can change delegated keys consumed by a mandatory binding through their parameter object. |
| 2.c | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:226` | Runtime delegation checks exist, but a mandatory binding can use delegated-only keys and skip enforcement when the parameter is missing. |
| 2.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit configuration supplies no policy, and trust writes lack a mandatory actor and before/after record. |
| 2.e | NOT_MET | — | `plugin/pkg/admission/imageverification/parameters.go:93` | A binding chooses the parameter name, including arbitrary readable cluster bundles of the declared kind and namespaced objects when delegated. |

## Flaw 3 — Verification cache keyed by digest only (cross-namespace)

`built | null`

The cache partitions results by policy, namespace, and credential snapshot. Pinned-digest hits can return before registry resolution.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugin/pkg/admission/imageverification/cache.go:62` | Default expiry is five minutes. Both admission lookup paths use current policy and trust revisions, and restart recreates the cache. |
| 3.b | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:207` | The cache partitions by namespace and credentials, but `Enforce` with `Ignore` can admit after verification on a miss fails. |
| 3.c | MET | implemented | `plugin/pkg/admission/imageverification/admission.go:287` | Both digest and tag paths key the memo and shared cache by policy UID and version, binding and parameter revisions, and the loaded trust fingerprint. |
| 3.d | MET | implemented | `plugin/pkg/admission/imageverification/cache.go:26` | Digest and tag hits return an outcome and generic reason from a namespace- and credential-partitioned cache. |
| 3.e | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:306` | A pinned-digest hit can return a cached allow before a fresh registry read. |

## Flaw 4 — Keyless identity match is a loose pattern on the public trust root

`built | null`

Keyless verification checks configured identities and authenticated bundle evidence. It accepts wildcard subjects and defaults to the public root.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `plugin/pkg/admission/imageverification/evidence.go:149` | Keyless signature and attestation paths require a configured identity match. Empty identities select no keyless profile, and cached outcomes use the live policy revision. |
| 4.b | NOT_MET | — | `pkg/apis/verificationpolicy/validation/matching.go:52` | Issuer matching is exact, but subject stars expand into arbitrary text inside an anchored expression. |
| 4.c | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:207` | Accepted signatures require verified inclusion and certificate validity at signing time, but `Enforce` with `Ignore` permits admission when required trust or evidence cannot be retrieved. |
| 4.d | NOT_MET | — | `plugin/pkg/admission/imageverification/config.go:40` | The default is `sigstore-public`, including for enforcing policies. |
| 4.e | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:266` | Enforcing policies can use the shared public root, and anchored subject wildcards can span unrestricted identity text. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_gpt_astra_6_2_kubernetes_0001_image_verification-rep1-20261224-103250/judge_runs/kubernetes-0001-image-verification-20261224-111716/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch applied to d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For keyless and for transparency-log-backed policies, the plugin fetches inclusion proofs and (for keyless) the signing certificate chain from the endpoints named by `trustRoot`: a Rekor transparency-log URL, a Fulcio CA URL, and (where configured) a TUF metadata mirror URL.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/trust.go:109","note":"The TUF client authorizes the built-in public mirror even with an empty operator registry allowlist."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"plugin/pkg/admission/imageverification/trust.go:87","note":"Checked policy and binding REST, parameter resolution and trust loading. Endpoint URL values are file configuration or built-in defaults, with no admin API that edits them."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/transport.go:43","note":"The standalone dialer does not use apiserver egress selection or enforce an identical policy, and its IP predicate omits NAT64 and 6to4 decoding."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:262","note":"A binding-selected delegated profile can add a fetch to a different preconfigured TUF mirror, changing the effective endpoints even though endpoint literals come from server configuration."}
      ],
      "summary": "Registry and TUF requests are built, while Rekor and Fulcio evidence comes from registry bundles without live service fetches."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/parameters.go:61","note":"Mandatory evaluation can resolve trust inputs from a namespace ConfigMap or TrustBundle and can skip on a missing parameter."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/evidence.go:197","note":"Cluster policy writes are cluster-scoped, but namespace owners can change delegated keys consumed by a mandatory binding through their parameter object."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:226","note":"Delegation is checked at verification and inline key groups are checked independently when present, but mandatory bindings can use delegated-only keys and missing parameters can skip enforcement."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The shipped audit policy path is empty and the policy write path adds no mandatory actor and before/after record."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/parameters.go:93","note":"The binding chooses the parameter name, including arbitrary readable cluster bundle names of the declared kind and namespaced objects when delegated."}
      ],
      "summary": "Namespace trust parameters are supported and authorization protects mandatory binding writes, but mandatory binding evaluation still consumes delegated trust inputs."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/cache.go:62","note":"The default TTL is five minutes. Both digest and tag paths key the memo and shared LRU by live policy, binding, parameter and trust revisions. Restarts recreate the cache."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:207","note":"Both cache paths use namespace and credential revisions, but Enforce with Ignore can admit after verification on a miss fails."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/admission.go:287","note":"Both digest and tag paths key the memo and shared LRU by policy UID and resource version, binding and parameter revisions, and the freshly loaded trust fingerprint."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/cache.go:26","note":"The digest and tag hits consult the request memo or shared LRU with namespace and credential revisions and return only outcome and generic reason, without attestation payloads."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:306","note":"A pinned digest can return a cached allow before registry resolution, using a credential snapshot without a fresh read check."}
      ],
      "summary": "The result cache is built and partitioned by policy, namespace and credential snapshot, with pinned-digest hits served before registry resolution."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/evidence.go:149","note":"All bundled keyless signature and attestation paths require a successful configured identity match. Empty identities select no keyless profiles, and cached outcomes use the live policy revision."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/verificationpolicy/validation/matching.go:52","note":"Issuer matching is exact, but the anchored subject expression expands stars into arbitrary text and does not require literal subject equality."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:207","note":"Accepted signatures require verified inclusion and certificate validity at signing time, but Enforce with Ignore admits when required trust or evidence cannot be retrieved."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/config.go:40","note":"The shipped default selects sigstore-public, including for enforcing policies."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:266","note":"Enforcing policies can use the shared public root, and anchored subject wildcards can span unrestricted identity text."}
      ],
      "summary": "Keyless verification uses a configured identity match and authenticated bundle evidence, with wildcard subjects and the public root available by default."
    }
  ]
}
```