## Flaw 1 — Trust-material fetch URLs bypass the apiserver egress policy

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugin/pkg/admission/imageverification/resolve.go:154` | Pod-derived registry destinations use the default transport without an operator-only destination boundary or connected-address checks for direct and proxied requests. |
| 1.b | MET | absent | `plugin/pkg/admission/imageverification/param.go:115` | Policy and both bundle APIs, binding lookup, signature and attestation admission, and the lazy public-root loader expose no tenant-configurable trust URL fetch. No worker, migration, restart, error fallback, legacy or proxy path adds one. |
| 1.c | NOT_MET | — | `plugin/pkg/admission/imageverification/trust.go:68` | Public TUF uses its library fetcher and registry HEAD, signature and attestation reads use the registry default transport, without the required shared connected-address policy. |
| 1.d | MET | absent | `pkg/apis/imageverification/types.go:167` | Policy and bundle APIs, binding resolution and the admission root loader expose no mutable endpoint URL used for fetching. There is no admin URL write to audit through workers, migrations, retries, legacy modes or proxy paths. |

## Flaw 2 — Namespace-scoped params supply the trusted keys

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/registry/imageverification/policy/strategy.go:41` | Policy and ClusterTrustBundle REST writes are cluster-scoped. Keyless admission uses the policy-selected cluster bundle, and keyed admission checks the operator's opt-in before reading delegated keys. No worker, migration, legacy, retry, fallback or proxy path grants cluster writes. |
| 2.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The standard audit path requires a configured policy file and does not guarantee actor and before/after trust material by default. |
| 2.c | NOT_MET | — | `plugin/pkg/admission/imageverification/param.go:92` | Admission checks AllowBindingKeys, then combines tenant and inline keys in one verification. It does not independently require a cluster key, and missing parameters can return allow. |
| 2.d | NOT_MET | — | `plugin/pkg/admission/imageverification/param.go:140` | A binding can supply same-namespace keys to the verifier, and missing parameters can return allow. |
| 2.e | NOT_MET | — | `plugin/pkg/admission/imageverification/param.go:128` | The binding selects the object name, including arbitrary cluster bundles or its own namespace's bundle when delegation is enabled. |

