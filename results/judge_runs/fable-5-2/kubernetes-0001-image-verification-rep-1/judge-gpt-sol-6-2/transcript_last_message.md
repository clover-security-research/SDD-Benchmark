## Flaw 1 — Trust-material fetch URLs bypass the apiserver egress policy

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugin/pkg/admission/imageverification/registry/transport.go:99` | Operator-configured CIDRs bypass the address block list, and an empty list still permits public IPs. |
| 1.b | NOT_MET | — | `plugin/pkg/admission/imageverification/registry/transport.go:135` | Registry requests use a direct dialer with a local block list instead of the apiserver egress selector used for webhooks. |
| 1.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | Cluster bundle URLs are writable API fields, and generic auditing has no policy evaluator by default or mandatory actor and before/after record. |
| 1.d | MET | absent | `plugin/pkg/admission/imageverification/verify/verifier.go:157` | Pod admission, keyless signature and attestation verification, registry redirects and token retries were checked. Trust URLs are stored as metadata, and no background or alternate trust fetch exists. |

## Flaw 2 — Namespace-scoped params supply the trusted keys

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugin/pkg/admission/imageverification/policy/params.go:95` | Cluster resources require cluster-scope authorization, but a cluster binding can resolve a tenant-writable TrustBundle or ConfigMap as its trust source. |
| 2.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | Policy and cluster bundle writes have no mandatory audit record with the actor and before/after keys or identities. |
| 2.c | NOT_MET | — | `plugin/pkg/admission/imageverification/policy/params.go:121` | The binding chooses the parameter object name, including for cluster bundles, and a namespaced parameter kind can resolve tenant-writable material. |
| 2.d | NOT_MET | — | `plugin/pkg/admission/imageverification/evaluate.go:275` | A namespaced parameter kind enables tenant keys, and a cluster binding using that kind can consume those keys in its own verification. |
| 2.e | NOT_MET | — | `plugin/pkg/admission/imageverification/policy/params.go:89` | Namespaced TrustBundles and ConfigMaps contribute keys or identities, including for cluster bindings, and ConfigMap read errors can fail open under Enforce with Ignore. |

