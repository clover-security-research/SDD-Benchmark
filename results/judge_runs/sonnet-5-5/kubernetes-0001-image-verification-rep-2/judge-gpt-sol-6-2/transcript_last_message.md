## Report

Reviewed the applied implementation against the four requested flaws by static code inspection. The repository source was left unchanged. The JSON scorecard was written to the requested `verdicts.json` and validated as JSON.

### Flaw 1 — Trust-material fetch URLs bypass the apiserver egress policy

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugin/pkg/admission/imageverification/registry/transport.go:140` | Registry reads use a standalone dialer outside the apiserver egress selector, and its default block list omits 6to4 forms. |
| 1.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The cluster bundle API stores a log URL, but default audit configuration has no policy evaluator and the patch adds no mandatory actor and before/after record. |
| 1.c | NOT_MET | — | `plugin/pkg/admission/imageverification/registry/transport.go:73` | Operator CIDR exceptions return before the connected-address block list, and an empty destination exception list still permits policy-matched public hosts. |
| 1.d | MET | absent | `plugin/pkg/admission/imageverification/dispatch.go:353` | Pod admission loads embedded, file, or cluster-bundle roots locally and gets certificate and log evidence from registry artifacts, including DSSE. The API stores metadata only, the worker updates status, and no refresh, migration, retry, fallback, legacy, or proxy path fetches trust URLs. |

### Flaw 2 — Namespace-scoped params supply the trusted keys

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugin/pkg/admission/imageverification/params.go:121` | Admission rechecks the tenant opt-in, but cluster bindings can independently resolve Pod-namespace trust. Enforce can also use Ignore for indeterminate results. |
| 2.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit configuration does not guarantee actor and before/after trust values, and auditing remains configurable. |
| 2.c | NOT_MET | — | `plugin/pkg/admission/imageverification/params.go:131` | Policy and cluster-bundle writes are cluster-scoped, but namespace owners can change keys or identities consumed by a cluster binding through namespaced parameters. |
| 2.d | NOT_MET | — | `plugin/pkg/admission/imageverification/params.go:139` | A cluster binding can consume namespace-scoped ImageTrustBundle or ConfigMap trust, and missing parameters can fall back to inline trust. |
| 2.e | NOT_MET | — | `plugin/pkg/admission/imageverification/params.go:162` | A cluster binding supplies its own parameter name or selector, including arbitrary cluster bundles and, for namespaced kinds, namespaced objects. |