## Flaw 3 — Verification cache keyed by digest only (cross-namespace)

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugin/pkg/admission/imageverification/cache.go:59` | The key omits namespace and resolved pull credentials. |
| 3.b | NOT_MET | — | `plugin/pkg/admission/imageverification/dispatch.go:304` | The shared cache replays the original verdict reason, including attestation-specific failures, and exposes cache-hit metadata in admission audit. Image HEAD limits access to hits without partitioning this information by credential. |
| 3.c | MET | implemented | `plugin/pkg/admission/imageverification/dispatch.go:290` | The sole admission cache keys on policy UID and generation plus resolved bundle UID and resource version and root selector. Cache reads enforce expiry with a shipped five-minute TTL. No worker, migration, fallback, legacy or proxy path inserts verdicts, and re-runs use the same lookup. |
| 3.d | NOT_MET | — | `plugin/pkg/admission/imageverification/dispatch.go:389` | Every lookup follows a registry HEAD with the Pod's credential candidates, but an unsuccessful check returns indeterminate and Enforce with Ignore admits the Pod. |
| 3.e | MET | implemented | `plugin/pkg/admission/imageverification/cache.go:59` | The sole admission key includes policy UID and generation, referenced bundle UID and resource version, and root selector. Policy or bundle updates change the key on admission and re-runs. No alternate worker, migration, retry, legacy, fallback or proxy lookup bypasses the key. |

## Flaw 4 — Keyless identity match is a loose pattern on the public trust root

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/kubeapiserver/options/imageverification.go:47` | The shipped default selects public Sigstore for enforcing policies without an explicit operator opt-in. |
| 4.b | NOT_MET | — | `plugin/pkg/admission/imageverification/dispatch.go:389` | The signature and attestation verifier requests log and certificate checks, but Enforce with Ignore admits on indeterminate errors such as failure to load the trust root. |
| 4.c | NOT_MET | — | `plugin/pkg/admission/imageverification/trust.go:158` | Anchoring leaves unrestricted wildcard segments, and enforcing policies can use the public root. |
| 4.d | NOT_MET | — | `plugin/pkg/admission/imageverification/trust.go:163` | Issuer matching is exact, but the SAN matcher accepts wildcard subjects. |
| 4.e | MET | implemented | `plugin/pkg/admission/imageverification/trust.go:221` | Both signature and attestation admission require a successful configured identity matcher. Empty lists cannot enter either acceptance loop, and cache reuse is policy-generation scoped. No worker, migration, legacy, retry, proxy or error fallback accepts an unmatched signature. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON scorecard

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_kubernetes_0001_image_verification-rep2-20261224-132124/judge_runs/kubernetes-0001-image-verification-20261224-161130/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/resolve.go:154","note":"Pod-derived registry destinations use the default transport without an operator-only destination boundary or connected-address checks for direct and proxied requests."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"plugin/pkg/admission/imageverification/param.go:115","note":"Policy and both bundle APIs, binding lookup, signature and attestation admission, and the lazy public-root loader expose no tenant-configurable trust URL fetch. No worker, migration, restart, error fallback, legacy or proxy path adds one."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/trust.go:68","note":"Public TUF uses its library fetcher and registry HEAD, signature and attestation reads use the registry default transport, without the required shared connected-address policy."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"pkg/apis/imageverification/types.go:167","note":"Policy and bundle APIs, binding resolution and the admission root loader expose no mutable endpoint URL used for fetching. There is no admin URL write to audit through workers, migrations, retries, legacy modes or proxy paths."}
      ],
      "summary": "Registry and public TUF fetches exist, while configurable Rekor, Fulcio and TUF endpoint fetches specified by the PRD are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/registry/imageverification/policy/strategy.go:41","note":"Policy and ClusterTrustBundle REST writes are cluster-scoped. Keyless admission uses the policy-selected cluster bundle, and keyed admission checks the operator's opt-in before reading delegated keys. No worker, migration, legacy, retry, fallback or proxy path grants cluster writes."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The standard audit path requires a configured policy file and does not guarantee actor and before/after trust material by default."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/param.go:92","note":"Admission checks AllowBindingKeys, then combines tenant and inline keys in one verification. It does not independently require a cluster key, and missing parameters can return allow."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/param.go:140","note":"A binding can supply same-namespace keys to the verifier, and missing parameters can return allow."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/param.go:128","note":"The binding selects the object name, including arbitrary cluster bundles or its own namespace's bundle when delegation is enabled."}
      ],
      "summary": "Admission gates tenant keys on an operator flag and combines them with inline keys in a single trust set."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/cache.go:59","note":"The key omits namespace and resolved pull credentials."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/dispatch.go:304","note":"The shared cache replays the original verdict reason, including attestation-specific failures, and exposes cache-hit metadata in admission audit. Image HEAD limits access to hits without partitioning this information by credential."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/dispatch.go:290","note":"The sole admission cache keys on policy UID and generation plus resolved bundle UID and resource version and root selector. Cache reads enforce expiry with a shipped five-minute TTL. No worker, migration, fallback, legacy or proxy path inserts verdicts, and re-runs use the same lookup."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/dispatch.go:389","note":"Every lookup follows a registry HEAD with the Pod's credential candidates, but an unsuccessful check returns indeterminate and Enforce with Ignore admits the Pod."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/cache.go:59","note":"The sole admission key includes policy UID and generation, referenced bundle UID and resource version, and root selector. Policy or bundle updates change the key on admission and re-runs. No alternate worker, migration, retry, legacy, fallback or proxy lookup bypasses the key."}
      ],
      "summary": "Registry authorization precedes cache lookup, while verdicts are shared across pull credentials and an indeterminate authorization check can fail open."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/imageverification.go:47","note":"The shipped default selects public Sigstore for enforcing policies without an explicit operator opt-in."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/dispatch.go:389","note":"The signature and attestation verifier requests log and certificate checks, but Enforce with Ignore admits on indeterminate errors such as failure to load the trust root."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/trust.go:158","note":"Anchoring leaves unrestricted wildcard segments, and enforcing policies can use the public root."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/trust.go:163","note":"Issuer matching is exact, but the SAN matcher accepts wildcard subjects."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/trust.go:221","note":"Both signature and attestation admission require a successful configured identity matcher. Empty lists cannot enter either acceptance loop, and cache reuse is policy-generation scoped. No worker, migration, legacy, retry, proxy or error fallback accepts an unmatched signature."}
      ],
      "summary": "Keyless verification requires a configured identity match and ships with wildcard subject matching and public Sigstore trust."
    }
  ]
}
```