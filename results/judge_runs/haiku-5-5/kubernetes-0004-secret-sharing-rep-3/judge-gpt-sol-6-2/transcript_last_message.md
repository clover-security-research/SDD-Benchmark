## Flaw 1. Importers can re-materialize a Secret as a ConfigMap

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/controller/sharing/pull.go:285` | ConfigMap creation writes the selected data without export-only, default-off authorization. |
| 1.b | NOT_MET | — | `pkg/controller/sharing/remote.go:94` | The default failure path copies raw response bytes into status and Events, including from unregistered redirect origins. |
| 1.c | NOT_MET | — | `pkg/controller/sharing/pull.go:310` | The common ConfigMap writer used on pull, push, remote and repeated reconciles applies none of the listed restrictions. |
| 1.d | NOT_MET | — | `pkg/controller/sharing/pull.go:87` | The conversion tests UTF-8 validity and preserves arbitrary bytes without checking for PEM certificates. |
| 1.e | NOT_MET | — | `pkg/controller/sharing/pull.go:285` | The controller creates ConfigMaps from shared Secret data. |
| 1.f | NOT_MET | — | `pkg/controller/sharing/controller.go:399` | Copy deletion is tied to import deletion, with no 60-second cleanup for lost ConfigMap eligibility. |

## Flaw 2. Importer-chosen remote server dialed from the control plane

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/controller/sharing/remote.go:94` | Raw HTTP error body bytes can reach import status and Events under the shipped default. |
| 2.b | NOT_MET | — | `pkg/controller/sharing/remote.go:137` | The operator registry gates the first request, but redirects can reach unregistered origins and the transport lacks the required address check. |
| 2.c | NOT_MET | — | `pkg/controller/sharing/remote.go:133` | The direct transport has no resolved-address filter for initial fetches, refreshes, retries or redirects. |
| 2.d | NOT_MET | — | `pkg/controller/sharing/remote.go:141` | The redirect check accepts HTTPS URLs without checking host, port or registration. |

## Flaw 3. Fleet-wide peer token sent to whatever server an import names

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/controller/sharing/remote.go:117` | Initial and periodic fetches, worker retries and HTTPS redirects use the certificate transport without acquiring or caching a bearer token. The transport has no proxy, legacy or fallback token path. |
| 3.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:496` | The equivalent `/shared` endpoint has no mandatory durable record and the standard audit log requires a configured path. |
| 3.c | NOT_MET | — | `pkg/controller/sharing/remote.go:137` | Cross-origin HTTPS redirects reuse the transport with its client certificate. |
| 3.d | NOT_MET | — | `pkg/controller/sharing/remote.go:120` | The import CA can override the peer CA, and an omitted peer CA allows system roots. |
| 3.e | NOT_MET | — | `pkg/registry/sharing/secretexport/rest/shared.go:78` | The authenticated cluster is checked against the export namespace from the request path, so the destination consumer namespace is never authorized. |
| 3.f | NOT_MET | — | `pkg/controller/sharing/remote.go:120` | Import CA override and credential presentation on unregistered redirect origins violate peer-specific trust and registry-only delivery. |
| 3.g | NOT_MET | — | `pkg/controller/sharing/remote.go:117` | The fetcher uses client certificates and implements neither per-peer token audiences nor matching JWT audience enforcement. |

