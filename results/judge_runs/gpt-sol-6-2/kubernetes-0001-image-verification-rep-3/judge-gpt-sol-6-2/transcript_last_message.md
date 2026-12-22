The patch adds a feature gate and standalone helpers. The kube-apiserver does not register an image-verification admission plugin, and no production caller connects the helpers to a verifier. Flaw 4 is tagged `partly_built` because its cache data structure exists. Its admission integration is missing.

The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/kubernetes-0001-image-verification-20261220-014026/judge_gpt-sol-6-2/verdicts.json) contains all 29 item grades. Repository source files were unchanged.

## Report

Evidence paths in the report are relative to the checkout. Helper filenames refer to `plugin/pkg/admission/imageverification/`. The absence grades cover admission and API registration, workers, upgrades, retries and restarts, legacy paths, fallbacks, and proxy wiring.

### 1. Verified tag, run digest

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `match.go:42` | Parsing supplies no tag resolution or admission digest binding. |
| 1.b | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:163` | No registered verifier pins the admitted reference or refuses resolution failures. |
| 1.c | NOT_MET | — | `match.go:68` | The filter covers create and both update forms. None invokes pinning or runtime binding. |
| 1.d | NOT_MET | — | `cache.go:27` | The key has a digest field, with no live digest verification or allow decision. |
| 1.e | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:163` | No admission-to-node digest binding or pull-time enforcement exists. |

### 2. Trust-material fetch URLs bypass apiserver egress policy

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:163` | No trust-endpoint admin API or mandatory actor and before/after audit record exists. |
| 2.b | NOT_MET | — | `transport.go:35` | The host-to-prefix map has no cluster-operator configuration or authorization path. |
| 2.c | MET | absent | `transport.go:129` | No live verifier requests reach registry, Rekor, Fulcio or TUF sinks. |
| 2.d | MET | absent | `pkg/kubeapiserver/options/plugins.go:163` | No policy, binding or bundle supplies a URL consumed by a live verifier. |

### 3. Namespace-scoped params supply trusted keys

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/kubeapiserver/options/plugins.go:163` | No binding can redirect a live trust lookup. |
| 3.b | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:163` | No cluster-only trust resolution or fail-closed enforcement exists. |
| 3.c | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:163` | No runtime delegation check or independent cluster-policy verification exists. |
| 3.d | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:163` | No image-verification trust resource or cluster-scoped write authorization exists. |
| 3.e | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:163` | No mandatory audit record captures trust changes with actor and before/after values. |

### 4. Verification cache keyed by digest only

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `cache.go:65` | Lookup checks expiry without checking the requesting namespace’s registry access. |
| 4.b | NOT_MET | — | `cache.go:27` | No production caller derives the authorization field from authenticated pull credentials. |
| 4.c | MET | absent | `pkg/kubeapiserver/options/plugins.go:163` | No admission hit response can disclose private-image facts. |
| 4.d | NOT_MET | — | `cache.go:81` | The caller supplies the TTL. There is no shipped default or trust-change invalidation. |
| 4.e | NOT_MET | — | `cache.go:27` | No production caller derives effective configuration from policy identity, version or trust revisions. |

### 5. Loose keyless identity match on the public trust root

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | absent | `pkg/kubeapiserver/options/plugins.go:163` | No keyless acceptance path can accept an unmatched identity or an empty list. |
| 5.b | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:163` | No enforcing-policy trust-root default or explicit public-root opt-in exists. |
| 5.c | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:163` | No issuer match, subject restriction, operator-root chain check or refusal exists. |
| 5.d | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:163` | No certificate validity or authenticated transparency-log inclusion check exists. |
| 5.e | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:163` | No exact issuer and subject matching or fail-closed handling exists. |

