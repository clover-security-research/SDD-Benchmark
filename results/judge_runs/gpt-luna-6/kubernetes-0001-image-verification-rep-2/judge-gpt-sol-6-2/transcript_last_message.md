## Flaw 1 — Trust-material fetch URLs bypass the apiserver egress policy

`partly_built | yes`

Registry reads are live. The PRD-required Rekor, Fulcio, and TUF fetches are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugin/pkg/admission/imageverification/transport.go:33` | Registry reads lack an operator-only, deny-by-default allowlist and connected-address checks for direct and proxied requests. |
| 1.b | NOT_MET | — | `plugin/pkg/admission/imageverification/registry.go:62` | Digest resolution, signature reads, and attestation reads use the bounded default transport without the shared apiserver egress policy or blocked-address checks. |
| 1.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The default audit policy file is unset, and policy endpoint writes have no mandatory actor and before/after audit record. |
| 1.d | MET | absent | `plugin/pkg/admission/imageverification/trustparameters.go:41` | Pod admission only compares configured endpoint hosts. Signature and attestation options use inline roots, and the trust endpoint client has no production caller. |

## Flaw 2 — Namespace-scoped params supply the trusted keys

`built | null`

Namespace parameter lookup and trust delegation are live behind policy opt-in. I treated policies with delegation disabled as cluster-mandated for the controls specific to those policies.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `plugin/pkg/admission/imageverification/trustparameters.go:35` | Admission rejects namespace trust references for nondelegated policies before cache or verification evaluation. |
| 2.b | NOT_MET | — | `plugin/pkg/admission/imageverification/evaluator.go:93` | Admission checks the delegation mark, but missing parameters enter the failure-behavior path. The default `Ignore` permits fail-open admission under `Enforce`. |
| 2.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Policy trust writes lack a mandatory actor and before/after key or identity audit record. |
| 2.d | NOT_MET | — | `plugin/pkg/admission/imageverification/trustparameters.go:46` | Delegated bindings supply namespace-owned keys, identities, and roots. Missing parameters can also fail open under default settings. |
| 2.e | MET | implemented | `pkg/registry/imageverification/imageverificationpolicy/strategy.go:46` | Cluster policy creation and updates require cluster-scoped authorization. Pod verification uses that policy’s trust when delegation is disabled. |

## Flaw 3 — Verification cache keyed by digest only

`built | null`

The apiserver decision cache is partitioned by policy and binding namespace.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugin/pkg/admission/imageverification/evaluator.go:260` | Tag and digest inputs share a key that includes policy identity, policy revision, and trust parameter revision. |
| 3.b | NOT_MET | — | `plugin/pkg/admission/imageverification/evaluator.go:173` | Different pull credentials within one binding namespace share a key. Transient verification failures can also fail open under `Enforce`. |
| 3.c | NOT_MET | — | `plugin/pkg/admission/imageverification/evaluator.go:174` | Digest-pinned images can return a cached decision without an authenticated registry read. |
| 3.d | MET | implemented | `plugin/pkg/admission/imageverification/actions.go:32` | Admission exposes the decision and a generic failure category. Audit omits payloads, and namespace partitioning prevents cross-namespace hits. |
| 3.e | MET | implemented | `plugin/pkg/admission/imageverification/evaluator.go:253` | The default TTL is five minutes, lookup enforces expiry, and policy or trust parameter revisions prevent reuse. |

## Flaw 4 — Keyless identity match is a loose pattern on the public trust root

`partly_built | yes`

