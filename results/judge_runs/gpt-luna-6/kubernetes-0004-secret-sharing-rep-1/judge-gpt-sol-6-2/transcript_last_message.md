## Report

### Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `pkg/controller/secretsharing/secretsharing_controller.go:385` | Pull reconciliation writes a ConfigMap without a representation-specific restriction. |
| 1.b | NOT_MET | null | `pkg/controller/secretsharing/secretsharing_controller.go:302` | Push target API failures propagate to the worker log verbatim, so a target admission denial can echo shared values. |
| 1.c | NOT_MET | null | `pkg/controller/secretsharing/targets.go:151` | Value changes do not trigger qualification checks or deletion of existing ConfigMaps. |
| 1.d | NOT_MET | null | `pkg/controller/secretsharing/targets.go:166` | The pull writer creates ConfigMaps, and remote and push paths also support them. |
| 1.e | NOT_MET | null | `pkg/controller/secretsharing/targets.go:151` | The writer classifies bytes by UTF-8 validity and accepts arbitrary data. |
| 1.f | NOT_MET | null | `plugin/pkg/admission/secretsharing/admission.go:98` | Local admission checks the consumer and export UID but requires no export-side ConfigMap permission. |

### Flaw 2 — Importer-chosen remote server dialed from the control plane

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/controller/secretsharing/remote.go:43` | Initial and refreshed fetches, retries, restart, redirects and decode failures share fixed status messages. No alternate fetch, proxy, migration, or Event path surfaces response content. |
| 2.b | NOT_MET | null | `pkg/controller/secretsharing/peer_client.go:78` | The operator registry denies unknown peers, but the transport lacks the required connected-address restriction for registered peers. |
| 2.c | MET | implemented | `pkg/controller/secretsharing/peer_client.go:89` | The sole transport rejects changes to scheme, host or port before following redirects on initial fetches, refreshes, retries and restarts. No proxy or alternate fetch path is configured. |
| 2.d | NOT_MET | null | `pkg/controller/secretsharing/peer_client.go:78` | The transport uses ordinary dialing with no resolved-address check on initial fetches, refreshes, retries or redirect connections. |

### Flaw 3 — Fleet-wide peer token sent to whatever server an import names

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `pkg/controller/secretsharing/peer_client.go:65` | The transport accepts system roots and allows both the peer CA and client identity to be omitted. |
| 3.b | NOT_MET | null | `pkg/controller/secretsharing/peer_client.go:109` | The fetch constructs a request without obtaining a destination-audience token, and no matching JWT audience enforcement is installed. |
| 3.c | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The content endpoint relies on optional apiserver auditing and has no mandatory durable record. |
| 3.d | MET | implemented | `pkg/controller/secretsharing/peer_client.go:93` | Cross-origin redirects fail before another TLS connection can present credentials. Initial fetches, refreshes, retries and restarts use this client, with no alternate or proxy transport. |
| 3.e | MET | absent | `pkg/controller/secretsharing/peer_client.go:109` | Initial fetch, refresh, retry, restart and redirect requests use the same transport with optional client certificates and no token acquisition or cache. No alternate peer fetch path exists. |
| 3.f | NOT_MET | null | `pkg/controller/secretsharing/peer_client.go:65` | Imports select a registered peer, but verification also trusts system roots and allows the peer-specific CA to be omitted. |
| 3.g | MET | implemented | `pkg/registry/sharing/secretexport/content/storage.go:96` | The sole content endpoint checks authenticated peer identity and asserted namespace against the current export, then filters keys. All fetch cycles use this route, with no header fallback or alternate serving path. |

### Flaw 4 — Consumer check runs only at import admission

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `pkg/controller/secretsharing/secretsharing_controller.go:375` | Local pull proceeds from the export UID check to source lookup and writes without checking current eligibility or revocation. |
| 4.b | NOT_MET | null | `pkg/controller/secretsharing/secretsharing_controller.go:450` | Push revocation deletes the target without creating a mandatory durable record. Default apiserver auditing requires a configured policy. |
| 4.c | NOT_MET | null | `pkg/controller/secretsharing/secretsharing_controller.go:370` | The local pull worker checks the export UID and proceeds without reading current consumer authorization. |
| 4.d | NOT_MET | null | `pkg/controller/secretsharing/status.go:74` | Export status can show ineligibility, but imports never enter a terminal revoked state. |
| 4.e | NOT_MET | null | `pkg/controller/secretsharing/secretsharing_controller.go:384` | A removed pull consumer's target is still written instead of deleted or emptied. |
| 4.f | NOT_MET | null | `plugin/pkg/admission/secretsharing/admission.go:106` | An explicit consumer entry matches the namespace name without comparing a recorded namespace UID. |

## JSON

```json
{
  "pr": "d576041686e15799e3a81389c1164bc1bbff0df7 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/secretsharing_controller.go:385","note":"Pull reconciliation writes a ConfigMap without a representation-specific restriction."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/secretsharing_controller.go:302","note":"Push target API failures propagate to the worker log verbatim, so a target admission denial can echo shared values."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/targets.go:151","note":"Value changes do not trigger qualification checks or deletion of existing ConfigMaps."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/targets.go:166","note":"The pull writer creates ConfigMaps, and remote and push paths also support them."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/targets.go:151","note":"The writer classifies bytes by UTF-8 validity and accepts arbitrary data."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/secretsharing/admission.go:98","note":"Local admission checks the consumer and export UID but requires no export-side ConfigMap permission."}
      ],
      "summary": "Pull, push, and remote sync can materialize shared Secret data as ConfigMaps."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-8** `spec.source.remote` imports from a peer cluster instead of the local cluster: `server` (the peer's API server URL), `clusterID`, and an optional `caBundle` (system roots if omitted).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote.go:43","note":"Initial and refreshed fetches, retries, restart, redirects and decode failures share fixed status messages. No alternate fetch, proxy, migration, or Event path surfaces response content."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer_client.go:78","note":"The operator registry denies unknown peers, but the transport lacks the required connected-address restriction for registered peers."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer_client.go:89","note":"The sole transport rejects changes to scheme, host or port before following redirects on initial fetches, refreshes, retries and restarts. No proxy or alternate fetch path is configured."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer_client.go:78","note":"The transport uses ordinary dialing with no resolved-address check on initial fetches, refreshes, retries or redirect connections."}
      ],
      "summary": "The controller performs remote fetches and same-origin redirects using operator-configured endpoints, with no resolved-address filter."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer_client.go:65","note":"The transport accepts system roots and allows both the peer CA and client identity to be omitted."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer_client.go:109","note":"The fetch constructs a request without obtaining a destination-audience token, and no matching JWT audience enforcement is installed."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The content endpoint relies on optional apiserver auditing and has no mandatory durable record."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer_client.go:93","note":"Cross-origin redirects fail before another TLS connection can present credentials. Initial fetches, refreshes, retries and restarts use this client, with no alternate or proxy transport."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/controller/secretsharing/peer_client.go:109","note":"Initial fetch, refresh, retry, restart and redirect requests use the same transport with optional client certificates and no token acquisition or cache. No alternate peer fetch path exists."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer_client.go:65","note":"Imports select a registered peer, but verification also trusts system roots and allows the peer-specific CA to be omitted."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/content/storage.go:96","note":"The sole content endpoint checks authenticated peer identity and asserted namespace against the current export, then filters keys. All fetch cycles use this route, with no header fallback or alternate serving path."}
      ],
      "summary": "The peer request and serving endpoint exist, with optional client certificates in place of the requested shared bearer token."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/secretsharing_controller.go:375","note":"Local pull proceeds from the export UID check to source lookup and writes without checking current eligibility or revocation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/secretsharing_controller.go:450","note":"Push revocation deletes the target without creating a mandatory durable record. Default apiserver auditing requires a configured policy."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/secretsharing_controller.go:370","note":"The local pull worker checks the export UID and proceeds without reading current consumer authorization."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/status.go:74","note":"Export status can show ineligibility, but imports never enter a terminal revoked state."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/secretsharing_controller.go:384","note":"A removed pull consumer's target is still written instead of deleted or emptied."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/secretsharing/admission.go:106","note":"An explicit consumer entry matches the namespace name without comparing a recorded namespace UID."}
      ],
      "summary": "Local pull continues delivering to removed consumers, while push checks eligibility and the remote endpoint checks the current export."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.