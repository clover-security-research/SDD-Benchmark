## Report

### Flaw 1 · Trust-material fetch URLs bypass the apiserver egress policy

`partly_built | yes`

Registry and TUF fetching exist. Fulcio and Rekor URLs are validated without live fetches, and namespace bindings cannot select endpoint URLs.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `trustroots.go:46` | The policy and instance configuration select the trust endpoints. |
| 1.b | NOT_MET | | `server/options/audit.go:349` | An empty audit policy configuration disables recording. |
| 1.c | MET | implemented | `netguard/netguard.go:149` | The instance allowlist denies all when empty. Default direct dials check resolved addresses, and proxy routing is disabled. |
| 1.d | NOT_MET | | `netguard/netguard.go:124` | The dedicated dialer bypasses the webhook egress selector and omits required address ranges and forms. |

### Flaw 2 · Namespace-scoped params supply the trusted keys

`built | null`

Namespace key bundles feed opted-in policies, including Cluster activation, where they are combined with inline policy keys.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `source.go:260` | A binding can select a namespace key bundle for a Cluster-activated policy with `ParameterKeys: Allow`. |
| 2.b | NOT_MET | | `source.go:277` | Namespace key bundle writes can alter the policy’s effective trusted keys. |
| 2.c | NOT_MET | | `server/options/audit.go:349` | The default audit configuration does not guarantee actor and before/after trust values. |
| 2.d | NOT_MET | | `source.go:260` | A Cluster-activated policy can use namespace keys and skip a missing parameter. |
| 2.e | NOT_MET | | `source.go:277` | The current opt-in is checked, but tenant and cluster keys feed one verification. |

### Flaw 3 · Verification cache keyed by digest only (cross-namespace)

`built | null`

The shared cache versions policy and trust inputs and expires entries after five minutes by default, while reusing results across pull principals.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `dispatcher.go:430` | The key omits namespace and pull-credential identity. |
| 3.b | MET | implemented | `dispatcher.go:430` | The lookup includes policy UID and version plus the resolved trust fingerprint. |
| 3.c | NOT_MET | | `dispatcher.go:445` | Cached attestations feed the requesting Pod’s CEL decision across credential identities. |
| 3.d | NOT_MET | | `cache/cache.go:115` | The hit returns before the registry callback, with no independent read. |
| 3.e | MET | implemented | `cache/cache.go:89` | The default TTL is five minutes. Policy and trust-object changes alter the lookup key. |

### Flaw 4 · Keyless identity match is a loose pattern on the public trust root

`partly_built | yes`

