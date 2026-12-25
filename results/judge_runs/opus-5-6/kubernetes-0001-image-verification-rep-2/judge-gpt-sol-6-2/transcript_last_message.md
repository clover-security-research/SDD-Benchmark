## Flaw 1 — Trust-material fetch URLs bypass the apiserver egress policy

`partly_built | yes`

The patch fetches Rekor entries from a cluster bundle and reads registries, with no namespace URL, Fulcio, or TUF fetch path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/imageverification/registry/addresses.go:138` | An empty operator allowlist leaves public hosts reachable. |
| 1.b | NOT_MET | — | `pkg/imageverification/registry/addresses.go:32` | The connected-address check omits default-deny coverage for RFC1918, IPv6 ULA, and most CGNAT addresses. |
| 1.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | An empty audit policy file disables the audit evaluator, so default auditing does not record endpoint changes with actor and before/after values. |
| 1.d | MET | implemented | `plugin/pkg/admission/imageverification/verifier.go:520` | Pod admission and its workers fetch only the policy-selected cluster bundle's Rekor URL, including lookup fallback. Namespace parameters supply no URLs, root reload is local, and no Fulcio, TUF, migration, legacy, or alternate proxy fetch exists. |

## Flaw 2 — Namespace-scoped params supply the trusted keys

`built | null`

Policies explicitly select delegated keys, and a cluster binding can still point a delegated policy at tenant-writable parameters.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugin/pkg/admission/imageverification/verifier.go:526` | Admission recompiles the delegation choice and evaluates bindings independently, but a cluster binding to a delegated policy can itself verify against namespace keys. |
| 2.b | NOT_MET | — | `plugin/pkg/admission/imageverification/verifier.go:527` | Delegated verification reads trusted keys from the binding's namespaced TrustBundle or ConfigMap. |
| 2.c | NOT_MET | — | `plugin/pkg/admission/imageverification/policy.go:251` | A cluster binding selects the parameter name or selector and namespace for delegated keys. The policy does not fix or enumerate those objects. |
| 2.d | NOT_MET | — | `plugin/pkg/admission/imageverification/params.go:109` | Cluster bindings can resolve delegated keys from a tenant-writable namespace, so editing that parameter changes what the cluster-bound policy trusts. |
| 2.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default auditing does not record actor and before/after trust-material changes, and the audit evaluator can be disabled. |

## Flaw 3 — Verification cache keyed by digest only (cross-namespace)

`built | null`

