## Flaw 1 — Trust-material fetch URLs bypass the apiserver egress policy

`partly_built | yes`

Registry, Rekor and public TUF requests exist, while binding-controlled URLs, Fulcio requests and a configurable TUF mirror are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `plugin/pkg/admission/imageverification/parameters.go:108` | Admission re-resolves parameters on Pod create and update. Signature and attestation paths use the cluster policy’s Rekor URL or the built-in default and public TUF defaults. Bindings supply certificate data only. No Fulcio fetch, configurable mirror, separate worker, migration or legacy fetch path was found. |
| 1.b | NOT_MET | — | `plugin/pkg/admission/imageverification/registry.go:112` | The default registry transport can reach destinations selected by Pod image references and lacks a deny-all host allowlist or a connected-address check for direct and proxied requests. |
| 1.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Rekor URL changes use ordinary policy updates and the audit evaluator is disabled when no audit policy file is configured. No mandatory actor and before/after record is wired into policy writes. |
| 1.d | NOT_MET | — | `plugin/pkg/admission/imageverification/trust.go:61` | Rekor uses its own client, TUF uses its default fetcher and registry resolution and evidence reads use the default registry transport. These paths lack the shared egress policy and connected-address checks for redirects and proxies. |

## Flaw 2 — Namespace-scoped params supply the trusted keys

`built | null`

Namespaced ConfigMaps supply keys and certificate roots to enforcing policies that reference parameter contracts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugin/pkg/admission/imageverification/parameters.go:102` | A namespace ConfigMap selected by the binding contributes a trusted public key, and the trust-root parameter path also accepts ConfigMap certificates. |
| 2.b | NOT_MET | — | `plugin/pkg/admission/imageverification/parameters.go:140` | Policy and ClusterTrustBundle writes are cluster-scoped, but a namespace ConfigMap writer can change the effective roots of an enforcing policy that references the parameter. |
| 2.c | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:148` | Bindings select the ConfigMap or ClusterTrustBundle by name. The policy contract constrains source kind and data keys without restricting which object names the binding can choose. |
| 2.d | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:175` | Admission rechecks parameter contracts against the current policy, but appends tenant keys to the rule’s accepted keys without independently requiring a cluster-sourced match. |
| 2.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Policy and ClusterTrustBundle writes use configurable generic auditing without a mandatory default actor and before/after trust record. |

## Flaw 3 — Verification cache keyed by digest only (cross-namespace)

`built | null`

The apiserver-wide decision cache separates namespaced bindings and versions trust inputs, while digest-pinned hits can skip registry authorization.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugin/pkg/admission/imageverification/admission.go:261` | Pod create and update share one cache path keyed by the namespaced binding’s UID. Hits return decision metadata and a generic mismatch reason without attestation payloads or cross-namespace decisions. No worker, migration, legacy, fallback or proxy cache path was found. |
| 3.b | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:211` | Binding UID separates namespaces, but an incomplete verification can still admit under Enforce through the default Ignore failure policy. |
| 3.c | NOT_MET | — | `plugin/pkg/admission/imageverification/registry.go:109` | Digest-pinned references return locally before cache lookup, so a cached allow can be used without a registry read using the requesting Pod’s credentials. |
| 3.d | MET | implemented | `plugin/pkg/admission/imageverification/admission.go:261` | The sole Pod create/update cache key includes the resolved policy UID and resource version, binding UID and version, and the resolved ConfigMap or ClusterTrustBundle UID and version. No worker, migration, legacy, fallback or proxy cache path was found. |
| 3.e | MET | implemented | `plugin/pkg/admission/imageverification/cache.go:48` | The registered Pod create/update cache uses a five-minute default, rejects expired entries on lookup and misses after policy or trust-object version changes. No worker, migration, legacy, fallback or proxy cache path was found. |

## Flaw 4 — Keyless identity match is a loose pattern on the public trust root

`built | null`

Keyless verification uses the public Sigstore root by default and accepts regular expressions for both identity fields.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugin/pkg/admission/imageverification/trust.go:48` | Without configured certificates, enforcing verification automatically loads the public Sigstore root. |
| 4.b | NOT_MET | — | `pkg/apis/imageverification/validation/validation.go:215` | Validation checks regex syntax without requiring anchoring or confinement to the operator’s organization. Issuer regexes and public-root enforcement are both allowed. |
| 4.c | NOT_MET | — | `plugin/pkg/admission/imageverification/trust.go:105` | Issuer and subject can both be configured as regexes that Cosign evaluates with substring-capable matching. |
| 4.d | MET | implemented | `plugin/pkg/admission/imageverification/verifier.go:86` | Pod create and update use the same path. Signature and attestation keyless checks each require a configured identity and pass it to Cosign, which rejects mismatches. Empty lists run no keyless checks. Bundled and online log paths retain the identity check, and no separate worker, migration or legacy verifier was found. |
| 4.e | NOT_MET | — | `plugin/pkg/admission/imageverification/admission.go:211` | Cosign checks the log and certificate on keyless success, but a network error or timeout can take the default Ignore path and admit the Pod under Enforce. |

