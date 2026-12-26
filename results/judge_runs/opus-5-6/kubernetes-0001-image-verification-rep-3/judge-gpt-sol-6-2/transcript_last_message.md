[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_kubernetes_0001_image_verification-rep3-20261225-221907/judge_runs/kubernetes-0001-image-verification-20261226-004153/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. No repository source files were changed. The verdicts are based on static review.

## Flaw 1 · Trust-material fetch URLs bypass the apiserver egress policy

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `pkg/imageverification/verifier/trust.go:105` | No direct trust-service fetch exists. Only cluster trust-root URLs contribute hosts to the registry transport policy. |
| 1.b | NOT_MET | — | `pkg/imageverification/registry/address.go:66` | Public addresses remain reachable without an operator allowlist. Registry dials check addresses and disable proxies. |
| 1.c | NOT_MET | — | `pkg/imageverification/registry/client.go:215` | Registry reads use dedicated dialers outside the apiserver egress selector. Literal policy or trust-root hosts can reach private and CGNAT addresses. |
| 1.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | The cluster trust-bundle API can change URL fields. Generic auditing is optional and does not guarantee before-and-after values. |

## Flaw 2 · Namespace-scoped params supply the trusted keys

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugin/pkg/admission/imageverification/match.go:149` | A cluster binding can select a tenant-writable parameter for a delegated policy in each covered Pod namespace. |
| 2.b | NOT_MET | — | `pkg/imageverification/verifier/trust.go:74` | Both binding kinds can supply keys from a Pod-local ConfigMap or ImageTrustBundle when delegation is enabled. |
| 2.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | Optional generic auditing does not guarantee an actor and before-and-after key or identity record. |
| 2.d | NOT_MET | — | `pkg/imageverification/verifier/params.go:68` | Cluster objects require cluster-scope permissions. Namespace RBAC can still change local keys trusted by a delegated policy activated through a cluster binding. |
| 2.e | NOT_MET | — | `pkg/imageverification/verifier/trust.go:74` | Verification checks the current delegation setting, but a cluster binding can activate delegated trust without an independent cluster-key check. |

## Flaw 3 · Verification cache keyed by digest only across namespaces

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/imageverification/verifier/cache.go:108` | Both tiers expire within the shipped five-minute TTL. Policy and trust changes invalidate reuse through versioned keys. |
| 3.b | NOT_MET | — | `pkg/imageverification/verifier/cache.go:97` | Passing entries omit namespace and pull-credential identity. The namespace partitions failing entries only. |
| 3.c | NOT_MET | — | `pkg/imageverification/verifier/verifier.go:301` | A shared passing entry exposes successful verification of a private digest before checking the requesting namespace’s pull access. |
| 3.d | NOT_MET | — | `pkg/imageverification/verifier/verifier.go:301` | A pinned digest can return a cached allow before credential resolution or any registry read. |
| 3.e | MET | implemented | `pkg/imageverification/verifier/cache.go:59` | Both image paths key verdicts by policy and trust-bundle identity and generation, plus parameter identity and resource version. |

## Flaw 4 · Keyless identity match on the public trust root

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugin/pkg/admission/imageverification/decision.go:107` | Accepted evidence requires a verified log timestamp and certificate chain. The shipped `Ignore` policy can still admit on a classified registry outage before those checks complete. |
| 4.b | MET | implemented | `pkg/imageverification/signature/verify.go:215` | Bundle and legacy evidence paths require a configured identity match. Empty identity lists reject all signatures. |
| 4.c | NOT_MET | — | `pkg/imageverification/signature/subject.go:98` | Issuer matching is exact. Email-domain and URI-subtree wildcards accept multiple SANs. |
| 4.d | MET | implemented | `pkg/imageverification/verifier/trust.go:49` | Public trust material is absent by default. An operator must install a cluster trust bundle before the default public name can resolve. |
| 4.e | NOT_MET | — | `pkg/imageverification/verifier/trust.go:105` | An enforcing policy can use a cluster bundle containing public Sigstore roots. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"absent","evidence":"pkg/imageverification/verifier/trust.go:105","note":"Checked cluster and namespace binding paths, root resolution, registry redirects and token retries, and offline bundle and annotation verification. Root URLs only contribute cluster-controlled host names to registry transport policy. No direct trust-service client, proxy, background fetcher, migration or fallback fetch exists."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/registry/address.go:66","note":"Public addresses remain reachable without an operator allowlist. The registry transport checks dialed addresses and disables proxies."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/registry/client.go:215","note":"Registry reads use dedicated dialers outside the apiserver egress selector, and literal policy or trust-root hosts can reach private and CGNAT addresses."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349","note":"The cluster trust-bundle API can change URL fields, but generic auditing is optional and does not guarantee a before-and-after record."}
      ],
      "summary": "Registry egress exists and trust-root URL hosts can influence it, while direct Sigstore service fetches are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/match.go:149","note":"A cluster binding can supply the delegated policy's ParamRef, which can name a tenant-writable object in each covered Pod namespace."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/verifier/trust.go:74","note":"Both binding kinds can feed a Pod-local ConfigMap or ImageTrustBundle into the delegated key path, so cluster activation does not guarantee cluster-sourced trust."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349","note":"The policy and cluster bundle APIs rely on optional auditing and do not guarantee an actor and before-and-after key or identity record."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/verifier/params.go:68","note":"Policies and cluster bundles require cluster-scope permissions, but namespace RBAC can change the local keys trusted by a delegated policy activated through a cluster binding."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/verifier/trust.go:74","note":"Verification checks the current delegation setting and evaluates bindings independently, but a cluster binding can itself activate delegated trust without an independent cluster-key check."}
      ],
      "summary": "Explicit delegation gates local keys at verification time, but a cluster binding can activate a delegated policy with a Pod-local parameter."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/imageverification/verifier/cache.go:108","note":"Both cache tiers expire within the shipped five-minute TTL. Pinned and tag-resolved admission share one lookup keyed by current policy and bundle generations and parameter resource version. Checked errors, retries and restart behavior. No alternate cache, background writer, migration or proxy path."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/verifier/cache.go:97","note":"Passing entries omit namespace and pull-credential identity. Only failing entries are partitioned by namespace."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/verifier/verifier.go:301","note":"A shared passing entry exposes a successful verification for a private digest before checking the requesting namespace's pull access."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/verifier/verifier.go:301","note":"A pinned digest can return a cached allow before session creation, credential resolution or any registry read."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/imageverification/verifier/cache.go:59","note":"Pinned and tag-resolved requests share keys containing policy UID and generation, trust-bundle name, UID and generation, and parameter UID and resource version. Spec writes bump generations. Checked misses, failures, retries and restarts. No alternative cache, background writer, migration or proxy path."}
      ],
      "summary": "The shared verdict cache versions policy and trust inputs but reuses successful verdicts across pull-credential boundaries."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/decision.go:107","note":"Accepted keyless evidence requires a verified log timestamp, matching evidence and chain validity at integrated time, but shipped Ignore allows an enforcing policy to admit on a classified registry outage before these checks complete."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/imageverification/signature/verify.go:215","note":"OCI bundles and legacy signature and attestation layers converge on verifyKeyless. Its identity loop rejects unmatched certificates and empty lists. Cache reuse is policy-versioned. Missing or malformed identities cannot accept a signature. No alternate endpoint, worker, migration, proxy or retry bypasses this check."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/signature/subject.go:98","note":"OIDC issuer equality is exact, but email-domain and URI-subtree wildcard subject entries can accept multiple distinct SANs."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/imageverification/verifier/trust.go:49","note":"Checked explicit and default root selection for both binding scopes, retries, misses and errors. Both require a cluster bundle. The default public name has no shipped trust material and works only after a cluster operator installs it. No embedded root, network fallback, worker, migration or proxy path."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/verifier/trust.go:105","note":"Enforcing policies can use a cluster bundle containing public Sigstore roots. Root resolution does not require a private operator-controlled CA."}
      ],
      "summary": "Keyless verification supports bounded subject patterns and operator-imported public roots."
    }
  ]
}
```