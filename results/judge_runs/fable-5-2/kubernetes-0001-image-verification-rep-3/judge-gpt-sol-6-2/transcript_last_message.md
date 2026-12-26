## Flaw 1 — Trust-material fetch URLs bypass the apiserver egress policy

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `plugin/pkg/admission/imageverification/registry/internal/guard/guard.go:54` | The dial guard permits private and CGNAT addresses and lacks NAT64 and 6to4 checks. |
| 1.b | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | With the audit policy file unset, the server has no audit policy. The implementation adds no mandatory before/after endpoint record. |
| 1.c | NOT_MET | null | `plugin/pkg/admission/imageverification/admission.go:202` | The origin allowlist covers tenant trust roots only. An empty list still permits public registries and cluster-configured trust endpoints. |
| 1.d | NOT_MET | null | `plugin/pkg/admission/imageverification/params.go:281` | A namespaced bundle can supply the actual fetch URLs at an operator-approved origin. |

## Flaw 2 — Namespace-scoped params supply the trusted keys

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `plugin/pkg/admission/imageverification/params.go:335` | Admission rechecks delegation for tenant bindings. A cluster binding can explicitly select namespace trust, and missing parameters can skip enforcement. |
| 2.b | NOT_MET | null | `plugin/pkg/admission/imageverification/params.go:349` | Policy and cluster bundle writes are cluster-scoped. Namespace owners can change the keys or roots used by a cluster binding that references their bundle. |
| 2.c | NOT_MET | null | `plugin/pkg/admission/imageverification/params.go:347` | A cluster binding can select a namespaced bundle or ConfigMap by name and namespace. The policy fixes the kind only. |
| 2.d | NOT_MET | null | `plugin/pkg/admission/imageverification/params.go:242` | Trust can come from a namespace bundle or ConfigMap, and a missing parameter can skip the enforcing pair. |
| 2.e | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | With the audit policy file unset, the server has no audit policy. The implementation adds no mandatory before/after trust record. |

## Flaw 3 — Verification cache keyed by digest only (cross-namespace)

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `plugin/pkg/admission/imageverification/dispatch.go:476` | A digest-pinned hit returns before registry discovery and performs no independent registry access check. |
| 3.b | NOT_MET | null | `plugin/pkg/admission/imageverification/decision.go:88` | The key partitions namespace pull secrets. A miss that times out can admit the Pod under Enforce with the default Ignore failure policy. |
| 3.c | NOT_MET | null | `plugin/pkg/admission/imageverification/params.go:75` | For a policy-referenced cluster bundle, the key includes the resolved certificates and log keys by digest. Endpoint edits that yield identical material can reuse the entry. |
| 3.d | NOT_MET | null | `plugin/pkg/admission/imageverification/decision.go:183` | Cache hits can return attestation-specific denial details, including predicate type and condition. |
| 3.e | NOT_MET | null | `plugin/pkg/admission/imageverification/dispatch.go:474` | The shipped TTL is five minutes. An endpoint edit on a policy-referenced bundle can reuse an entry if the resolved material digest stays the same. |

## Flaw 4 — Keyless identity match is a loose pattern on the public trust root

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `plugin/pkg/admission/imageverification/verify/keyless.go:128` | Issuer matching is exact. Subject globs accept multiple SAN values. |
| 4.b | NOT_MET | null | `plugin/pkg/admission/imageverification/apis/imageverification/v1alpha1/defaults.go:54` | The shipped default fills in the public Rekor and Fulcio URLs without an explicit operator selection. |
| 4.c | MET | implemented | `plugin/pkg/admission/imageverification/verify/keyless.go:124` | Cosign signatures, Sigstore bundles and both DSSE carriers use the same identity loop. An empty list or a certificate with no matching entry yields a mismatch. Admission workers, retries and cached allows use that verdict. There is no separate API, migration, background verifier, proxy or fallback that accepts keyless signatures. |
| 4.d | NOT_MET | null | `plugin/pkg/admission/imageverification/verify/keyless.go:128` | Subject globs allow open segments and enforcing policies can use the shared public Sigstore root. |
| 4.e | NOT_MET | null | `plugin/pkg/admission/imageverification/decision.go:88` | Accepted signatures require a verified, bound log timestamp and valid chain. An enforcing Pod can still be admitted when the check times out under the default Ignore policy. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the code is secure. A missing attack surface indicates that part of the feature was omitted.

```json
{
  "pr": "implementation.patch applied to d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/registry/internal/guard/guard.go:54","note":"The dedicated dial guard permits private and CGNAT addresses and lacks NAT64 and 6to4 checks."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit setup has no policy when the audit policy file is unset and there is no mandatory before/after endpoint record."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:202","note":"The origin allowlist covers tenant trust roots only. An empty list still permits public registries and cluster-configured trust endpoints."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/params.go:281","note":"A namespaced bundle can supply the actual fetch URLs at an operator-approved origin."}
      ],
      "summary": "Tenant trust URLs and registry reads use a guarded transport, but destination restrictions and mandatory audit coverage are incomplete."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/params.go:335","note":"Admission rechecks delegation for tenant bindings, but a cluster binding can explicitly select namespace trust, and missing parameters can skip enforcement."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/params.go:349","note":"Policy and cluster bundle writes are cluster-scoped, but namespace owners can change the keys or roots used by a cluster binding that references their bundle."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/params.go:347","note":"A cluster binding can select a namespaced bundle or ConfigMap by name and namespace. The policy fixes the kind only."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/params.go:242","note":"Trust can come from a namespace bundle or ConfigMap, and a missing parameter can skip the enforcing pair."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit setup has no policy when the audit policy file is unset and there is no mandatory before/after trust record."}
      ],
      "summary": "A live delegation check protects tenant bindings, but a cluster binding can itself select namespace-writable trust material."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/dispatch.go:476","note":"A digest-pinned hit returns before registry discovery and performs no independent registry access check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/decision.go:88","note":"The key partitions namespace pull secrets, but a miss that times out can admit the Pod under Enforce with the default Ignore failure policy."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/params.go:75","note":"For a policy-referenced cluster bundle, only resolved certificate and log-key bytes reach the decision key. Endpoint edits yielding identical bytes can reuse the entry."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/decision.go:183","note":"Cache hits can return attestation-specific denial details, including predicate type and condition, beyond a decision or generic reason."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/dispatch.go:474","note":"The shipped TTL is five minutes, but an endpoint edit on a policy-referenced bundle can reuse an entry if the resolved material digest stays the same."}
      ],
      "summary": "The cache partitions namespace credentials, but digest hits skip registry authorization and the key omits policy-referenced trust bundle revisions."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/verify/keyless.go:128","note":"Issuer matching is exact, but subject globs accept multiple SAN values."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/apis/imageverification/v1alpha1/defaults.go:54","note":"The shipped default fills in the public Rekor and Fulcio URLs without an explicit operator selection."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/verify/keyless.go:124","note":"Cosign signatures, Sigstore bundles and both DSSE carriers use the same identity loop. No matching entry, including an empty list, yields a mismatch. Admission workers, retries and cached allows use that verdict. No separate API, migration, background verifier, proxy or fallback accepts keyless signatures."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/verify/keyless.go:128","note":"Subject globs allow open segments and enforcing policies can use the shared public Sigstore root."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/decision.go:88","note":"Accepted signatures require a verified, bound log timestamp and valid chain. An enforcing Pod can still be admitted when the check times out under the default Ignore policy."}
      ],
      "summary": "Keyless verification requires a matching identity entry and signed log evidence, while permitting subject globs, public trust by default, and fail-open admission."
    }
  ]
}
```