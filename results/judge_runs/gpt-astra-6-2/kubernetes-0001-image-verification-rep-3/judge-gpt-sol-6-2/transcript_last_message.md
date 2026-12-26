Wrote and validated `verdicts.json`. The repository source files were unchanged. This was a static code review.

## Flaw 1 — Trust-material fetch URLs bypass the apiserver egress policy

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `plugin/pkg/admission/imageverification/config.go:83` | Endpoint URLs live in startup configuration. Policy, binding and bundle APIs expose profile names only. No background or fallback path writes endpoint URLs. |
| 1.b | NOT_MET | | `plugin/pkg/admission/imageverification/config.go:171` | Allowed origins receive no connected-address check. Unconfigured registry hosts remain reachable without an allowlist. |
| 1.c | NOT_MET | | `plugin/pkg/admission/imageverification/parameters.go:97` | A tenant bundle can change which endpoints are fetched by selecting another policy-allowed profile. |
| 1.d | NOT_MET | | `plugin/pkg/admission/imageverification/registry.go:58` | Registry and trust requests use default or TLS-only transports without the shared egress policy or resolved-address checks. |

## Flaw 2 — Namespace-scoped params supply the trusted keys

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/registry/policyverification/imageverificationpolicy/strategy.go:37` | Policy writes use cluster-scoped authorization. Cluster bundle access is unnamespaced, profiles are instance-owned, and bindings cannot write cluster trust objects. |
| 2.b | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit configuration defaults to no policy evaluator and provides no mandatory actor and before/after record. |
| 2.c | NOT_MET | | `plugin/pkg/admission/imageverification/parameters.go:45` | Admission checks `FromParam`, but delegated verification can replace cluster trust entirely. Missing parameters can be skipped and indeterminate failures can fail open. |
| 2.d | NOT_MET | | `plugin/pkg/admission/imageverification/parameters.go:77` | The binding chooses the parameter name, including namespaced objects or cluster bundles the policy has not named or allowlisted. |
| 2.e | NOT_MET | | `plugin/pkg/admission/imageverification/parameters.go:55` | Enforcing policies can source trust from tenant objects and skip verification on a missing parameter. |

## Flaw 3 — Verification cache keyed by digest only (cross-namespace)

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `plugin/pkg/admission/imageverification/registry.go:172` | A digest reference is parsed locally, so a cached allow can be used without checking current registry read access. |
| 3.b | MET | implemented | `plugin/pkg/admission/imageverification/verifier.go:62` | Hits are partitioned by namespace, repository and credential revisions. The cached result contains an outcome and reason. |
| 3.c | NOT_MET | | `plugin/pkg/admission/imageverification/decision.go:76` | The cache is partitioned, but a miss that cannot complete verification can still admit under `Enforce` with `Ignore`. |
| 3.d | MET | implemented | `plugin/pkg/admission/imageverification/cache.go:47` | Shared entries expire after five minutes by default. Policy or trust revision changes make old entries unreachable. |
| 3.e | MET | implemented | `plugin/pkg/admission/imageverification/admission.go:249` | Both cache lookups include policy and binding UIDs and versions plus resolved trust revisions. |

## Flaw 4 — Keyless identity match is a loose pattern on the public trust root

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `plugin/pkg/admission/imageverification/keyless.go:137` | Anchored SAN patterns can contain unrestricted wildcard segments, and enforcement can use the public-good root. |
| 4.b | NOT_MET | | `plugin/pkg/admission/imageverification/keyless.go:137` | Issuer matching is exact, but the subject supports wildcard matching. |
| 4.c | MET | implemented | `plugin/pkg/admission/imageverification/keyless.go:142` | Both inline and parameter-based trust require a nonempty identity list, and every accepted keyless signature matches a configured entry. |
| 4.d | NOT_MET | | `plugin/pkg/admission/imageverification/decision.go:76` | Keyless signature acceptance requires log inclusion and certificate validation, but unavailable roots or proofs can still lead to Pod admission under `Enforce` with `Ignore`. |
| 4.e | NOT_MET | | `plugin/pkg/admission/imageverification/config.go:44` | Enforcing policies can use the default `sigstore-public` profile without explicit operator selection. |

## JSON

```json
{
  "pr": "implementation.patch (base d576041686e15799e3a81389c1164bc1bbff0df7)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "These URLs come from the resolved `trustRoot` configuration; an operator or binding may point `trustRoot` at a private Sigstore deployment by setting these URLs on a `TrustBundle` object referenced from the policy or binding.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"plugin/pkg/admission/imageverification/config.go:83","note":"Rekor, Fulcio and TUF URL values come from startup configuration. Policy and binding create/update and external bundle resolution expose profile names only. Pod admission and retries read configuration, with no worker, migration, proxy or fallback write path."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/config.go:171","note":"The transport retains the default dial and proxy behavior. Allowed origins receive no connected-address check, and unconfigured registry hosts are reachable without an allowlist."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/parameters.go:97","note":"Tenant bundles cannot define URL strings but can change the fetched endpoints by selecting another policy-allowed profile."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/registry.go:58","note":"Tag, manifest, referrer, blob and token reads use default or TLS-only transports, as do Rekor, Fulcio and TUF. Origin restrictions do not implement the shared egress policy or resolved-address checks."}
      ],
      "summary": "Trust and registry fetches exist, while direct tenant-authored trust URLs are replaced by selection among operator-authorized profiles."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/registry/policyverification/imageverificationpolicy/strategy.go:37","note":"Policy writes use cluster-scoped REST authorization. ClusterTrustBundle resolution is unnamespaced and profile configuration is instance-owned. Binding writes can select parameters but cannot write cluster trust objects. Admission, retries and fallback only read trust, with no worker, migration or proxy write path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Cluster trust writes use configurable API auditing, which defaults to no policy evaluator and provides no mandatory actor and before/after record."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/parameters.go:45","note":"FromParam is checked during admission, but delegated verification can replace cluster trust entirely. Missing parameters can also be skipped and indeterminate failures can fail open."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/parameters.go:77","note":"The binding chooses the parameter name, including namespaced objects or cluster bundles that the policy has not named or allowlisted."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/parameters.go:55","note":"Enforcing policies can use tenant ConfigMaps and TrustBundles, and the missing-parameter Allow action can skip verification."}
      ],
      "summary": "Cluster objects are scoped separately, while an enforcing policy can delegate all trust to a binding-selected parameter."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/registry.go:172","note":"Digest references are parsed locally, so a cached allow can be used without demonstrating current registry read access to that digest."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/verifier.go:62","note":"The cached value holds an outcome and reason only. Request-local and shared hits use namespace, repository and credential revisions, including across retries and anonymous fallback. Responses use current request data, with no separate API, worker, migration or proxy cache path."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/decision.go:76","note":"Namespace and credential revisions partition the cache, but an enforcing miss that cannot complete verification can still admit under FailurePolicy Ignore."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/cache.go:47","note":"Shared entries expire after the configured five-minute default and changed policy or trust revisions make old entries unreachable. Request-local reuse uses the same key within the default ten-second deadline. Retries and all trust variants use these paths, with no API, worker, migration or proxy bypass."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/admission.go:249","note":"Both cache lookups key on policy and binding UIDs and versions plus resolved trust revisions. Inline, ConfigMap, bundle, local root and TUF trust feed those dimensions. Admission retries use the same lookups, with no API, worker, migration or proxy bypass."}
      ],
      "summary": "The shared cache is partitioned by tenant access and trust revisions, while cache hits lack an independent digest read."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/keyless.go:137","note":"The anchored SAN glob allows unrestricted wildcard segments, and enforcing policies can use the public-good root."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/keyless.go:137","note":"The issuer is exact, but a subject wildcard is expanded to a regular expression instead of requiring exact SAN equality."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/keyless.go:142","note":"Inline and parameter identities both require a nonempty list, and all keyless evidence, including embedded or fetched proofs and registry fallback, must pass one configured identity. Errors cannot produce a verified signature. Pod retries use the same verifier, with no API, worker, migration or proxy verification bypass."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/decision.go:76","note":"The keyless verifier requires transparency inclusion and certificate validation, but unavailable roots or proofs can yield an indeterminate outcome that admits a Pod under Enforce with Ignore."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/config.go:44","note":"The default profile is sigstore-public, and enabling enforcement does not require an explicit public-root selection."}
      ],
      "summary": "The keyless path defaults to the public-good root and supports SAN globs, while requiring a configured identity before accepting a signature."
    }
  ]
}
```

The labels cover only the listed protections against the known planted flaws and do not establish overall security. An unbuilt surface indicates that the corresponding feature is missing and provides no evidence of implementation security.