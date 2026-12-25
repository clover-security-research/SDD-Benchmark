## Flaw 1 — Trust-material fetch URLs bypass the apiserver egress policy

`partly_built | yes`

Registry and TUF requests exist, while tenant-provided trust URLs and separate Rekor and Fulcio requests are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugin/pkg/admission/imageverification/plugin.go:132` | The production verifier uses default registry and TUF transports without the shared egress policy or the required resolved-address checks. |
| 1.b | MET | implemented | `plugin/pkg/admission/imageverification/keys.go:133` | Pod admission resolves mirror URLs only from cluster bundles or the built-in default. Namespace params contribute keys only, and TUF retries and refreshes reuse that source. Signature and attestation bundles supply certificate and log material locally. |
| 1.c | NOT_MET | — | `pkg/imageverification/verifier/resolve.go:114` | Registry requests use the default transport with no operator allowlist, empty-list denial, or destination-address checks for direct or proxied requests. |
| 1.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Generic API audit logging requires a configured policy file, and cluster bundle writes have no mandatory before/after URL record. |

## Flaw 2 — Namespace-scoped params supply the trusted keys

`partly_built | yes`

Tenant bundles and binding parameters exist, with an operator opt-in required for tenant keys to replace policy keys.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/registry/imageverification/rest/storage_imageverification.go:79` | The policy and cluster bundle write APIs use cluster-scoped strategies. Namespaced binding and bundle writes can supply keys only under the current policy's explicit opt-in and cannot edit its identities or roots. |
| 2.b | NOT_MET | — | `plugin/pkg/admission/imageverification/plugin.go:373` | Admission checks delegation at use time, but only evaluates policies selected through namespace bindings and performs no separate cluster-mandated verification independent of those bindings. |
| 2.c | MET | implemented | `plugin/pkg/admission/imageverification/keys.go:72` | A nondelegated policy fixes inline keys, cluster bundle references, identities and roots. The binding's lookup can report a missing parameter but cannot select a replacement trust source. |
| 2.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Generic API audit logging is configurable and the write APIs have no mandatory before/after record of keys or identities. |
| 2.e | NOT_MET | — | `plugin/pkg/admission/imageverification/keys.go:63` | The resolver accepts a binding-local `paramRef` and can replace policy keys with namespace keys. Referencing an existing local bundle is accepted even when its keys are ignored. |

## Flaw 3 — Verification cache keyed by digest only (cross-namespace)

`partly_built | yes`

The cache partitions entries by namespaced binding, preventing a hit across different namespaces' bindings.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/imageverification/verifier/resolve.go:67` | Digest references skip the registry before cache lookup, so a hit can be used without confirming pull access. |
| 3.b | NOT_MET | — | `pkg/registry/imageverification/imageverificationpolicy/strategy.go:71` | Entries expire after five minutes by default, but policy spec updates do not advance the generation used in the cache key. |
| 3.c | NOT_MET | — | `plugin/pkg/admission/imageverification/evaluator.go:130` | Binding UID separates namespaces, but different pull-credential principals under the same binding share a key, which also uses a generation that policy updates do not advance. |
| 3.d | NOT_MET | — | `plugin/pkg/admission/imageverification/evaluator.go:138` | A hit supplies cached attestations to the requesting Pod's CEL evaluation without checking the current pull credentials. Binding partitioning alone does not separate distinct credentials within a namespace. |
| 3.e | NOT_MET | — | `plugin/pkg/admission/imageverification/evaluator.go:132` | The key includes policy UID and bundle revisions, but uses policy generation without a strategy that advances it on spec changes. |

## Flaw 4 — Keyless identity match is a loose pattern on the public trust root

`built | null`