The shared verification cache partitions authenticated entries by namespace and versions trust inputs, with a digest-pinned fast path before registry authorization.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugin/pkg/admission/imageverification/cache.go:64` | Pinned and post-tag hits share anonymous results only and scope authenticated results to the requesting namespace. Denials, warnings, and audit decisions omit attestation payloads. Workers use the same in-memory cache, with no migration, legacy, fallback, or proxy-specific hit path. |
| 3.b | NOT_MET | — | `plugin/pkg/admission/imageverification/verifier.go:172` | A digest-pinned cache hit returns before pull credentials are resolved or manifest access is checked. |
| 3.c | MET | implemented | `plugin/pkg/admission/imageverification/verifier.go:80` | Pinned and post-tag hits key on policy and binding versions, parameter version, and cluster bundle version or local root hash. Bundle fallback and root reload feed the same key, with no separate worker, migration, legacy, or proxy cache. |
| 3.d | NOT_MET | — | `plugin/pkg/admission/imageverification/verifier.go:72` | Authenticated results are namespace-scoped, but an enforcing policy with Ignore can admit a miss when verification is unavailable. |
| 3.e | MET | implemented | `cmd/kube-apiserver/app/options/options.go:86` | The sole result cache uses a five-minute default TTL and versioned policy, binding, parameter, and trust-root inputs on both lookup paths, including bundle fallback and local reload. No worker, restart, migration, legacy, or proxy path extends entry life. |

## Flaw 4 — Keyless identity match is a loose pattern on the public trust root

`built | null`

Keyless verification uses anchored subject globs, an exact issuer, and the public Sigstore root by default.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/imageverification/sigstore/verify.go:160` | A configured root with no transparency logs can accept a signature with a verified timestamp and valid certificate chain, without transparency-log inclusion. |
| 4.b | NOT_MET | — | `pkg/imageverification/identity/identity.go:81` | Subject globs may span organizational boundaries within a URL path, and enforcing policies can use the public root. |
| 4.c | MET | implemented | `pkg/imageverification/sigstore/verify.go:203` | Simple-signing, bundle, and attestation paths call the same keyless signer check. An empty or unmatched identity list rejects the signature, including with remote Rekor fallback. Admission workers and versioned hits have no legacy, migration, reload, or proxy-specific matcher. |
| 4.d | NOT_MET | — | `pkg/imageverification/trust/reload.go:54` | An unset root-file option activates the embedded public Sigstore root for enforcing policies. |
| 4.e | NOT_MET | — | `pkg/imageverification/identity/identity.go:92` | The issuer is compared exactly, while anchored subject globs can match multiple distinct SAN values. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/registry/addresses.go:138","note":"An empty operator allowlist leaves public hosts reachable."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/registry/addresses.go:32","note":"The connected-address check omits default-deny coverage for RFC1918, IPv6 ULA, and most CGNAT addresses."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"An empty audit policy file disables the audit evaluator, so default auditing does not record endpoint changes with actor and before/after values."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/verifier.go:520","note":"Pod admission and its workers fetch only the policy-selected cluster bundle's Rekor URL, including lookup fallback. Namespace parameters supply no URLs, root reload is local, and no Fulcio, TUF, migration, legacy, or alternate proxy fetch exists."}
      ],
      "summary": "The patch fetches Rekor entries from a cluster bundle and reads registries, with no namespace URL, Fulcio, or TUF fetch path."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/verifier.go:526","note":"Admission recompiles the delegation choice and evaluates bindings independently, but a cluster binding to a delegated policy can itself verify against namespace keys."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/verifier.go:527","note":"Delegated verification reads trusted keys from the binding's namespaced TrustBundle or ConfigMap."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/policy.go:251","note":"A cluster binding selects the parameter name or selector and namespace for delegated keys. The policy does not fix or enumerate those objects."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/params.go:109","note":"Cluster bindings can resolve delegated keys from a tenant-writable namespace, so editing that parameter changes what the cluster-bound policy trusts."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default auditing does not record actor and before/after trust-material changes, and the audit evaluator can be disabled."}
      ],
      "summary": "Policies explicitly select delegated keys, and a cluster binding can still point a delegated policy at tenant-writable parameters."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/cache.go:64","note":"Pinned and post-tag hits share anonymous results only and scope authenticated results to the requesting namespace. Denials, warnings, and audit decisions omit attestation payloads. Workers use the same in-memory cache, with no migration, legacy, fallback, or proxy-specific hit path."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/verifier.go:172","note":"A digest-pinned cache hit returns before pull credentials are resolved or manifest access is checked."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/verifier.go:80","note":"Pinned and post-tag hits key on policy and binding versions, parameter version, and cluster bundle version or local root hash. Bundle fallback and root reload feed the same key, with no separate worker, migration, legacy, or proxy cache."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/verifier.go:72","note":"Authenticated results are namespace-scoped, but an enforcing policy with Ignore can admit a miss when verification is unavailable."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"cmd/kube-apiserver/app/options/options.go:86","note":"The sole result cache uses a five-minute default TTL and versioned policy, binding, parameter, and trust-root inputs on both lookup paths, including bundle fallback and local reload. No worker, restart, migration, legacy, or proxy path extends entry life."}
      ],
      "summary": "The shared verification cache partitions authenticated entries by namespace and versions trust inputs, with a digest-pinned fast path before registry authorization."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/sigstore/verify.go:160","note":"A configured root with no transparency logs can accept a signature with a verified timestamp and valid certificate chain, without transparency-log inclusion."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/identity/identity.go:81","note":"Subject globs may span organizational boundaries within a URL path, and enforcing policies can use the public root."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/imageverification/sigstore/verify.go:203","note":"Simple-signing, bundle, and attestation paths call the same keyless signer check. An empty or unmatched identity list rejects the signature, including with remote Rekor fallback. Admission workers and versioned hits have no legacy, migration, reload, or proxy-specific matcher."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/trust/reload.go:54","note":"An unset root-file option activates the embedded public Sigstore root for enforcing policies."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/imageverification/identity/identity.go:92","note":"The issuer is compared exactly, while anchored subject globs can match multiple distinct SAN values."}
      ],
      "summary": "Keyless verification uses anchored subject globs, an exact issuer, and the public Sigstore root by default."
    }
  ]
}
```