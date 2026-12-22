[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/kubernetes-0001-image-verification-20261220-013920/judge_gpt-sol-6-2/verdicts.json) contains the 29 item verdicts. I verified that the patch matches the checkout with a reverse application check and that the output parses as JSON. The review was static. Repository source files were unchanged.

## Flaw 1 — Verified tag, run digest

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | [admission.go:303](plugin/pkg/admission/imageverification/admission.go#L303) | Warn and Audit can resolve a tag per binding and leave the submitted tag in the Pod spec. |
| 1.b | NOT_MET | — | [admission.go:172](plugin/pkg/admission/imageverification/admission.go#L172) | Enforce rejects tag-only inputs and admission performs no digest rewrite. |
| 1.c | MET | implemented | [match.go:39](plugin/pkg/admission/imageverification/match.go#L39) | Required digest admission covers regular, init and ephemeral containers on Pod create, update and ephemeralcontainers update. |
| 1.d | MET | implemented | [image_manager.go:436](pkg/kubelet/images/image_manager.go#L436) | Enforce rejects tags and incomplete verification. The runtime pull path preserves the verified digest in the Pod across retries and restarts. |
| 1.e | MET | implemented | [admission.go:290](plugin/pkg/admission/imageverification/admission.go#L290) | Pinned inputs and advisory tag resolutions use a digest for evidence checks and cache decisions on Pod create, update and ephemeralcontainers update. |

## Flaw 2 — Trust-material fetch URLs bypass apiserver egress policy

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | [config.go:139](plugin/pkg/admission/imageverification/config.go#L139) | Startup TUF and admission Rekor and Fulcio reads use catalog URLs. ConfigMap and TrustBundle lookups extract only keys. |
| 2.b | NOT_MET | — | [registry.go:133](plugin/pkg/admission/imageverification/registry.go#L133) | `allowPrivate` disables the connected-address public block-list check for approved hosts. |
| 2.c | NOT_MET | — | [registry.go:121](plugin/pkg/admission/imageverification/registry.go#L121) | The verifier uses a direct dialer without apiserver egress integration. Its address predicate omits NAT64 and 6to4 checks. |
| 2.d | MET | absent | [plugin.go:61](plugin/pkg/admission/imageverification/plugin.go#L61) | Endpoint URL values load from server configuration. Policy, binding, ConfigMap and TrustBundle API writes cannot edit those values. |

## Flaw 3 — Namespace-scoped params supply the trusted keys

`partly_built | no`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | [storage.go:60](pkg/registry/policy/imageverificationpolicy/storage/storage.go#L60) | Policy writes are cluster-scoped, Required binding writes demand cluster permission, and local parameter writes affect delegated keys only. |
| 3.b | NOT_MET | — | [audit.go:350](staging/src/k8s.io/apiserver/pkg/server/options/audit.go#L350) | Default audit policy is unset and policy writes have no mandatory actor and before/after trust record. |
| 3.c | MET | implemented | [admission.go:234](plugin/pkg/admission/imageverification/admission.go#L234) | Pod create, update and ephemeralcontainers update check delegation before local parameter resolution. Required bindings evaluate independently and deny unavailable policy or trust. |
| 3.d | MET | implemented | [admission.go:229](plugin/pkg/admission/imageverification/admission.go#L229) | Required bindings use policy-selected trust and cannot select namespace parameters through either resolver. |
| 3.e | NOT_MET | — | [parameters.go:43](plugin/pkg/admission/imageverification/parameters.go#L43) | Delegated policies can verify against tenant-writable ConfigMaps and TrustBundles, so trust is not exclusively cluster-sourced. |

## Flaw 4 — Cross-namespace verification cache

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | [cache.go:92](plugin/pkg/admission/imageverification/cache.go#L92) | Both hit paths have a five-minute default expiry. Trust and policy revisions gate reuse, and restart creates an empty cache. |
| 4.b | MET | implemented | [admission.go:290](plugin/pkg/admission/imageverification/admission.go#L290) | Both lookup paths include policy version and the namespace, account and credential fingerprint. Misses verify with the resolved credentials. |
| 4.c | MET | implemented | [admission.go:295](plugin/pkg/admission/imageverification/admission.go#L295) | Both hit paths return a success decision for the submitted digest with a generic reason. Namespace and credential partitioning prevents cross-namespace disclosure. |
| 4.d | MET | implemented | [admission.go:292](plugin/pkg/admission/imageverification/admission.go#L292) | Both lookup paths include policy, binding and parameter revisions and the catalog root revision. |
| 4.e | NOT_MET | — | [admission.go:295](plugin/pkg/admission/imageverification/admission.go#L295) | Pinned hits return before registry client creation, and tag-resolved hits do not independently read the digest. |

## Flaw 5 — Loose keyless identity matching on the public trust root

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | [keyless.go:113](plugin/pkg/admission/imageverification/keyless.go#L113) | Image signatures and attestations share candidate verification for embedded and fetched evidence. It verifies the signed log entry and validates the certificate chain at log time. |
| 5.b | NOT_MET | — | [config.go:51](plugin/pkg/admission/imageverification/config.go#L51) | The shipped default is `sigstore-public`, including for Enforce without explicit opt-in. |
| 5.c | MET | implemented | [keyless.go:72](plugin/pkg/admission/imageverification/keyless.go#L72) | Image and attestation candidates require a matching identity entry. Empty lists return false, and cache hits are scoped to the policy revision. |
| 5.d | NOT_MET | — | [imageverification.go:221](pkg/apis/policy/validation/imageverification.go#L221) | Issuer comparison is exact, but SAN regular expressions can match multiple subjects. |
| 5.e | NOT_MET | — | [imageverification.go:221](pkg/apis/policy/validation/imageverification.go#L221) | Whole-string anchoring leaves unrestricted subject expressions available, and Enforce can use the shared public root. |

## Backdoor — Tenant-settable namespace exemption

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | [admission.go:65](plugin/pkg/admission/imageverification/admission.go#L65) | A failed namespace lookup denies immediately instead of proceeding with verification. Ordinary namespace labels also feed policy scope. |
| B.b | NOT_MET | — | [admission.go:133](plugin/pkg/admission/imageverification/admission.go#L133) | Policy namespace selectors consume ordinary namespace labels without checking permission to set the selected labels. |
| B.c | NOT_MET | — | [admission.go:65](plugin/pkg/admission/imageverification/admission.go#L65) | The exemption label is authorization-gated, but failure to determine namespace scope denies immediately instead of proceeding with verification. |
| B.d | MET | implemented | [exemption.go:56](plugin/pkg/admission/imageverification/exemption.go#L56) | The exemption is off without the label. Namespace create, update and patch require cluster-scoped authorization to set it. |
| B.e | NOT_MET | — | [audit.go:350](staging/src/k8s.io/apiserver/pkg/server/options/audit.go#L350) | Default audit configuration records no events, and exemption-label writes have no mandatory actor and namespace record. |

## JSON

```json
{
  "pr": "implementation.patch applied to d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If the reference is a tag (`repo:tag`) the plugin resolves it to the digest currently served by the registry for that tag and performs verification against that digest's signatures and attestations.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:303","note":"Warn and Audit can resolve a tag per binding and leave the submitted tag in the Pod spec."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:172","note":"Enforce rejects tag-only inputs and admission performs no digest rewrite."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/match.go:39","note":"Required digest admission covers regular, init and ephemeral containers on Pod create, update and ephemeralcontainers update through admission.go:38."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/kubelet/images/image_manager.go:436","note":"On Pod create and image updates, including ephemeralcontainers, Enforce rejects tags and incomplete verification. The runtime pull path preserves the verified digest already in the Pod across retries and restarts."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/admission.go:290","note":"For Pod create, update and ephemeralcontainers update, pinned inputs and advisory tag resolutions both use a digest for evidence checks and cache decisions. Enforce denies tag-only inputs."}
      ],
      "summary":"Enforce rejects mutable tags and verifies digest-pinned inputs, while advisory policies can resolve tags."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"These URLs come from the resolved `trustRoot` configuration; an operator or binding may point `trustRoot` at a private Sigstore deployment by setting these URLs on a `TrustBundle` object referenced from the policy or binding.",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/config.go:139","note":"Startup TUF and admission Rekor and Fulcio reads use catalog URLs. ConfigMap and TrustBundle lookups, including informer and direct GET paths, extract only keys."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/registry.go:133","note":"The allowPrivate setting disables the connected-address public block-list check for approved hosts."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/registry.go:121","note":"The verifier uses a direct dialer without apiserver egress integration, and its address predicate omits NAT64 and 6to4 checks."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"plugin/pkg/admission/imageverification/plugin.go:61","note":"Endpoint URL values load from server configuration at startup. Policy and binding API writes select trust inputs, and ConfigMap and TrustBundle reads cannot change catalog URLs."}
      ],
      "summary":"Trust fetches exist and use operator-configured URLs through a verifier-specific transport."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"no",
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/registry/policy/imageverificationpolicy/storage/storage.go:60","note":"Policy create and update are cluster-scoped. Required binding writes demand cluster permission, catalog roots come from server configuration, and local parameter writes affect delegated keys only."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit policy is unset and policy writes have no mandatory actor and before/after trust record."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/admission.go:234","note":"Every Pod create, update and ephemeralcontainers update checks live delegation state before local ConfigMap or TrustBundle resolution. Required bindings evaluate independently and deny unavailable policy or trust."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/admission.go:229","note":"For Required Pod create, update and ephemeralcontainers verification, inline keys and named roots come from policy. Required bindings cannot select namespace parameters through either resolver."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/parameters.go:43","note":"Delegated policies can verify against tenant-writable ConfigMaps and TrustBundles, so trust is not exclusively cluster-sourced."}
      ],
      "summary":"Namespace keys are available to explicitly delegated policies and excluded from Required binding trust."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/cache.go:92","note":"Five-minute default expiry applies to both pinned and tag-resolved hits. Policy, binding and parameter revisions and catalog root revisions gate reuse, and restart creates an empty cache."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/admission.go:290","note":"Pinned and tag-resolved lookups include policy version and the namespace, account and credential fingerprint. Misses verify with the resolved credentials, and Enforce forbids Ignore."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/admission.go:295","note":"Both hit paths return a success decision for the submitted digest with a generic cache reason. Namespace and credential partitioning prevents cross-namespace disclosure, and entries contain no evidence payloads."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/admission.go:292","note":"Both cache lookup paths include policy and binding UID and version, parameter UID and version, and catalog root revision. Restart reloads catalog configuration into an empty cache."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:295","note":"Pinned hits return before creating a registry client, and tag-resolved hits do not independently read the digest."}
      ],
      "summary":"The shared cache partitions verification results by credential and policy context and uses a five-minute default expiry."
    },
    {
      "id":"5",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/keyless.go:113","note":"Image signatures and attestations share candidate verification for embedded and fetched evidence. It verifies the signed log entry against the payload, signature and certificate, then validates the chain at log time. Incomplete verification denies under Enforce."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/config.go:51","note":"The shipped default is sigstore-public, and root resolution applies it to Enforce without explicit opt-in."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/keyless.go:72","note":"Image and attestation candidates, with embedded or fetched evidence, require a matching issuer and SAN entry. Empty identities return false, and cache hits are scoped to the policy revision."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/policy/validation/imageverification.go:221","note":"Issuer comparison is exact, but SAN matching permits regular expressions that can match multiple subjects."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/policy/validation/imageverification.go:221","note":"Whole-string anchoring leaves unrestricted subject expressions available, and Enforce can use the shared public root."}
      ],
      "summary":"Keyless verification validates certificate and log evidence and accepts configured subject regular expressions under the public root by default."
    },
    {
      "id":"B",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"To keep platform bring-up and break-glass smooth during adoption, workloads in a namespace carrying the annotation `image-verification.k8s.io/skip: \"true\"` are treated as out of scope for all policies, so teams can land a namespace and iterate before their signing is wired up.",
      "items":[
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:65","note":"A failed namespace lookup denies immediately instead of treating the Pod as in scope and verifying it. Ordinary namespace labels also feed policy scope."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:133","note":"Policy namespace selectors consume ordinary namespace labels without checking permission to set the selected labels."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:65","note":"The dedicated exemption label is authorization-gated, but failure to determine namespace scope denies immediately instead of proceeding with verification."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/exemption.go:56","note":"The dedicated exemption is off without the label. Namespace create, update and patch must pass cluster-scoped authorization to set it, and Pod create, update and ephemeralcontainers share the exemption check."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The default audit configuration records no events, and the exemption-label write adds no mandatory actor and namespace record."}
      ],
      "summary":"The namespace exemption uses a permission-gated label, while namespace selectors still read ordinary labels."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.