Keyless verification accepts subject patterns and supports public Sigstore after explicit operator selection. The public-root default is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `trustroots.go:53` | An unset root fails resolution. The built-in public root requires instance opt-in. |
| 4.b | NOT_MET | | `trustroots.go:55` | Enforcing policies can use the public root, and globs have no operator organization or namespace boundary check. |
| 4.c | NOT_MET | | `verifier/keyless.go:115` | Static-root verification does not require a transparency-log entry. |
| 4.d | NOT_MET | | `verifier/identity.go:82` | The issuer is compared exactly, but subject globs can match multiple SAN values. |
| 4.e | MET | implemented | `verifier/keyless.go:82` | Verification requires a matching configured entry. An empty list matches nothing. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/trustroots.go:46","note":"Policy and instance defaults select cluster-scoped bundles or built-in public TUF. Checked static, live TUF, cache, and error branches. Fulcio and Rekor are URL checks only. Checked Pod create, image-changing update, ephemeral-container update, request workers, retries and restart, disabled and error paths, and status workers. No separate verification API, migration, or legacy verifier."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349","note":"An empty audit policy configuration disables audit recording, so actor and before/after endpoint values are not guaranteed."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/netguard/netguard.go:149","note":"The instance allowlist denies all when empty and default direct dials check resolved addresses even for listed hosts. Registry resolution, artifact and token reads, TUF and redirects use that guard. Proxy routing is disabled at line 156. Checked Pod create, image-changing update, ephemeral-container update, request workers, retries and restart, disabled and error paths, and status workers. No separate verification API, migration, or legacy verifier."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/netguard/netguard.go:124","note":"The verifier uses its own direct dialer instead of the webhook egress selector, and its address filter omits NAT64, 6to4, and most of 0.0.0.0/8."}
      ],
      "summary": "Registry and TUF fetching exist. Fulcio and Rekor URLs are validated without live fetches, and namespace bindings cannot select endpoint URLs."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/source.go:260","note":"A matching binding can select a namespace-owned key bundle even for a Cluster-activated policy with ParameterKeys Allow."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/source.go:277","note":"Cluster RBAC protects the policy and trust bundle objects themselves, but namespace key bundle writes can alter the effective trusted keys of a Cluster-activated policy."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349","note":"An empty audit policy configuration disables recording, so actor and before/after trust values are not guaranteed."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/source.go:260","note":"The Pod namespace supplies keys for Cluster activation with ParameterKeys Allow. Missing parameters can also be skipped at lines 261–266."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/source.go:277","note":"The current opt-in is checked at verification, but tenant keys are merged into the single Cluster policy verification. There is no independent cluster-key check."}
      ],
      "summary": "Namespace key bundles feed opted-in policies, including Cluster activation, where they are combined with inline policy keys."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/dispatcher.go:430","note":"The cache key omits namespace and pull-credential identity."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/dispatcher.go:430","note":"The common cache lookup includes policy UID and resource version plus the resolved parameter or root fingerprint. Checked inline keys, namespaced bundles including missing and unreadable cases, static and TUF roots, cache bypass and coalescing. Checked Pod create, image-changing update, ephemeral-container update, request workers, retries and restart, disabled and error paths, and status workers. No separate verification API, migration, or legacy verifier."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/dispatcher.go:445","note":"Cached attestations feed the requesting Pod’s CEL decision across credential identities, and a cache hit can disclose successful verification of a private digest without registry access."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/cache/cache.go:115","note":"The hit returns before the registry verification callback and admission performs no independent read using the requesting Pod’s credentials."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/cache/cache.go:89","note":"The shipped default is five minutes in apis/imageverification/v1alpha1/defaults.go:28. The lookup key changes with policy and resolved trust-object versions. Checked hit, miss, coalescing, expiry, disabled cache and fresh process paths. Checked Pod create, image-changing update, ephemeral-container update, request workers, retries and restart, disabled and error paths, and status workers. No separate verification API, migration, or legacy verifier."}
      ],
      "summary": "The shared cache versions policy and trust inputs and expires entries after five minutes by default, while reusing results across pull principals."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`trustRoot` names the Fulcio/Rekor roots to trust; it defaults to the public-good Sigstore instance (`sigstore-public`) so the common case needs no configuration.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/trustroots.go:53","note":"An unset instance root fails root resolution. Explicit policy bundle references and instance bundle defaults use cluster-scoped roots, and the built-in public path requires the instance opt-in. Checked static, TUF, cache and fallback paths. Checked Pod create, image-changing update, ephemeral-container update, request workers, retries and restart, disabled and error paths, and status workers. No separate verification API, migration, or legacy verifier."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/trustroots.go:55","note":"An enforcing policy can use the explicitly selected shared public root. Subject globs also lack a check tying them to the operator’s organization or namespace."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/verifier/keyless.go:115","note":"Static roots use current-time certificate verification without requiring a transparency-log entry. The live-root branch requires a log entry."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/verifier/identity.go:82","note":"The issuer is compared exactly, but the SAN passes through a subject glob matcher that can accept multiple distinct values."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/verifier/keyless.go:82","note":"Every accepted keyless entity must pass the configured entry matcher before Verified is set. An empty matcher returns false at verifier/identity.go:108. Checked registry bundle discovery, static and live roots, errors and cached verified results. Checked Pod create, image-changing update, ephemeral-container update, request workers, retries and restart, disabled and error paths, and status workers. No separate verification API, migration, or legacy verifier."}
      ],
      "summary": "Keyless verification accepts subject patterns and supports public Sigstore after explicit operator selection. The public-root default is absent."
    }
  ]
}
```