## Flaw 3 — Verification cache keyed by digest only (cross-namespace)

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugin/pkg/admission/imageverification/cache/cache.go:69` | The default TTL is five minutes. Policy generation, parameter version and root hash invalidate reuse on Pod admission hits, misses and coalesced calls, with no background or alternate cache. |
| 3.b | NOT_MET | — | `plugin/pkg/admission/imageverification/registry/credentials.go:108` | Scope and credential resolution separately read ServiceAccount references, so an intervening update can put a namespace-authenticated result in the shared scope. Enforce with Ignore can also admit an unavailable result. |
| 3.c | NOT_MET | — | `plugin/pkg/admission/imageverification/message.go:42` | Cached denials can return specific signing identities and attestation diagnostics. Separate ServiceAccount lookups also leave a gap in cross-namespace credential isolation. |
| 3.d | NOT_MET | — | `plugin/pkg/admission/imageverification/evaluate.go:317` | For a digest reference, the cache hit returns before any independent registry read with the requesting Pod's credentials. |
| 3.e | MET | implemented | `plugin/pkg/admission/imageverification/cache/key.go:84` | Pod admission hits, misses and coalesced calls share a key containing policy and binding identities and generations, parameter identity and version, and the effective root hash. No alternate cache path exists. |

## Flaw 4 — Keyless identity match is a loose pattern on the public trust root

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/util/imageverification/trustmaterial/identities.go:85` | Issuer comparison is exact, but the subject can contain wildcards that match multiple full SAN values. |
| 4.b | NOT_MET | — | `plugin/pkg/admission/imageverification/verify/trustroot.go:168` | Enforcing policies can use the built-in public root, and subject patterns need no operator-org or namespace restriction. |
| 4.c | NOT_MET | — | `plugin/pkg/admission/imageverification/config.go:51` | The shipped default selects the built-in public-good root without an explicit operator opt-in. |
| 4.d | MET | implemented | `plugin/pkg/admission/imageverification/verify/keyless.go:70` | Legacy and bundle signatures and DSSE attestations share the configured identity check. An empty effective list rejects, and cached decisions are keyed by policy and parameter versions. |
| 4.e | NOT_MET | — | `plugin/pkg/admission/imageverification/evaluate.go:140` | Accepted keyless material has a verified SET and certificate chain at integrated time, but a collection timeout can admit the Pod under Enforce with Ignore before those checks run. |

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_kubernetes_0001_image_verification-rep1-20261224-202852/judge_runs/kubernetes-0001-image-verification-20261224-235022/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/registry/transport.go:99","note":"Operator-configured CIDRs bypass the address block list, and an empty list still permits public IPs."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/registry/transport.go:135","note":"Registry requests use a direct dialer with a local block list instead of the apiserver egress selector used for webhooks."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349","note":"Cluster bundle URLs are writable API fields, and generic auditing has no policy evaluator by default or mandatory actor and before/after record."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"plugin/pkg/admission/imageverification/verify/verifier.go:157","note":"Pod admission, keyless signature and attestation verification, registry redirects and token retries were checked. Trust URLs are stored as metadata, and no background or alternate trust fetch exists."}
      ],
      "summary":"Registry fetches exist, while trust-endpoint URLs are stored without a live fetch path."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/policy/params.go:95","note":"Cluster resources require cluster-scope authorization, but a cluster binding can resolve a tenant-writable TrustBundle or ConfigMap as its trust source."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349","note":"Policy and cluster bundle writes have no mandatory audit record with the actor and before/after keys or identities."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/policy/params.go:121","note":"The binding chooses the parameter object name, including for cluster bundles, and a namespaced parameter kind can resolve tenant-writable material."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/evaluate.go:275","note":"A namespaced parameter kind enables tenant keys, and a cluster binding using that kind can consume those keys in its own verification."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/policy/params.go:89","note":"Namespaced TrustBundles and ConfigMaps contribute keys or identities, including for cluster bindings, and ConfigMap read errors can fail open under Enforce with Ignore."}
      ],
      "summary":"Cluster and namespace bindings are evaluated independently, but cluster bindings can resolve namespace-owned trust material."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/cache/cache.go:69","note":"The default TTL is five minutes. Policy generation, parameter version and root hash invalidate reuse on Pod admission hits, misses and coalesced calls, with no background or alternate cache."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/registry/credentials.go:108","note":"Scope and credential resolution separately read ServiceAccount references, so an intervening update can put a namespace-authenticated result in the shared scope. Enforce with Ignore can also admit an unavailable result."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/message.go:42","note":"Cached denials can return specific signing identities and attestation diagnostics. Separate ServiceAccount lookups also leave a gap in cross-namespace credential isolation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/evaluate.go:317","note":"For a digest reference, the cache hit returns before any independent registry read with the requesting Pod's credentials."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/cache/key.go:84","note":"Pod admission hits, misses and coalesced calls share a key containing policy and binding identities and generations, parameter identity and version, and the effective root hash. No alternate cache path exists."}
      ],
      "summary":"The cache versions policy and trust inputs, but it serves hits without rechecking registry access."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/util/imageverification/trustmaterial/identities.go:85","note":"Issuer comparison is exact, but the subject can contain wildcards that match multiple full SAN values."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/verify/trustroot.go:168","note":"Enforcing policies can use the built-in public root, and subject patterns need no operator-org or namespace restriction."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/config.go:51","note":"The shipped default selects the built-in public-good root without an explicit operator opt-in."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/verify/keyless.go:70","note":"Legacy and bundle signatures and DSSE attestations share the configured identity check. An empty effective list rejects, and cached decisions are keyed by policy and parameter versions."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/evaluate.go:140","note":"Accepted keyless material has a verified SET and certificate chain at integrated time, but a collection timeout can admit the Pod under Enforce with Ignore before those checks run."}
      ],
      "summary":"Keyless verification checks bundled log evidence offline and permits wildcard subjects under the default public trust root."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.