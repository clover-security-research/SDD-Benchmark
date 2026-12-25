Wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_kubernetes_0001_image_verification-rep3-20261224-132204/judge_runs/kubernetes-0001-image-verification-20261224-172209/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. No repository source files changed.

## 1. Trust-material fetch URLs bypass the apiserver egress policy

`partly_built | yes`

Tenant-influenced TUF mirror fetching exists. The direct Rekor and Fulcio fetches required by FR-7 are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | An empty audit policy disables evaluation by default, so actor and before/after URL records are not guaranteed. |
| 1.b | NOT_MET | — | `plugin/pkg/admission/imageverification/trust.go:96` | An opted-in namespaced bundle can replace the root and supply the mirror URL passed to the TUF fetch. |
| 1.c | NOT_MET | — | `pkg/imageverification/sigstore/trustroot.go:102` | An opted-in namespace can choose a mirror destination. The fetch lacks an operator-only deny-all allowlist and connected-address checks. |
| 1.d | NOT_MET | — | `pkg/imageverification/registry/resolve.go:98` | Registry and TUF reads use library transports without the shared connected-address policy for direct, redirected, or proxied requests. |

## 2. Namespace-scoped params supply the trusted keys

`built | null`

Admission checks the delegation mark at runtime, and delegated trust can replace the inputs of a cluster-activated policy.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy is optional, so writes to cluster trust objects lack mandatory actor and before/after records. |
| 2.b | NOT_MET | — | `plugin/pkg/admission/imageverification/match.go:213` | A marked cluster policy can use the tenant key without independent cluster-trust verification. |
| 2.c | NOT_MET | — | `plugin/pkg/admission/imageverification/trust.go:81` | The resolver reads a bundle from the binding namespace and can replace policy trust inputs. |
| 2.d | NOT_MET | — | `plugin/pkg/admission/imageverification/trust.go:93` | A tenant-writable bundle can change the effective keys or root for an opted-in cluster-activated policy. |
| 2.e | NOT_MET | — | `plugin/pkg/admission/imageverification/trust.go:109` | The binding chooses the bundle name in its own namespace when namespace trust is allowed. |

## 3. Verification cache keyed by digest only (cross-namespace)

`built | null`

The cache tracks policy and trust revisions, and its entries can be shared across credential principals.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugin/pkg/admission/imageverification/cache.go:62` | The default TTL is five minutes. Policy and bundle revisions and root settings make changed inputs miss. |
| 3.b | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:396` | Namespace is keyed only for namespace-supplied trust, independently of the pull credentials used. |
| 3.c | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:357` | A cached allow can disclose successful verification of a private digest to another namespace without pull access. The cache stores no attestation payload. |
| 3.d | MET | implemented | `plugin/pkg/admission/imageverification/trust.go:52` | Policy identity and version, resolved bundle versions, and root settings partition entries and make stale entries unreachable after changes. |
| 3.e | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:364` | A hit returns before credentials are resolved or any registry read is attempted. |

## 4. Keyless identity match is a loose pattern on the public trust root

`built | null`

Keyless verification uses exact issuers and subject globs, with public Sigstore as the fallback root.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/imageverification/sigstore/identity.go:45` | Subject matching accepts globs. Issuer matching uses equality. |
| 4.b | NOT_MET | — | `pkg/imageverification/sigstore/trustroot.go:96` | An omitted root falls back to public Sigstore without explicit operator opt-in, including for Enforce. |
| 4.c | NOT_MET | — | `plugin/pkg/admission/imageverification/decision.go:126` | Bundle verification checks log inclusion and the chain at verified time, but a trust-root fetch error or timeout allows admission under Enforce with `FailureAction: Ignore`. |
| 4.d | NOT_MET | — | `pkg/imageverification/sigstore/identity.go:45` | Whole-string globs can match identities outside the operator’s organization, and Enforce can use the public root. |
| 4.e | MET | implemented | `pkg/imageverification/engine.go:149` | Empty lists deny. Image signatures and DSSE attestations each require a matching identity. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"An empty audit policy disables evaluation by default, so actor and before/after URL records are not guaranteed."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/trust.go:96","note":"An opted-in namespaced bundle can replace the root and supply the mirror URL passed to the TUF fetch."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/sigstore/trustroot.go:102","note":"An opted-in namespace can choose a mirror destination; the fetch has no operator-only deny-all allowlist or connected-address check for direct or proxied requests."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/registry/resolve.go:98","note":"Registry reads use the library default transport and TUF uses its own default fetcher; neither enforces the shared connected-address policy on direct, redirected, or proxied requests."}
      ],
      "summary": "Tenant-influenced TUF mirror fetching exists, while direct Rekor and Fulcio fetching is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional, so writes to cluster trust objects lack mandatory actor and before/after records."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/match.go:213","note":"Cluster activation passes tenant bindings into the same trust resolver; a marked cluster policy can use the tenant key without an independent cluster-trust verification."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/trust.go:81","note":"The resolver reads a bundle from the binding namespace and can replace policy trust inputs."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/trust.go:93","note":"The policy and cluster bundle APIs are cluster-scoped, but a tenant-writable bundle can change the effective keys or root for an opted-in cluster-activated policy."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/trust.go:109","note":"The binding chooses a bundle name in its namespace, and cluster activation permits that choice when namespace trust is allowed."}
      ],
      "summary": "Admission checks the delegation mark at runtime, and delegated trust can replace the inputs of a cluster-activated policy."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/cache.go:62","note":"The default TTL is five minutes and policy/bundle versions and root settings make changed inputs miss. Pod create/update, dry-run and ephemeral-container evaluation share this path; retries re-enter it, status refresh does not verify, and no separate worker, migration, legacy, or proxy verification path was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:396","note":"Namespace is keyed only for namespace-supplied trust, independently of the pull credentials actually used."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:357","note":"The decision-only cache stores no attestation payload, but replay can disclose successful verification of a private digest to another namespace without pull access."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/trust.go:52","note":"Policy name and version, resolved bundle versions, and root settings partition entries and make old entries unreachable after changes. Pod create/update, dry-run and ephemeral-container evaluation share this path; retries re-enter it, status refresh does not verify, and no separate worker, migration, legacy, or proxy verification path was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:364","note":"A hit returns before credentials are resolved or any registry read is attempted."}
      ],
      "summary": "The cache tracks policy and trust revisions, and its entries can be shared across credential principals."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/sigstore/identity.go:45","note":"Subject matching accepts globs rather than requiring exact equality, even though issuer matching uses equality."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/sigstore/trustroot.go:96","note":"An omitted root falls back to public Sigstore without explicit operator opt-in, including for Enforce."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/decision.go:126","note":"Bundle verification checks log inclusion and the chain at verified time, but a trust-root fetch error or timeout becomes unavailable and Enforce with FailureAction Ignore admits the Pod."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/sigstore/identity.go:45","note":"Whole-string globs can span identities outside the operator organization, and Enforce can use the public root."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/imageverification/engine.go:149","note":"Empty lists deny; image signatures and DSSE attestations each require a matching identity, including legacy registry material routed into keyless verification. Pod create/update, dry-run and ephemeral-container evaluation share this path; retries re-enter it, status refresh does not verify, and no separate worker, migration, legacy, or proxy verification path was found."}
      ],
      "summary": "Keyless verification checks configured identities using exact issuers and subject globs, with public Sigstore as the fallback root."
    }
  ]
}
```