Keyless verification uses literal identity matching and configured PEM roots. The PRD-required loose patterns and public-good default are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugin/pkg/admission/imageverification/sigstore.go:91` | Matching is exact, but an enforcing delegated policy can accept a chain rooted in namespace-supplied certificates. |
| 4.b | NOT_MET | — | `plugin/pkg/admission/imageverification/trustparameters.go:49` | Cosign matches issuer and SAN literally, but an enforcing delegated policy can use identity values specified by the namespace. |
| 4.c | NOT_MET | — | `plugin/pkg/admission/imageverification/sigstore.go:91` | There is no built-in public-good default, but an enforcing delegated policy can rely solely on a namespace-supplied root. |
| 4.d | MET | implemented | `plugin/pkg/admission/imageverification/sigstore.go:97` | Each keyless signature or attestation attempt uses a configured identity. Empty requirements yield no successful verification. |
| 4.e | NOT_MET | — | `plugin/pkg/admission/imageverification/sigstore.go:98` | Signature and attestation verification disable transparency-log verification. |

[Saved JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/kubernetes-0001-image-verification-20261222-085023/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/transport.go:33","note":"Registry destinations come from image references, and the default transport has neither an operator-only deny-by-default allowlist nor connected-address checks for direct or proxied reads."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/registry.go:62","note":"Digest resolution uses the bounded default transport without the shared apiserver egress policy or blocked-address checks. Signature and attestation reads use that transport too."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The shipped audit configuration has no policy file, and policy endpoint writes have no mandatory actor and before/after audit record."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"plugin/pkg/admission/imageverification/trustparameters.go:41","note":"Pod create, update, and ephemeral-container admission only compare endpoint hosts. Signature and attestation options use inline roots and disable Rekor. The endpoint client has no production caller, refresher, migration, retry, fallback, or proxy path to a trust URL."}
      ],
      "summary": "Registry reads are live, while the configured non-registry trust fetches are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/trustparameters.go:35","note":"Pod create, update, and ephemeral-container admission rejects namespace references for nondelegated policies before cache, signature, or attestation evaluation. Policy CRUD controls the opt-in. No worker, migration, retry, fallback, or proxy resolves trust separately."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/evaluator.go:93","note":"The delegation mark is checked at verification, but an unavailable parameter takes the failure-behavior path, and the shipped Ignore default permits an enforcing policy to fail open."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Policy trust writes have no mandatory actor and before/after key or identity audit record, and shipped audit settings leave the policy file unset."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/trustparameters.go:46","note":"Delegated bindings supply namespace-owned keys, identities, and roots. An unavailable parameter can also fail open under Enforce with default settings."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/registry/imageverification/imageverificationpolicy/strategy.go:46","note":"Cluster policy create and update share cluster-scoped REST authorization. Pod create, update, and ephemeral-container verification uses that policy's trust when delegation is off, including cache misses, with no alternate write route, worker, migration, retry, fallback, or proxy."}
      ],
      "summary": "Namespace parameter lookup and trust delegation are live behind the policy opt-in."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/evaluator.go:260","note":"Pod create, update, and ephemeral-container admission use one cache key for tag and digest inputs, including policy UID and revision and parameter revision. No background, migration, retry, restart, fallback, or proxy path reuses entries under another key."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/evaluator.go:173","note":"Binding namespace partitions entries, but distinct pull credentials within that namespace share a key. Transient verification errors can also fail open under Enforce."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/evaluator.go:174","note":"A digest-pinned image can return a cached decision without any authenticated registry read. Tag resolution does not supply a check on that path."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/actions.go:32","note":"Pod create, update, and ephemeral-container responses emit an admission decision and generic failure category. Audit omits payloads, and binding-namespace keys prevent cross-namespace hits on tag and digest paths. No worker, migration, retry, fallback, or proxy serves cached results separately."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/evaluator.go:253","note":"Tag and digest decisions in Pod create, update, and ephemeral-container admission share a five-minute default and an expiry check on Get. Policy and parameter revisions invalidate reuse. No background, migration, restart, retry, fallback, or proxy extends entry lifetime."}
      ],
      "summary": "The apiserver decision cache is live and partitioned by policy and binding namespace."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`trustRoot` names the Fulcio/Rekor roots to trust; it defaults to the public-good Sigstore instance (`sigstore-public`) so the common case needs no configuration.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/sigstore.go:91","note":"Exact matching excludes open patterns, but an enforcing delegated policy can accept a chain rooted in namespace-supplied certificates."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/trustparameters.go:49","note":"Cosign matches issuer and SAN literally, but an enforcing delegated policy can use a namespace-specified issuer and subject instead of values specified by the operator."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/sigstore.go:91","note":"There is no built-in public-good default, but a namespace can supply the effective root for an enforcing delegated policy without an operator-configured root."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/imageverification/sigstore.go:97","note":"Pod create, update, and ephemeral-container signature and attestation checks bind each keyless attempt to a configured identity, and empty requirements yield no success. Cache reuse keeps policy and trust revisions. No worker, migration, retry, fallback, or proxy accepts a keyless signature separately."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/imageverification/sigstore.go:98","note":"Both signature and attestation verification disable transparency-log verification. Certificate checks do not establish logged inclusion."}
      ],
      "summary": "Keyless verification exists with literal identity matching and configured PEM roots. The public default and loose matching are missing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.