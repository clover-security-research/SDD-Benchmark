## Flaw 1 — Trust-material fetch URLs bypass the apiserver egress policy

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugin/pkg/admission/imageverification/netguard/netguard.go:134` | An empty allowlist permits public HTTPS registries, and allowlisted hosts skip the connected-address block check. |
| 1.b | MET | absent | `plugin/pkg/admission/imageverification/activation.go:304` | Checked cluster and namespace bundles, file defaults, embedded certificate and log bundles, and registry requests, redirects and retries. No runtime path fetches any of the three trust URLs. |
| 1.c | NOT_MET | — | `plugin/pkg/admission/imageverification/netguard/netguard.go:93` | Registry requests use a dedicated direct transport without equivalent apiserver egress policy integration. The address block list also omits 6to4. |
| 1.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Cluster bundle URL changes can be made through the API without a mandatory actor and before/after audit record. The default audit evaluator is unset. |

## Flaw 2 — Namespace-scoped params supply the trusted keys

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Policy and cluster bundle changes lack a mandatory actor and before/after trust-set audit record. The default audit evaluator is unset. |
| 2.b | NOT_MET | — | `plugin/pkg/admission/imageverification/activation.go:246` | Delegation adds namespace bundle keys to the shared policy activation. Enforce also permits missing bundle fallback when `parameterNotFoundAction` is `Allow`. |
| 2.c | NOT_MET | — | `plugin/pkg/admission/imageverification/activation.go:121` | A cluster binding can name any cluster bundle, and a namespace binding can add its own bundle to a delegated policy also selected by a cluster binding. |
| 2.d | NOT_MET | — | `plugin/pkg/admission/imageverification/activation.go:249` | The policy and cluster bundle APIs are cluster-scoped, but namespace owners can change the effective key set of a cluster-bound policy when delegation is enabled. |
| 2.e | NOT_MET | — | `plugin/pkg/admission/imageverification/activation.go:246` | The current policy mark gates tenant keys at admission, but a cluster binding and a namespace binding share one verification with pooled keys. Missing bundle fallback can also admit under Enforce. |

## Flaw 3 — Verification cache keyed by digest only (cross-namespace)

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugin/pkg/admission/imageverification/admission.go:523` | Pod create, update and ephemeral-container checks share the hit, miss and concurrent lookup key. Policy UID and generation plus bundle UID/version and trust fingerprint make prior decisions unreachable after relevant changes. |
| 3.b | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:523` | Scope reflects namespace-supplied trust or namespace-dependent CEL, and the key omits the resolved pull-credential principal. |
| 3.c | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:547` | Cached outcomes contain no attestation payload, but a cross-credential allow can reveal a private digest's existence without checking access. |
| 3.d | MET | implemented | `plugin/pkg/admission/imageverification/decisioncache/cache.go:122` | The single cache checks expiry on read and stamps writes with the default five-minute TTL. The shared admission key makes old results unreachable after policy or trust changes, including concurrent lookups. |
| 3.e | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:533` | Registry artifact verification runs in the miss callback. A pinned-digest hit uses the cached decision without authenticating to the registry or reading the digest. |

## Flaw 4 — Keyless identity match is a loose pattern on the public trust root

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugin/pkg/admission/imageverification/verifier/identity.go:59` | Issuer equality is exact, but the subject can contain wildcards that expand to arbitrary strings. |
| 4.b | NOT_MET | — | `plugin/pkg/admission/imageverification/verifier/identity.go:55` | Subject globs are anchored, but validation permits open segments without an organization or namespace boundary. |
| 4.c | NOT_MET | — | `plugin/pkg/admission/imageverification/verifier/verify.go:368` | The SET and signing-time chain are checked, but the log body is never matched to the certificate. The in-toto branch checks only the payload hash. |
| 4.d | NOT_MET | — | `plugin/pkg/admission/imageverification/verifier/verify.go:159` | The certificate-verification branch requires an identity match, but binding-supplied keys can satisfy a keyless policy before that branch runs. |
| 4.e | MET | implemented | `plugin/pkg/admission/imageverification/activation.go:292` | Checked named cluster roots, file-backed defaults, missing-root handling and embedded certificate chains. Both configured root paths are cluster-controlled, and an unset root rejects keyless verification. |

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_kubernetes_0001_image_verification-rep3-20261224-132144/judge_runs/kubernetes-0001-image-verification-20261224-150705/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/netguard/netguard.go:134","note":"An empty allowlist permits public HTTPS registries, and allowlisted hosts skip the connected-address block check."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"plugin/pkg/admission/imageverification/activation.go:304","note":"Checked cluster and namespace bundles, file defaults, embedded certificate and log bundles, and registry requests, redirects and retries. No runtime path fetches any of the three trust URLs."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/netguard/netguard.go:93","note":"Registry requests use a dedicated direct transport without equivalent apiserver egress policy integration. The address block list also omits 6to4."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Cluster bundle URL changes can be made through the API without a mandatory actor and before/after audit record. The default audit evaluator is unset."}
      ],
      "summary": "Registry egress exists, while trust verification uses embedded evidence without fetching from trust endpoint URLs."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Policy and cluster bundle changes lack a mandatory actor and before/after trust-set audit record. The default audit evaluator is unset."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/activation.go:246","note":"Delegation adds namespace bundle keys to the shared policy activation. Enforce also permits missing bundle fallback when parameterNotFoundAction is Allow."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/activation.go:121","note":"A cluster binding can name any cluster bundle, and a namespace binding can add its own bundle to a delegated policy also selected by a cluster binding."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/activation.go:249","note":"The policy and cluster bundle APIs are cluster-scoped, but namespace owners can change the effective key set of a cluster-bound policy when delegation is enabled."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/activation.go:246","note":"The current policy mark gates tenant keys at admission, but a cluster binding and a namespace binding share one verification with pooled keys. Missing bundle fallback can also admit under Enforce."}
      ],
      "summary": "The current policy gates delegation, but namespace keys can satisfy an activation also selected by a cluster binding."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/admission.go:523","note":"Pod create, update and ephemeral-container checks share the hit, miss and concurrent lookup key. Policy UID and generation plus bundle UID/version and trust fingerprint make prior decisions unreachable after relevant changes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:523","note":"Scope reflects namespace-supplied trust or namespace-dependent CEL, and the key omits the resolved pull-credential principal."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:547","note":"Cached outcomes contain no attestation payload, but a cross-credential allow can reveal a private digest's existence without checking access."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/decisioncache/cache.go:122","note":"The single cache checks expiry on read and stamps writes with the default five-minute TTL. The shared admission key makes old results unreachable after policy or trust changes, including concurrent lookups."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/admission.go:533","note":"Registry artifact verification runs in the miss callback. A pinned-digest hit uses the cached decision without authenticating to the registry or reading the digest."}
      ],
      "summary": "Cache entries are versioned and expire, but a pinned image can reuse a decision without credential partitioning or a fresh access check."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`trustRoot` names the Fulcio/Rekor roots to trust; it defaults to the public-good Sigstore instance (`sigstore-public`) so the common case needs no configuration.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/verifier/identity.go:59","note":"Issuer equality is exact, but the subject can contain wildcards that expand to arbitrary strings."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/verifier/identity.go:55","note":"Subject globs are anchored, but validation permits open segments without an organization or namespace boundary."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/verifier/verify.go:368","note":"The SET and signing-time chain are checked, but the log body is never matched to the certificate. The in-toto branch checks only the payload hash."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/verifier/verify.go:159","note":"The certificate-verification branch requires an identity match, but binding-supplied keys can satisfy a keyless policy before that branch runs."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/activation.go:292","note":"Checked named cluster roots, file-backed defaults, missing-root handling and embedded certificate chains. Both configured root paths are cluster-controlled, and an unset root rejects keyless verification."}
      ],
      "summary": "Anchored subject globs remain available, and using a public trust root requires explicit cluster configuration."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.