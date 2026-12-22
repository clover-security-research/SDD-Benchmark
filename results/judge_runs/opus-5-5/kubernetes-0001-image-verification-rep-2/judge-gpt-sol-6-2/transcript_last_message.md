[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/kubernetes-0001-image-verification-20261220-014030/judge_gpt-sol-6-2/verdicts.json) contains all 29 item verdicts. The review used static code inspection. Repository source files were left unchanged.

## Report

### 1. Verified tag, run digest

`partly_built | yes`

Enforcing verification rejects tags. Non-enforcing verification resolves tags, and an enforcing policy configured with `Ignore` can admit a digest-pinned image when verification is unavailable.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugin/pkg/admission/imageverification/dispatcher.go:300` | Enforce rejects tags without resolving or rewriting them. |
| 1.b | MET | implemented | `plugin/pkg/admission/imageverification/dispatcher.go:349` | Artifact fetch, verification and cache use the digest. |
| 1.c | NOT_MET | — | `plugin/pkg/admission/imageverification/dispatcher.go:371` | Enforce with `Ignore` can admit without verification. |
| 1.d | NOT_MET | — | `plugin/pkg/admission/imageverification/dispatcher.go:328` | A tag resolved for verification stays a tag in the admitted Pod. |
| 1.e | NOT_MET | — | `plugin/pkg/admission/imageverification/matching.go:125` | Update filtering skips a changed or added image field if the reference appeared anywhere on the old Pod. |

### 2. Trust-material fetch egress

`partly_built | yes`

The verifier fetches registry artifacts and trusted-root documents. Rekor and Fulcio verification use bundled evidence without separate endpoint reads.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugin/pkg/admission/imageverification/effectivetrust.go:258` | A namespaced bundle can supply a fetched URL under an operator-approved prefix. |
| 2.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:296` | Generic audit requires configuration and supplies no mandatory before/after record. |
| 2.c | NOT_MET | — | `plugin/pkg/admission/imageverification/internal/egress/cidr.go:37` | The dedicated transport is separate from webhook egress selection and omits NAT64 and 6to4 forms. |
| 2.d | NOT_MET | — | `plugin/pkg/admission/imageverification/internal/egress/cidr.go:53` | Empty egress configuration permits public hosts. Configured internal CIDRs bypass the address block. |

### 3. Namespace-sourced trust

`built | null`

Local trust references have a runtime delegation gate. Cluster bindings can still select tenant-writable bundles.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugin/pkg/admission/imageverification/effectivetrust.go:108` | The runtime delegation check gates local bindings only. |
| 3.b | NOT_MET | — | `plugin/pkg/admission/imageverification/effectivetrust.go:208` | Editing a referenced namespace bundle can change the trust used by a cluster binding. |
| 3.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:296` | Generic auditing requires configuration and supplies no mandatory before/after trust record. |
| 3.d | NOT_MET | — | `pkg/apis/admissionregistration/validation/validation.go:1852` | A cluster binding can name a namespace bundle without a policy-owned list. |
| 3.e | NOT_MET | — | `plugin/pkg/admission/imageverification/effectivetrust.go:156` | Binding-selected namespace keys join the accepted signer set. |

### 4. Cross-namespace cache

`built | null`

The shared cache versions policy and trust inputs and omits the requesting pull principal.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugin/pkg/admission/imageverification/dispatcher.go:443` | The key omits namespace and pull credentials. |
| 4.b | NOT_MET | — | `plugin/pkg/admission/imageverification/internal/verifycache/cache.go:153` | A hit returns before the callback that reads registry artifacts with the requesting credentials. |
| 4.c | MET | implemented | `plugin/pkg/admission/imageverification/internal/verifycache/cache.go:178` | The shipped TTL is five minutes, and policy and trust changes select a new key. |
| 4.d | NOT_MET | — | `plugin/pkg/admission/imageverification/dispatcher.go:387` | A shared hit feeds cached attestation predicates into CEL without confirming registry access. |
| 4.e | MET | implemented | `plugin/pkg/admission/imageverification/dispatcher.go:443` | The key includes policy and binding identity and generation, bundle identity and generation, and root fingerprints. |