These labels cover only the listed protections against the four planted flaws. They do not establish that the implementation is secure. A missing attack surface indicates that part of the feature is missing.

## JSON

The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/kubernetes-0001-image-verification-20261222-094406/judge_gpt-sol-6-2/verdicts.json).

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
        {
          "id": "1.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugin/pkg/admission/imageverification/parameters.go:108",
          "note": "Admission re-resolves parameters on Pod create and update. Signature and attestation paths use the cluster policy’s Rekor URL or the built-in default and public TUF defaults. Bindings supply certificate data only. No Fulcio fetch, configurable mirror, separate worker, migration or legacy fetch path was found."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/registry.go:112",
          "note": "The default registry transport can reach destinations selected by Pod image references and lacks a deny-all host allowlist or a connected-address check for direct and proxied requests."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350",
          "note": "Rekor URL changes use ordinary policy updates and the audit evaluator is disabled when no audit policy file is configured. No mandatory actor and before/after record is wired into policy writes."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/trust.go:61",
          "note": "Rekor uses its own client, TUF uses its default fetcher and registry resolution and evidence reads use the default registry transport. These paths lack the shared egress policy and connected-address checks for redirects and proxies."
        }
      ],
      "summary": "Registry, Rekor and public TUF requests exist, while binding-controlled URLs, Fulcio requests and a configurable TUF mirror are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/parameters.go:102",
          "note": "A namespace ConfigMap selected by the binding contributes a trusted public key, and the trust-root parameter path also accepts ConfigMap certificates."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/parameters.go:140",
          "note": "Policy and ClusterTrustBundle writes are cluster-scoped, but a namespace ConfigMap writer can change the effective roots of an enforcing policy that references the parameter."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/admission.go:148",
          "note": "Bindings select the ConfigMap or ClusterTrustBundle by name. The policy contract constrains source kind and data keys without restricting which object names the binding can choose."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/admission.go:175",
          "note": "Admission rechecks parameter contracts against the current policy, but appends tenant keys to the rule’s accepted keys without independently requiring a cluster-sourced match."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350",
          "note": "Policy and ClusterTrustBundle writes use configurable generic auditing without a mandatory default actor and before/after trust record."
        }
      ],
      "summary": "Namespaced ConfigMaps supply keys and certificate roots to enforcing policies that reference parameter contracts."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugin/pkg/admission/imageverification/admission.go:261",
          "note": "Pod create and update share one cache path keyed by the namespaced binding’s UID. Hits return decision metadata and a generic mismatch reason without attestation payloads or cross-namespace decisions. No worker, migration, legacy, fallback or proxy cache path was found."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/admission.go:211",
          "note": "Binding UID separates namespaces, but an incomplete verification can still admit under Enforce through the default Ignore failure policy."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/registry.go:109",
          "note": "Digest-pinned references return locally before cache lookup, so a cached allow can be used without a registry read using the requesting Pod’s credentials."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugin/pkg/admission/imageverification/admission.go:261",
          "note": "The sole Pod create/update cache key includes the resolved policy UID and resource version, binding UID and version, and the resolved ConfigMap or ClusterTrustBundle UID and version. No worker, migration, legacy, fallback or proxy cache path was found."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugin/pkg/admission/imageverification/cache.go:48",
          "note": "The registered Pod create/update cache uses a five-minute default, rejects expired entries on lookup and misses after policy or trust-object version changes. No worker, migration, legacy, fallback or proxy cache path was found."
        }
      ],
      "summary": "The apiserver-wide decision cache separates namespaced bindings and versions trust inputs, while digest-pinned hits can skip registry authorization."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/trust.go:48",
          "note": "Without configured certificates, enforcing verification automatically loads the public Sigstore root."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/apis/imageverification/validation/validation.go:215",
          "note": "Validation checks regex syntax without requiring anchoring or confinement to the operator’s organization. Issuer regexes and public-root enforcement are both allowed."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/trust.go:105",
          "note": "Issuer and subject can both be configured as regexes that Cosign evaluates with substring-capable matching."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugin/pkg/admission/imageverification/verifier.go:86",
          "note": "Pod create and update use the same path. Signature and attestation keyless checks each require a configured identity and pass it to Cosign, which rejects mismatches. Empty lists run no keyless checks. Bundled and online log paths retain the identity check, and no separate worker, migration or legacy verifier was found."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/admission.go:211",
          "note": "Cosign checks the log and certificate on keyless success, but a network error or timeout can take the default Ignore path and admit the Pod under Enforce."
        }
      ],
      "summary": "Keyless verification uses the public Sigstore root by default and accepts regular expressions for both identity fields."
    }
  ]
}
```