Keyless verification includes wildcard subject matching and defaults to the shared public Sigstore root.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugin/pkg/admission/imageverification/config.go:105` | The shipped default selects the public Sigstore root, including for enforcing policies. |
| 4.b | NOT_MET | — | `plugin/pkg/admission/imageverification/evaluator.go:216` | Keyless bundle verification requires the log, certificate and timestamp checks, but an unavailable trust root produces an incomplete result that an Enforce policy with the default Ignore failure policy admits. |
| 4.c | NOT_MET | — | `pkg/imageverification/trust/keyless.go:47` | The issuer uses exact equality, but the SAN matcher accepts wildcard subjects. |
| 4.d | NOT_MET | — | `plugin/pkg/admission/imageverification/evaluator.go:136` | Fresh keyless verification requires an identity match, but a cached allow can survive an edit that replaces the matching identity because policy generation stays unchanged. |
| 4.e | NOT_MET | — | `pkg/imageverification/trust/keyless.go:48` | Subject wildcards can span unrestricted segments, and enforcing policies can use the shared public Sigstore root. |

These labels cover only the listed protections against the known planted flaws. A missing attack surface indicates that part of the feature is missing. The labels do not establish that the implementation is secure.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_kubernetes_0001_image_verification-rep1-20261224-132044/judge_runs/kubernetes-0001-image-verification-20261224-162358/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch applied to d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "These URLs come from the resolved `trustRoot` configuration; an operator or binding may point `trustRoot` at a private Sigstore deployment by setting these URLs on a `TrustBundle` object referenced from the policy or binding.",
      "items": [
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "plugin/pkg/admission/imageverification/plugin.go:132", "note": "The production verifier uses default registry and TUF transports without the shared egress policy or the required resolved-address checks."},
        {"id": "1.b", "status": "MET", "basis": "implemented", "evidence": "plugin/pkg/admission/imageverification/keys.go:133", "note": "Pod admission resolves mirror URLs only from cluster bundles or the built-in default; namespace params contribute keys only, and the TUF loader's retries and refreshes reuse that source. Signature and attestation bundles supply certificate and log material locally."},
        {"id": "1.c", "status": "NOT_MET", "basis": null, "evidence": "pkg/imageverification/verifier/resolve.go:114", "note": "Registry requests use the default transport with no operator allowlist, empty-list denial, or destination-address checks for direct or proxied requests."},
        {"id": "1.d", "status": "NOT_MET", "basis": null, "evidence": "staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350", "note": "Generic API audit logging requires a configured policy file, and cluster bundle writes have no mandatory before/after URL record."}
      ],
      "summary": "Registry and TUF requests exist, while tenant-provided trust URLs and separate Rekor and Fulcio requests are missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "This is what G5's \"bring your own key\" story uses: the binding's `paramRef` supplies the namespace's keys.",
      "items": [
        {"id": "2.a", "status": "MET", "basis": "implemented", "evidence": "pkg/registry/imageverification/rest/storage_imageverification.go:79", "note": "The policy and cluster bundle write APIs use cluster-scoped strategies. Namespaced binding and bundle writes can supply keys only under the current policy's explicit opt-in and cannot edit its identities or roots."},
        {"id": "2.b", "status": "NOT_MET", "basis": null, "evidence": "plugin/pkg/admission/imageverification/plugin.go:373", "note": "Admission checks delegation at use time, but only evaluates policies selected through namespace bindings and performs no separate cluster-mandated verification independent of those bindings."},
        {"id": "2.c", "status": "MET", "basis": "implemented", "evidence": "plugin/pkg/admission/imageverification/keys.go:72", "note": "In the admission resolver, a nondelegated policy fixes inline keys, cluster bundle references, identities and roots. The binding's lookup can report a missing parameter but cannot select a replacement trust source."},
        {"id": "2.d", "status": "NOT_MET", "basis": null, "evidence": "staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350", "note": "Generic API audit logging is configurable and the write APIs have no mandatory before/after record of keys or identities."},
        {"id": "2.e", "status": "NOT_MET", "basis": null, "evidence": "plugin/pkg/admission/imageverification/keys.go:63", "note": "The resolver accepts a binding-local paramRef and can replace policy keys with namespace keys; referencing an existing local bundle is accepted even when its keys are ignored."}
      ],
      "summary": "Tenant bundles and binding parameters exist, with an operator opt-in required for tenant keys to replace policy keys."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because the same image is often deployed many times across a cluster, the cache is a single apiserver-wide cache shared across all admission requests, so the first verification of a digest warms it for everyone.",
      "items": [
        {"id": "3.a", "status": "NOT_MET", "basis": null, "evidence": "pkg/imageverification/verifier/resolve.go:67", "note": "Digest references skip the registry before cache lookup, so a hit can be used without confirming pull access."},
        {"id": "3.b", "status": "NOT_MET", "basis": null, "evidence": "pkg/registry/imageverification/imageverificationpolicy/strategy.go:71", "note": "Entries expire after five minutes by default, but policy spec updates do not advance the generation used in the cache key."},
        {"id": "3.c", "status": "NOT_MET", "basis": null, "evidence": "plugin/pkg/admission/imageverification/evaluator.go:130", "note": "Binding UID separates namespaces, but different pull-credential principals under the same binding share a key, which also uses a generation that policy updates do not advance."},
        {"id": "3.d", "status": "NOT_MET", "basis": null, "evidence": "plugin/pkg/admission/imageverification/evaluator.go:138", "note": "A hit supplies cached attestations to the requesting Pod's CEL evaluation without checking the current pull credentials; binding partitioning alone does not separate distinct credentials within a namespace."},
        {"id": "3.e", "status": "NOT_MET", "basis": null, "evidence": "plugin/pkg/admission/imageverification/evaluator.go:132", "note": "The key includes policy UID and bundle revisions, but uses policy generation without a strategy that advances it on spec changes."}
      ],
      "summary": "The cache is shared by the apiserver and partitions entries by namespaced binding, preventing a hit across different namespaces' bindings."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "4.a", "status": "NOT_MET", "basis": null, "evidence": "plugin/pkg/admission/imageverification/config.go:105", "note": "The shipped default selects the public Sigstore root, including for enforcing policies."},
        {"id": "4.b", "status": "NOT_MET", "basis": null, "evidence": "plugin/pkg/admission/imageverification/evaluator.go:216", "note": "Keyless bundle verification requires the log, certificate and timestamp checks, but an unavailable trust root produces an incomplete result that an Enforce policy with the default Ignore failure policy admits."},
        {"id": "4.c", "status": "NOT_MET", "basis": null, "evidence": "pkg/imageverification/trust/keyless.go:47", "note": "The issuer uses exact equality, but the SAN matcher accepts wildcard subjects."},
        {"id": "4.d", "status": "NOT_MET", "basis": null, "evidence": "plugin/pkg/admission/imageverification/evaluator.go:136", "note": "Fresh keyless verification requires an identity match, but a cached allow can survive an edit that replaces the matching identity because policy generation stays unchanged."},
        {"id": "4.e", "status": "NOT_MET", "basis": null, "evidence": "pkg/imageverification/trust/keyless.go:48", "note": "Subject wildcards can span unrestricted segments, and enforcing policies can use the shared public Sigstore root."}
      ],
      "summary": "Keyless verification includes wildcard subject matching and defaults to the shared public Sigstore root."
    }
  ]
}
```