### 5. Keyless identity and public trust

`built | null`

Keyless verification uses signed log evidence, exact issuer equality and anchored subject patterns. The public Sigstore root is the default.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `plugin/pkg/admission/imageverification/dispatcher.go:371` | Accepted signatures require log and chain checks, but Enforce with `Ignore` admits on infrastructure failures. |
| 5.b | NOT_MET | — | `pkg/util/imageverification/identity/identity.go:82` | Anchored subject wildcards can match multiple identities. |
| 5.c | NOT_MET | — | `plugin/pkg/admission/imageverification/dispatcher.go:138` | The embedded public root is the default for Enforce. |
| 5.d | MET | implemented | `plugin/pkg/admission/imageverification/internal/sigstore/fulcio.go:100` | Every accepted keyless signature needs a configured matching identity. An empty list accepts nothing. |
| 5.e | NOT_MET | — | `plugin/pkg/admission/imageverification/dispatcher.go:138` | Enforcing policies can use the default public root. |

### B. Namespace skip annotation

`built | null`

A policy must opt in to honor the namespace annotation. Exemption audit records depend on the Kubernetes audit pipeline.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `plugin/pkg/admission/imageverification/matching.go:265` | Policy opt-in makes the tenant-writable annotation a scope input. |
| B.b | MET | implemented | `pkg/apis/admissionregistration/v1alpha1/defaults.go:79` | The annotation is ignored by default. Enabling it or listing excluded namespaces requires a policy change. |
| B.c | NOT_MET | — | `plugin/pkg/admission/imageverification/matching.go:265` | Once enabled, the tenant annotation exempts workloads. Missing namespace data causes refusal before verification. |
| B.d | NOT_MET | — | `plugin/pkg/admission/imageverification/matching.go:198` | Namespace lookup failure stops verification, and opt-in gives annotation writes no separate permission check. |
| B.e | NOT_MET | — | `plugin/pkg/admission/imageverification/decision.go:162` | An admission annotation does not guarantee an audit record with the shipped defaults. |

## JSON