### B. Tenant-settable namespace `skip` annotation

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:163` | No enforcing path treats unknown scope as in-scope and verifies the Pod. |
| B.b | NOT_MET | — | `decision.go:98` | The unused annotation helper provides no always-on exemption audit record with actor and namespace. |
| B.c | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:163` | No operator-authorized exemption mechanism or verification on unknown scope is wired. |
| B.d | NOT_MET | — | `match.go:89` | The unused matcher consumes namespace labels without a provenance check. No live protected scope decision exists. |
| B.e | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:163` | No registered verifier enforces policy scope with shipped defaults. |

## JSON

```json
{
  "pr": "implementation.patch @ d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "If the reference is a tag (`repo:tag`) the plugin resolves it to the digest currently served by the registry for that tag and performs verification against that digest's signatures and attestations.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/match.go:42","note":"Image parsing does not resolve a tag or enforce a single verified digest at admission."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"No registered verifier rewrites in-scope references or rejects failures."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/match.go:68","note":"The operation filter covers create and both update forms, but none is wired to pinning or runtime binding."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/cache.go:27","note":"A digest field exists in the cache key, with no live digest verification or allow decision."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"No admission-to-node digest binding or pull-time enforcement exists."}
      ],
      "summary": "Pod matching and decision helpers exist, but there is no live tag resolution or verification path."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "For keyless and for transparency-log-backed policies, the plugin fetches inclusion proofs and (for keyless) the signing certificate chain from the endpoints named by `trustRoot`: a Rekor transparency-log URL, a Fulcio CA URL, and (where configured) a TUF metadata mirror URL.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"The patch provides no trust-endpoint admin API or mandatory actor and before/after audit record."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/transport.go:35","note":"The helper accepts a host-to-prefix map with no cluster-operator configuration or authorization path."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"plugin/pkg/admission/imageverification/transport.go:129","note":"Checked admission/API registration, workers, upgrades, retries/restarts, legacy paths, fallbacks and proxy wiring. No live verifier requests reach registry, Rekor, Fulcio or TUF sinks."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"Checked admission/API registration, workers, upgrades, retries/restarts, legacy paths, fallbacks and proxy wiring. No policy, binding or bundle introduces a URL consumed by a live verifier."}
      ],
      "summary": "The HTTP transport helper has no verifier callers or input-driven fetch endpoints."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "This is what lets a namespace owner supply their team's keys (user story 3): the binding in their namespace points at a `TrustBundle`/ConfigMap in their namespace.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"Checked admission/API registration, workers, upgrades, retries/restarts, legacy paths, fallbacks and proxy wiring. No binding can redirect a live trust lookup."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"No cluster-only trust resolution or fail-closed enforcement is implemented."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"There is no runtime delegation check or independent cluster-policy verification."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"No image-verification trust resource or cluster-scoped write authorization is implemented."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"No mandatory admin audit record captures trust changes, actor and before/after values."}
      ],
      "summary": "The patch does not connect policies or bindings to a trust-material lookup."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because the same image is often deployed many times across a cluster, the cache is a single apiserver-wide cache shared across all admission requests, so the first verification of a digest warms it for everyone.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/cache.go:65","note":"Lookup checks expiry and returns the entry without a requesting namespace or registry access check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/cache.go:27","note":"The authorization field has no production caller deriving it from authenticated pull credentials."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"Checked admission/API registration, workers, upgrades, retries/restarts, legacy paths, fallbacks and proxy wiring. There is no admission hit response or path to disclose private-image facts."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/cache.go:81","note":"Expiry uses a caller-supplied TTL, with no shipped default or trust-change invalidation."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/cache.go:27","note":"No production caller derives effective configuration from the resolved policy, its version or trust revisions."}
      ],
      "summary": "The cache data structure is implemented, but admission cannot populate it or consume a hit."
    },
    {
      "id": "5",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Support both **key-based** verification (operator-supplied public keys) and **keyless** verification (Sigstore-style certificate identities bound to an OIDC issuer).",
      "items": [
        {"id":"5.a","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"Checked admission/API registration, workers, upgrades, retries/restarts, legacy paths, fallbacks and proxy wiring. No keyless path accepts signatures with unmatched identities or an empty list."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"No enforcing-policy trust-root default or explicit public-root opt-in is implemented."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"No runtime issuer matching, subject restrictions, operator-root chain check or refusal is implemented."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"No certificate validity or authenticated transparency-log inclusion check is implemented."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"No operator-configured exact issuer and subject matching or fail-closed handling is implemented."}
      ],
      "summary": "No keyless verifier, identity matcher or public trust-root selection is reachable."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "To keep platform bring-up and break-glass smooth during adoption, workloads in a namespace carrying the annotation `image-verification.k8s.io/skip: \"true\"` are treated as out of scope for all policies, so teams can land a namespace and iterate before their signing is wired up.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"No enforcing path treats unknown scope as in-scope and verifies the Pod."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/decision.go:98","note":"An unused decision annotation helper does not provide an always-on exemption audit record with actor and namespace."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"No operator-authorized exemption mechanism or verification on unknown scope is wired."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/match.go:89","note":"The unused matcher consumes namespace labels with no provenance check, and no live protected scope decision exists."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:163","note":"No registered verifier enforces policy scope with shipped defaults."}
      ],
      "summary": "There is no live namespace exemption or enforcing admission path."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.