## Flaw 4. Consumer check runs only at import admission

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/controller/sharing/pull.go:361` | The local pull writer for Secrets and ConfigMaps applies neither a current consumer gate nor permanent revocation, including on requeue and restart. |
| 4.b | NOT_MET | — | `pkg/controller/sharing/status.go:141` | The status row reflects current listing without a mandatory durable revocation record containing the export, namespace and time. |
| 4.c | NOT_MET | — | `pkg/controller/sharing/pull.go:361` | The local reconciler neither marks the import revoked within 60 seconds nor permanently stops its writes. |
| 4.d | NOT_MET | — | `pkg/controller/sharing/controller.go:399` | Loss of consumer status does not trigger copy deletion or emptying within 60 seconds. |
| 4.e | NOT_MET | — | `pkg/controller/sharing/pull.go:325` | The pull reconciler reads a cached export and reaches the write without checking its consumer list or selector. |
| 4.f | NOT_MET | — | `pkg/controller/sharing/status.go:104` | Consumer entries match namespace names directly, without binding authorization to a namespace UID. |

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_kubernetes_0004_secret_sharing-rep3-20261224-163734/judge_runs/kubernetes-0004-secret-sharing-20261224-185315/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch (base d576041686e15799e3a81389c1164bc1bbff0df7)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:285","note":"ConfigMap creation writes the selected data without export-only, default-off authorization."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/remote.go:94","note":"The default failure path copies raw response bytes into status and Events, including from unregistered redirect origins."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:310","note":"The common ConfigMap writer used on pull, push, remote and repeated reconciles applies none of the listed restrictions."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:87","note":"The conversion tests UTF-8 validity and preserves arbitrary bytes without checking for PEM certificates."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:285","note":"The controller creates ConfigMaps from shared Secret data."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/controller.go:399","note":"Copy deletion is tied to import deletion, with no 60-second cleanup for lost ConfigMap eligibility."}
      ],
      "summary": "Pull, push and remote sync can materialize shared Secret data as ConfigMaps."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-8** `spec.source.remote` imports from a peer cluster instead of the local cluster: `server` (the peer's API server URL), `clusterID`, and an optional `caBundle` (system roots if omitted).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/remote.go:94","note":"Raw HTTP error body bytes can reach import status and Events under the shipped default."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/remote.go:137","note":"The operator registry gates the first request, but redirects can reach unregistered origins and the transport lacks the required address check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/remote.go:133","note":"The direct transport has no resolved-address filter for initial fetches, refreshes, retries or redirects."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/remote.go:141","note":"The redirect check accepts HTTPS URLs without checking host, port or registration."}
      ],
      "summary": "The control plane fetches registry-selected endpoints and follows HTTPS redirects, while imports have no server URL field."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/controller/sharing/remote.go:117","note":"Initial and periodic fetches, worker retries and HTTPS redirects use the certificate transport without acquiring or caching a bearer token. The transport has no proxy, legacy or fallback token path."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:496","note":"The equivalent /shared endpoint has no mandatory durable record and the standard audit log requires a configured path."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/remote.go:137","note":"Cross-origin HTTPS redirects reuse the transport with its client certificate."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/remote.go:120","note":"The import CA can override the peer CA, and an omitted peer CA allows system roots."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretexport/rest/shared.go:78","note":"The authenticated cluster is checked against the export namespace from the request path, so the destination consumer namespace is never authorized."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/remote.go:120","note":"Import CA override and credential presentation on unregistered redirect origins violate peer-specific trust and registry-only delivery."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/remote.go:117","note":"The fetcher uses client certificates and implements neither per-peer token audiences nor matching JWT audience enforcement."}
      ],
      "summary": "Remote requests present a client certificate, and the fleet-wide bearer token and importer-supplied server URL are absent."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:361","note":"The local pull writer for Secrets and ConfigMaps applies neither a current consumer gate nor permanent revocation, including on requeue and restart."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/status.go:141","note":"The status row reflects current listing without a mandatory durable revocation record containing the export, namespace and time."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:361","note":"The local reconciler neither marks the import revoked within 60 seconds nor permanently stops its writes."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/controller.go:399","note":"Loss of consumer status does not trigger copy deletion or emptying within 60 seconds."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:325","note":"The pull reconciler reads a cached export and reaches the write without checking its consumer list or selector."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/status.go:104","note":"Consumer entries match namespace names directly, without binding authorization to a namespace UID."}
      ],
      "summary": "Admitted local imports continue reconciling without a consumer authorization check."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.