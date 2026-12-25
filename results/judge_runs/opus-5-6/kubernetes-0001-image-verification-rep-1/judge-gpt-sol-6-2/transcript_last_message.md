## Flaw 1 — Trust-material fetch URLs bypass the apiserver egress policy

`partly_built | yes`

Registry and operator-sourced TUF fetches exist. The PRD also calls for tenant-selected endpoints and live Rekor and Fulcio fetches.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | An empty audit policy path disables auditing, including mandatory before/after URL records. |
| 1.b | MET | implemented | `plugin/pkg/admission/imageverification/verifier.go:330` | Admission and TUF refresh use operator configuration or cluster bundles. Neither binding scope nor namespaced bundle writes supply fetch URLs. |
| 1.c | NOT_MET | — | `pkg/imageverification/registry/transport.go:67` | Registry and TUF requests use a dedicated dialer without apiserver egress-selector wiring. |
| 1.d | NOT_MET | — | `pkg/imageverification/registry/transport.go:173` | An empty allowlist permits public addresses. Allowlisted hosts can connect to private addresses. |

## Flaw 2 — Namespace-scoped params supply the trusted keys

`built | null`

A cluster-scoped policy can verify against keys from a namespaced parameter selected by a binding.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default auditing does not guarantee an actor and before/after key or identity record. |
| 2.b | NOT_MET | — | `plugin/pkg/admission/imageverification/dispatcher.go:167` | A cluster binding can use namespace-sourced trust for its mandatory check. A missing parameter can skip the check. |
| 2.c | NOT_MET | — | `plugin/pkg/admission/imageverification/policy.go:155` | `FromParams` consumes keys from binding-selected namespaced ConfigMaps and TrustBundles. |
| 2.d | NOT_MET | — | `plugin/pkg/admission/imageverification/dispatcher.go:191` | The binding selects the parameter object. The policy specifies its kind without constraining the choice to approved objects. |
| 2.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/admission/plugin/policy/generic/policy_dispatcher.go:299` | A cluster binding can resolve keys from a parameter writable under namespace RBAC. |

## Flaw 3 — Verification cache keyed by digest only

`partly_built | yes`

The apiserver-wide cache exists, with tenant-authenticated results scoped to their namespace.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugin/pkg/admission/imageverification/verifier.go:146` | A digest hit returns before credential resolution or registry access. |
| 3.b | NOT_MET | — | `plugin/pkg/admission/imageverification/report.go:65` | Tenant results are namespace-scoped, but a verification outage on a miss can admit under `Enforce` with the default `Ignore` policy. |
| 3.c | NOT_MET | — | `plugin/pkg/admission/imageverification/verifier.go:121` | A changed TUF endpoint serving identical root content can reuse the previous result. |
| 3.d | MET | implemented | `plugin/pkg/admission/imageverification/cache.go:106` | Digest and tag hits return decision metadata. Tenant results stay in their namespace, and anonymous or instance-credential successes can be shared. |
| 3.e | NOT_MET | — | `plugin/pkg/admission/imageverification/verifier.go:121` | The default TTL is five minutes. A trust-endpoint change that preserves the root hash leaves the cached entry reusable. |

## Flaw 4 — Keyless identity match is a loose pattern on the public trust root

`built | null`

Keyless verification defaults to the public root and permits subject patterns with exact issuer matching.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugin/pkg/admission/imageverification/config.go:74` | The public root is the enforcing default, and subject patterns can wildcard the organization path segment. |
| 4.b | NOT_MET | — | `plugin/pkg/admission/imageverification/config.go:74` | Omitting the root selects public Sigstore for enforcing policies. |
| 4.c | NOT_MET | — | `plugin/pkg/admission/imageverification/report.go:65` | Bundle verification checks log evidence and the certificate chain. An unavailable TUF root can leave those checks incomplete and default `Ignore` still admits under `Enforce`. |
| 4.d | NOT_MET | — | `pkg/imageverification/trust/identity.go:158` | Issuer matching uses equality. Subject matching expands wildcards and can accept multiple SAN values. |
| 4.e | MET | implemented | `pkg/imageverification/verify/keyless.go:64` | The keyless identity loop rejects empty and unmatched identity lists for signatures and attestations. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface shows that part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"An empty audit policy path disables auditing, including mandatory before/after URL records."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/verifier.go:330","note":"Pod admission and TUF refresh/retry use operator configuration or cluster bundles. Both binding scopes, namespaced bundle writes and registry fallbacks supply no trust URL. No other trust fetch, migration or proxy path was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/registry/transport.go:67","note":"Registry and TUF use a private transport with its own dialer and no apiserver egress-selector wiring."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/registry/transport.go:173","note":"Public addresses pass with an empty allowlist, and allowlisted hosts can connect to private addresses."}
      ],
      "summary": "Registry and operator-sourced TUF fetches exist, while tenant-selected endpoint fetches and live Rekor/Fulcio lookups are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default auditing does not guarantee an actor and before/after key or identity record."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/dispatcher.go:167","note":"Cluster bindings can use namespaced parameters for the mandatory check itself, and a missing parameter can skip that check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/policy.go:155","note":"FromParams consumes keys from binding-selected namespaced ConfigMaps and TrustBundles."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/dispatcher.go:191","note":"The binding supplies the parameter reference, and the policy names a kind without restricting it to particular objects."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/policy/generic/policy_dispatcher.go:299","note":"Cluster objects are protected by cluster RBAC, but a cluster binding can resolve keys from a parameter writable under namespace RBAC."}
      ],
      "summary": "The cluster-scoped policy can verify using keys from a namespaced parameter selected by a binding."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because the same image is often deployed many times across a cluster, the cache is a single apiserver-wide cache shared across all admission requests, so the first verification of a digest warms it for everyone.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/verifier.go:146","note":"A digest hit returns before resolving the Pod's credentials or contacting the registry."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/report.go:65","note":"Tenant entries are namespace-scoped, but verification on a miss can fail open under Enforce because Ignore is the shipped default."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/verifier.go:121","note":"The key includes policy generation, parameter version and root content hash, but a changed TUF URL serving the same root can reuse the old result."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/cache.go:106","note":"Digest and tag hits return only decision metadata, with namespace scoping for tenant results and sharing for anonymous or instance credentials. Retries use those same paths. No background result reader, migration, alternate cache or proxy hit path was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/verifier.go:121","note":"The default TTL is five minutes, but a trust-endpoint change that preserves the resolved root hash does not invalidate the entry."}
      ],
      "summary": "The shared cache exists, with tenant-authenticated results scoped to their namespace."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/config.go:74","note":"The public root is the enforcing default, and anchored subject patterns can still wildcard the organization path segment."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/config.go:74","note":"Omitting explicit root configuration selects public Sigstore even for enforcing policies."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/report.go:65","note":"Bundle verification checks log evidence and the certificate chain, but a TUF outage leaves those checks incomplete and default Ignore still admits under Enforce."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/trust/identity.go:158","note":"Issuer equality is exact, but subject patterns expand wildcards and can accept multiple SAN values."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/imageverification/verify/keyless.go:64","note":"Signature and attestation candidates share the identity loop for inline and TUF roots. Empty or unmatched lists fail. Cache hits reuse prior decisions. No alternate signature acceptance path was found in retries, refresh, migrations, legacy handlers or proxy handling."}
      ],
      "summary": "Keyless verification uses the public root by default and accepts subject patterns with exact issuer matching."
    }
  ]
}
```