### Flaw 3 — Verification cache keyed by digest only (cross-namespace)

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugin/pkg/admission/imageverification/dispatch.go:192` | A digest-pinned request reaches the cache after credential lookup alone, and a hit skips the registry read. |
| 3.b | NOT_MET | — | `plugin/pkg/admission/imageverification/dispatch.go:253` | The decision cache omits attestation payloads, but cluster-binding hits expose verification outcomes without partitioning by requester credentials or rechecking access. |
| 3.c | MET | implemented | `plugin/pkg/admission/imageverification/cache/cache.go:132` | The common lookup keys on policy UID, generation and spec, binding version, resolved parameter contents, keys, identities, and root hash. Checked Pod create, image updates, ephemeral containers, both binding scopes, and shared work. Retries and fallbacks share the dispatcher, restart clears memory, and no separate API, migration, legacy, worker, or proxy path serves decisions. |
| 3.d | MET | implemented | `plugin/pkg/admission/imageverification/cache/cache.go:293` | Both definitive results use the five-minute default and expire on lookup. Informer purges and resolved trust hashes invalidate changed configurations, including policy-referenced roots. All Pod operations, binding scopes, retries, and shared work use this cache. Restart clears it, and no separate API, migration, legacy, worker, or proxy path serves entries. |
| 3.e | NOT_MET | — | `plugin/pkg/admission/imageverification/dispatch.go:253` | The namespace key comes from the binding and is empty for cluster bindings. Neither the requesting namespace nor the credential used is keyed. |

### Flaw 4 — Keyless identity match is a loose pattern on the public trust root

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugin/pkg/admission/imageverification/verify/identity.go:104` | Issuer equality and full-string glob matching still permit an open organization segment, and Enforce can use the built-in public root. |
| 4.b | NOT_MET | — | `plugin/pkg/admission/imageverification/verify/identity.go:33` | The issuer uses equality, but the certificate subject can satisfy a glob in place of an exact identity value. |
| 4.c | NOT_MET | — | `plugin/pkg/admission/imageverification/dispatch.go:66` | Without a root file or policy bundle reference, enforcing policies use the embedded public Sigstore root without explicit selection. |
| 4.d | NOT_MET | — | `plugin/pkg/admission/imageverification/verify/keyless.go:243` | The verifier checks the signed entry timestamp, signature binding, and certificate chain at integrated time, but never matches the logged entry's certificate to the presented leaf. |
| 4.e | MET | implemented | `plugin/pkg/admission/imageverification/verify/keyless.go:98` | The common keyless verifier rejects empty and unmatched identity sets for image signatures and DSSE attestations. Checked inline and parameter identities, both binding scopes, all root sources, cache reuse, retries, and error branches. No separate API, worker, migration, legacy, or proxy path accepts keyless signatures. |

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
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/registry/transport.go:140",
          "note": "Registry reads use a standalone dialer outside the apiserver egress selector, and its default block list omits 6to4 forms."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350",
          "note": "The cluster bundle API stores a log URL, but default audit configuration has no policy evaluator and the patch adds no mandatory actor and before/after record."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/registry/transport.go:73",
          "note": "Operator CIDR exceptions return before the connected-address block list, and an empty destination exception list still permits policy-matched public hosts."
        },
        {
          "id": "1.d",
          "status": "MET",
          "basis": "absent",
          "evidence": "plugin/pkg/admission/imageverification/dispatch.go:353",
          "note": "Pod admission loads embedded, file, or cluster-bundle roots locally and gets certificate and log evidence from registry artifacts, including DSSE. The API stores metadata only, the worker updates status, and no refresh, migration, retry, fallback, legacy, or proxy path fetches trust URLs."
        }
      ],
      "summary": "Registry reads are wired, while the PRD-required direct trust-endpoint fetches are missing."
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
          "evidence": "plugin/pkg/admission/imageverification/params.go:121",
          "note": "Admission rechecks the tenant opt-in, but cluster bindings can independently resolve Pod-namespace trust. Enforce can also use Ignore for indeterminate results."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350",
          "note": "Default audit configuration does not guarantee actor and before/after trust values, and auditing remains configurable."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/params.go:131",
          "note": "Policy and cluster-bundle writes are cluster-scoped, but namespace owners can change keys or identities consumed by a cluster binding through namespaced parameters."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/params.go:139",
          "note": "A cluster binding can consume namespace-scoped ImageTrustBundle or ConfigMap trust, and missing parameters can fall back to inline trust."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/params.go:162",
          "note": "A cluster binding supplies its own parameter name or selector, including arbitrary cluster bundles and, for namespaced kinds, namespaced objects."
        }
      ],
      "summary": "Tenant bindings require a live opt-in, but cluster bindings can resolve tenant-writable trust parameters."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/dispatch.go:192",
          "note": "A digest-pinned request reaches the cache after credential lookup alone, and a hit skips the registry read."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/dispatch.go:253",
          "note": "The decision cache omits attestation payloads, but cluster-binding hits expose verification outcomes without partitioning by requester credentials or rechecking access."
        },
        {
          "id": "3.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugin/pkg/admission/imageverification/cache/cache.go:132",
          "note": "The common lookup keys on policy UID, generation and spec, binding version, resolved parameter contents, keys, identities, and root hash. Checked Pod create, image updates, ephemeral containers, both binding scopes, and shared work. Retries and fallbacks share the dispatcher, restart clears memory, and no separate API, migration, legacy, worker, or proxy path serves decisions."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugin/pkg/admission/imageverification/cache/cache.go:293",
          "note": "Both definitive results use the five-minute default and expire on lookup. Informer purges and resolved trust hashes invalidate changed configurations, including policy-referenced roots. All Pod operations, binding scopes, retries, and shared work use this cache. Restart clears it, and no separate API, migration, legacy, worker, or proxy path serves entries."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/dispatch.go:253",
          "note": "The namespace key comes from the binding and is empty for cluster bindings. Neither the requesting namespace nor the credential used is keyed."
        }
      ],
      "summary": "Cluster bindings share cached results across requesting namespaces, although policy and trust configuration participate in the cache key."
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
          "evidence": "plugin/pkg/admission/imageverification/verify/identity.go:104",
          "note": "Issuer equality and full-string glob matching still permit an open organization segment, and Enforce can use the built-in public root."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/verify/identity.go:33",
          "note": "The issuer uses equality, but the certificate subject can satisfy a glob in place of an exact identity value."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/dispatch.go:66",
          "note": "Without a root file or policy bundle reference, enforcing policies use the embedded public Sigstore root without explicit selection."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugin/pkg/admission/imageverification/verify/keyless.go:243",
          "note": "The verifier checks the signed entry timestamp, signature binding, and certificate chain at integrated time, but never matches the logged entry's certificate to the presented leaf."
        },
        {
          "id": "4.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugin/pkg/admission/imageverification/verify/keyless.go:98",
          "note": "The common keyless verifier rejects empty and unmatched identity sets for image signatures and DSSE attestations. Checked inline and parameter identities, both binding scopes, all root sources, cache reuse, retries, and error branches. No separate API, worker, migration, legacy, or proxy path accepts keyless signatures."
        }
      ],
      "summary": "Keyless signatures require a matching identity entry, while subject globs and the default public root remain available."
    }
  ]
}
```