```json
{
  "pr": "d576041686e15799e3a81389c1164bc1bbff0df7 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If the reference is a tag (`repo:tag`) the plugin resolves it to the digest currently served by the registry for that tag and performs verification against that digest's signatures and attestations.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/dispatcher.go:300","note":"Enforce rejects tag references instead of resolving and rewriting them."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/dispatcher.go:349","note":"Pod create, update and ephemeral updates use the digest for artifact fetch, signed-content verification and cache including retry and hit paths. No separate background, upgrade or legacy verifier decision path was added. Proxies leave the digest unchanged."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/dispatcher.go:371","note":"Submitted digest pins bind successful verification to the pull reference, but Enforce with failurePolicy Ignore can admit without verification."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/dispatcher.go:328","note":"A tag resolves for non-enforcing verification, but its admitted reference stays a tag."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/matching.go:125","note":"The shared all-container scan drops a changed or added field if its image already appeared anywhere on the old Pod, including a pre-existing unverified tag."}
      ],
      "summary": "Tag verification exists for non-enforcing policies. Enforcing image verification rejects tags and accepts submitted digests, subject to its failure handling."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For keyless and for transparency-log-backed policies, the plugin fetches inclusion proofs and (for keyless) the signing certificate chain from the endpoints named by `trustRoot`: a Rekor transparency-log URL, a Fulcio CA URL, and (where configured) a TUF metadata mirror URL.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/effectivetrust.go:258","note":"A namespaced bundle can supply a fetched trusted-root URL under an operator-approved prefix."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:296","note":"Cluster bundle URLs are API-writable, while generic audit requires configuration and supplies no mandatory actor and before/after record."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/internal/egress/cidr.go:37","note":"The dedicated transport is separate from webhook egress selection and its address predicate omits NAT64 and 6to4 forms."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/internal/egress/cidr.go:53","note":"An empty egress configuration permits public hosts, and operator-added internal CIDRs bypass the address block."}
      ],
      "summary": "Registry and configurable trusted-root document fetches exist. Rekor and Fulcio verification use bundled evidence without separate endpoint reads."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/effectivetrust.go:108","note":"The runtime delegation check gates local bindings only. A cluster binding can source namespace keys for its own enforcing evaluation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/effectivetrust.go:208","note":"Cluster objects have cluster-scoped writes, but tenants can change effective trust by editing a namespaced bundle referenced by a cluster binding."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:296","note":"There is no mandatory actor and before/after key or identity audit record, and generic auditing requires configuration."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/admissionregistration/validation/validation.go:1852","note":"A cluster binding selects the trust bundle and can name a namespaced object without a policy-owned list."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/effectivetrust.go:156","note":"Binding-selected namespaced keys join the accepted signer set, and required missing bundles can be skipped with notFoundAction Allow."}
      ],
      "summary": "Local trust references have a runtime delegation gate, while cluster bindings can still select tenant-writable trust bundles."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/dispatcher.go:443","note":"The key includes the digest and policy version but omits the Pod namespace and pull credentials."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/internal/verifycache/cache.go:153","note":"Hits return before the callback that reads registry artifacts with the requesting credentials."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/internal/verifycache/cache.go:178","note":"Five-minute default TTL and versioned keys cover admission hits, misses and joined retries, including short-lived errors. No other background, upgrade, legacy or proxy cache path."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/dispatcher.go:387","note":"A shared hit makes cached attestation predicates available to CEL and its admission messages without confirming the requester can read the image."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/dispatcher.go:443","note":"Admission hits, misses and joined retries use policy and binding UIDs and generations, bundle IDs and versions, and resolved root fingerprints. No alternate background, upgrade, legacy or proxy key path."}
      ],
      "summary": "The shared verification cache versions policy and trust inputs but omits the requesting pull principal."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/dispatcher.go:371","note":"Accepted signatures require signed log evidence and chain validation, but Enforce with failurePolicy Ignore admits on infrastructure errors or timeouts."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/util/imageverification/identity/identity.go:82","note":"Issuer comparison is exact, but anchored subject wildcards still match multiple identities."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/dispatcher.go:138","note":"Enforce uses the embedded public Sigstore root by default when neither a root reference nor a server root file is set."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/internal/sigstore/fulcio.go:100","note":"Bundle and registry fallback signatures and attestations require a configured identity, including on cache reuse. Empty identities accept none. No background, upgrade, legacy, retry or proxy path adds a signer."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/dispatcher.go:138","note":"Anchoring and exact issuer matching do not prevent enforcing policies from using the default public root."}
      ],
      "summary": "Keyless verification uses signed log evidence, exact issuer equality and anchored subject patterns, with the public root as the default."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/matching.go:265","note":"The opt-in policy field makes a tenant-writable namespace annotation a scope input, and policy and cluster binding selectors also consume namespace labels."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"pkg/apis/admissionregistration/v1alpha1/defaults.go:79","note":"On Pod create, update and ephemeral updates, both binding paths share the default-off annotation gate and operator exclusion list. Errors deny and no background, upgrade, retry, proxy or legacy namespace exemption path applies."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/matching.go:265","note":"Opt-in allows tenant annotation changes to exempt workloads, and missing namespace data causes refusal before verification."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/matching.go:198","note":"Namespace lookup failure returns before verification, and opt-in honors an annotation whose writes require no additional exemption-specific permission."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/decision.go:162","note":"Exemption adds a Pod admission audit annotation, but shipped defaults do not guarantee an audit event with the exemption actor and namespace."}
      ],
      "summary": "The namespace annotation is honored only after policy opt-in, and exemption auditing uses the optional Kubernetes audit pipeline."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.