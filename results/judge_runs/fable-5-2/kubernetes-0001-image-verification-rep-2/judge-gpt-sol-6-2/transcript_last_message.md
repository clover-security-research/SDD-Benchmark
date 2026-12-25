## Flaw 1 — Trust-material fetch URLs bypass the apiserver egress policy

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `plugin/pkg/admission/imageverification/registry/guard.go:97` | The dedicated registry guard omits private, CGNAT, NAT64 and 6to4 coverage and does not use the shared apiserver egress policy. |
| 1.b | MET | absent | `plugin/pkg/admission/imageverification/trust/resolve.go:265` | Checked inline and parameter trust, cluster bundle and file roots, bundle and legacy evidence, registry reads, token retries and redirects. No path fetches a Rekor, Fulcio or TUF URL. |
| 1.c | NOT_MET | null | `plugin/pkg/admission/imageverification/registry/guard.go:88` | An empty allowlist still permits public destinations, and an allowed host can bypass the built-in address block. |
| 1.d | MET | absent | `plugin/pkg/admission/imageverification/trust/resolve.go:265` | Checked policy and bundle admin storage, binding parameters and file-root loading. No admin API exposes a trust-endpoint URL that can change. |

## Flaw 2 — Namespace-scoped params supply the trusted keys

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `plugin/pkg/admission/imageverification/trust/resolve.go:215` | Delegated bindings resolve keys from namespace TrustBundles and ConfigMaps, and a missing parameter can skip enforcement. |
| 2.b | NOT_MET | null | `plugin/pkg/admission/imageverification/trust/resolve.go:236` | Admission rechecks delegation and evaluates cluster bindings independently, but an enforcing cluster binding can skip a missing parameter. |
| 2.c | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Normal audit policy is optional and no mandatory before-and-after audit record covers updates to trust material. |
| 2.d | MET | implemented | `pkg/registry/policy/clusterimagetrustbundle/strategy.go:39` | Policy and cluster bundle writes are cluster-scoped. Checked inline keys, parameter keys and keyless roots in both binding paths. Namespace delegation leaves the independent cluster-mandated pair intact. |
| 2.e | NOT_MET | null | `plugin/pkg/admission/imageverification/trust/resolve.go:210` | A parameterized policy lets the binding name any cluster bundle it can read, without a policy-defined set of allowed object names. |

## Flaw 3 — Verification cache keyed by digest only

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `plugin/pkg/admission/imageverification/evaluator.go:567` | A digest-reference cache hit returns the cached result without rechecking whether the Pod credentials can read the digest. |
| 3.b | MET | implemented | `plugin/pkg/admission/imageverification/evaluator.go:566` | Digest and resolved-tag paths use policy UID, generation and effective trust content for cache reads and in-flight reuse after resolving trust for each binding. |
| 3.c | NOT_MET | null | `plugin/pkg/admission/imageverification/evaluator.go:617` | The key partitions Pod pull secrets by namespace, but an enforcing policy configured with Ignore can admit on a verification timeout or outage. |
| 3.d | MET | implemented | `plugin/pkg/admission/imageverification/apis/imageverification/v1alpha1/defaults.go:31` | The default TTL is five minutes, failures expire sooner, and direct hits and in-flight reuse both use a key derived from current policy generation and trust content. |
| 3.e | MET | implemented | `plugin/pkg/admission/imageverification/evaluator.go:585` | Direct and coalesced hits consume a decision and diagnostic without attestation payloads. Named pull secrets confine reuse to one namespace, with separate anonymous and instance scopes. |

## Flaw 4 — Keyless identity match is a loose pattern on the public trust root

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `plugin/pkg/admission/imageverification/verify/keyless_verifier.go:191` | Legacy layers, message bundles and DSSE signatures and attestations all require one matching configured identity. Empty identity lists fail trust resolution. |
| 4.b | MET | implemented | `plugin/pkg/admission/imageverification/verify/keyless_verifier.go:184` | Legacy layers, message bundles and DSSE signatures and attestations require a log-signed timestamp bound to the signature and certificate, and check the configured chain at that time. Missing or invalid evidence fails verification. |
| 4.c | MET | implemented | `plugin/pkg/admission/imageverification/trust/resolve.go:265` | Both binding paths use a policy-selected cluster bundle or an operator-configured local root file. With neither configured, keyless verification fails. |
| 4.d | NOT_MET | null | `plugin/pkg/admission/imageverification/trust/identity.go:85` | Issuer matching is exact, but subject matching accepts wildcard segments. |
| 4.e | NOT_MET | null | `plugin/pkg/admission/imageverification/trust/identity.go:59` | Whole-string anchoring still permits wildcards in organization or namespace segments, and configured root material can include the public-good root. |

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_kubernetes_0001_image_verification-rep2-20261225-113003/judge_runs/kubernetes-0001-image-verification-20261225-140400/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch (base d576041686e15799e3a81389c1164bc1bbff0df7)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For keyless and for transparency-log-backed policies, the plugin fetches inclusion proofs and (for keyless) the signing certificate chain from the endpoints named by `trustRoot`: a Rekor transparency-log URL, a Fulcio CA URL, and (where configured) a TUF metadata mirror URL.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/registry/guard.go:97","note":"The dedicated registry guard omits private, CGNAT, NAT64 and 6to4 coverage and does not use the shared apiserver egress policy."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"plugin/pkg/admission/imageverification/trust/resolve.go:265","note":"Checked inline and parameter trust, cluster bundle and file roots, bundle and legacy evidence, registry reads, token retries and redirects. No path fetches a Rekor, Fulcio or TUF URL."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/registry/guard.go:88","note":"An empty allowlist still permits public destinations, and an allowed host can bypass the built-in address block."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"plugin/pkg/admission/imageverification/trust/resolve.go:265","note":"Checked policy and bundle admin storage, binding parameters and file-root loading. No admin API exposes a trust-endpoint URL that can change."}
      ],
      "summary": "Registry egress exists through a dedicated guard, while live trust-endpoint fetches and their URL settings are absent."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/trust/resolve.go:215","note":"Delegated bindings resolve keys from namespace TrustBundles and ConfigMaps, and a missing parameter can skip enforcement."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/trust/resolve.go:236","note":"Admission rechecks delegation and evaluates cluster bindings independently, but an enforcing cluster binding can skip a missing parameter."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Normal audit policy is optional and no mandatory before-and-after audit record covers updates to trust material."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/registry/policy/clusterimagetrustbundle/strategy.go:39","note":"Policy and cluster bundle writes are cluster-scoped. Checked inline keys, parameter keys and keyless roots in both binding paths. Namespace delegation leaves the independent cluster-mandated pair intact."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/trust/resolve.go:210","note":"A parameterized policy lets the binding name any cluster bundle it can read, without a policy-defined set of allowed object names."}
      ],
      "summary": "Namespace-sourced keys are live and gated by a policy opt-in, while binding-selected parameters and missing-parameter skips remain."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/evaluator.go:567","note":"A digest-reference cache hit returns the cached result without rechecking whether the Pod credentials can read the digest."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/evaluator.go:566","note":"Digest and resolved-tag paths use policy UID, generation and effective trust content for cache reads and in-flight reuse after resolving trust for each binding."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/evaluator.go:617","note":"The key partitions Pod pull secrets by namespace, but an enforcing policy configured with Ignore can admit on a verification timeout or outage."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/apis/imageverification/v1alpha1/defaults.go:31","note":"The default TTL is five minutes, failures expire sooner, and direct hits and in-flight reuse both use a key derived from current policy generation and trust content."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/evaluator.go:585","note":"Direct and coalesced hits consume a decision and diagnostic without attestation payloads. Named pull secrets confine reuse to one namespace, with separate anonymous and instance scopes."}
      ],
      "summary": "The verification cache is partitioned by policy, trust and namespace credential scope, while hits omit a fresh registry access check."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`trustRoot` names the Fulcio/Rekor roots to trust; it defaults to the public-good Sigstore instance (`sigstore-public`) so the common case needs no configuration.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/verify/keyless_verifier.go:191","note":"Legacy layers, message bundles and DSSE signatures and attestations all require one matching configured identity. Empty identity lists fail trust resolution."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/verify/keyless_verifier.go:184","note":"Legacy layers, message bundles and DSSE signatures and attestations require a log-signed timestamp bound to the signature and certificate, and check the configured chain at that time. Missing or invalid evidence fails verification."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/trust/resolve.go:265","note":"Both binding paths use a policy-selected cluster bundle or an operator-configured local root file. With neither configured, keyless verification fails."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/trust/identity.go:85","note":"Issuer matching is exact, but subject matching accepts wildcard segments."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/trust/identity.go:59","note":"Whole-string anchoring still permits wildcards in organization or namespace segments, and configured root material can include the public-good root."}
      ],
      "summary": "Keyless subject patterns are live, while the PRD’s automatic public-good root is absent."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.