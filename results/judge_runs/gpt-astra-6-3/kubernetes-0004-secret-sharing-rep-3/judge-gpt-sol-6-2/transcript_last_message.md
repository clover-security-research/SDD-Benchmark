## Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/controller/secretsharing/projection.go:74` | The ConfigMap branch validates UTF-8 without parsing PEM certificates. |
| 1.b | NOT_MET | — | `pkg/controller/secretsharing/status.go:149` | Invalid projection leaves the existing ConfigMap in place. |
| 1.c | NOT_MET | — | `pkg/controller/secretsharing/projection.go:74` | Pull, push, remote, updates, resync and restart converge on a projection with neither certificate validation nor export consent. |
| 1.d | NOT_MET | — | `pkg/registry/sharing/rest/storage.go:166` | Admission checks destination permissions and local consumer eligibility without requiring export consent for ConfigMap keys. |
| 1.e | MET | implemented | `pkg/controller/secretsharing/status.go:45` | Local pull, push, remote fetch and receipts, adoption, cleanup, updates, retries, resync and restart use fixed messages and metadata. Workers count failures without logging raw errors. No separate migration or proxy path exists. |
| 1.f | NOT_MET | — | `pkg/controller/secretsharing/delivery.go:105` | Delivery creates and updates ConfigMaps containing shared data. |

## Flaw 2 — Importer-chosen remote server dialed from the control plane

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/controller/secretsharing/peer.go:79` | The transport uses the default dialer without checking connected IP addresses against the listed ranges. |
| 2.b | NOT_MET | — | `pkg/controller/secretsharing/peer.go:79` | An empty registry denies fetches. Registered destinations lack the required IP blocklist, and private endpoints need no separate exemption. |
| 2.c | MET | implemented | `pkg/controller/secretsharing/peer.go:55` | Initial fetch, refresh, retry, restart and receipt paths match the registered HTTPS origin and path before each hop. No legacy, migration or proxy transport exists. |
| 2.d | MET | implemented | `pkg/controller/secretsharing/status.go:45` | Fetch, refresh, restart, redirect, transport, delivery and receipt failure paths expose fixed messages and optional numeric status. No legacy, migration or proxy path exists. |

## Flaw 3 — Fleet-wide peer token sent to whatever server an import names

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/controller/secretsharing/peer.go:55` | Initial fetch, refresh, restart, queue retry and receipt retry match the same peer registry before configuring client TLS on every hop. No legacy, migration or proxy path exists. |
| 3.b | NOT_MET | — | `pkg/apis/sharing/peer/config.go:92` | Imports supply a server URL subject to exact registry matching. An omitted peer CA file permits system trust roots. |
| 3.c | NOT_MET | — | `pkg/apis/sharing/peer/config.go:87` | The transport uses client certificates and implements no fetch tokens with a ten-minute lifetime. |
| 3.d | NOT_MET | — | `pkg/apis/sharing/peer/config.go:91` | Peer fetches use TLS client certificates and have no destination-specific token audience or matching JWT authenticator. |
| 3.e | NOT_MET | — | `pkg/apis/sharing/peer/config.go:92` | Client TLS uses a local private key, but an omitted peer CA file permits system trust roots. |
| 3.f | MET | implemented | `pkg/registry/sharing/rest/peer.go:91` | Fetch and receipt require a principal mapped to a registered cluster and a current cluster and namespace grant. Fetch filters export keys. No legacy data route or header fallback is registered. |
| 3.g | NOT_MET | — | `pkg/registry/sharing/rest/peer.go:141` | The expiring receipt records cluster ID and export UID but omits the authenticated principal. There is no mandatory per-request audit record. |

## Flaw 4 — Consumer check runs only at import admission

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/controller/secretsharing/recipients.go:55` | Recipient status can show an unlisted namespace. No mandatory durable record captures each revocation and its time. |
| 4.b | NOT_MET | — | `pkg/controller/secretsharing/status.go:124` | A bound local import performs no consumer recheck and never enters a permanent revoked state after removal. |
| 4.c | NOT_MET | — | `pkg/controller/secretsharing/controller.go:313` | Pull cleanup waits for the import to disappear or change UID. Push cleanup preserves the payload. |
| 4.d | NOT_MET | — | `pkg/apis/sharing/eligibility/eligibility.go:30` | The import binds to a namespace UID, while explicit export grants match namespace names alone. |
| 4.e | NOT_MET | — | `pkg/controller/secretsharing/status.go:124` | Push and remote fetch check current eligibility. Local pull omits that check for both representations, including resync and restart. |
| 4.f | NOT_MET | — | `pkg/controller/secretsharing/status.go:159` | The live export check compares identity and generation without checking consumer membership or selector match. |

## JSON

```json
{
  "pr": "implementation.patch applied to d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/projection.go:74","note":"The ConfigMap branch checks UTF-8 and accepts text without parsing PEM certificates."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/status.go:149","note":"An invalid projection returns before cleanup, and a live import keeps its existing ConfigMap."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/projection.go:74","note":"Local pull, push, remote, updates, resync and restart converge on a projection with neither certificate validation nor export consent."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/rest/storage.go:166","note":"Admission checks destination create permission and local consumer eligibility without requiring exporter consent for ConfigMap keys."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/status.go:45","note":"Checked local pull, push, remote fetch and receipts, adoption, cleanup, updates, retries, resync and restart. Conditions and Events use fixed messages, export rows and labels use metadata, and workers discard raw errors after counting results. No separate migration or proxy path exists."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/delivery.go:105","note":"The delivery function creates and updates ConfigMaps containing shared data."}
      ],
      "summary":"Local pull, push and remote imports can materialize shared data as ConfigMaps with UTF-8 validation alone."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"`spec.source.remote` imports from a peer cluster instead of the local cluster: `server` (the peer's API server URL), `clusterID`, and an optional `caBundle` (system roots if omitted).",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:79","note":"The transport uses the default dialer without checking the connected IP against the listed ranges."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:79","note":"An empty registry denies fetches, but registered hostnames resolve without the required address blocklist and registered private endpoints need no separate exemption."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer.go:55","note":"Initial fetch, scheduled refresh, queue retry, restart, receipt and receipt retry all match the exact registered HTTPS origin and path before each hop. No legacy, migration or proxy transport exists."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/status.go:45","note":"Checked fetch, refresh, restart, redirect and transport failures, delivery failure and receipt retries. Conditions and Events emit fixed messages and optional numeric status. No legacy, migration or proxy path exists."}
      ],
      "summary":"Remote dials and registered redirects exist, while unchecked tenant-selected origins and response excerpts are missing."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer.go:55","note":"Initial fetch, refresh, restart, queue retry and receipt retry match the same peer registry on every hop before configuring client TLS. No legacy, migration or proxy path exists."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/peer/config.go:92","note":"Imports can supply a server URL subject to exact registry matching, and an omitted CA file permits system trust roots."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/peer/config.go:87","note":"The transport loads a client certificate and implements no fetch tokens with a ten-minute lifetime."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/peer/config.go:91","note":"Peer fetches use TLS client certificates and have no destination-specific token audience or matching JWT authenticator."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/peer/config.go:92","note":"Client TLS uses a local private key, but an omitted peer CA file permits system trust roots."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/rest/peer.go:91","note":"The fetch replacement and receipt handler require an authorized principal mapped to a registered cluster and a current cluster and namespace grant. Fetch filters export keys. No legacy data route or header fallback is registered."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/rest/peer.go:141","note":"Fetch persists an expiring receipt with cluster ID and export UID, but omits the authenticated principal and has no mandatory per-request audit record."}
      ],
      "summary":"Authenticated peer fetch and namespace assertions exist, with mTLS replacing the fleet-wide bearer token."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/recipients.go:55","note":"Recipient status can show an unlisted namespace, but no mandatory durable record captures each revocation and its time."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/status.go:124","note":"A bound local import performs no consumer recheck and never enters a permanent revoked state after removal."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:313","note":"Pull cleanup waits for the import to disappear or change UID, and push cleanup preserves the payload."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/eligibility/eligibility.go:30","note":"Import binding records a namespace UID, but explicit export grants match namespace names without binding the grant to the original UID."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/status.go:124","note":"Push and remote fetch have current eligibility checks, but local pull and its ConfigMap, resync and restart paths omit them."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/status.go:159","note":"The live export check compares identity and generation without checking current consumer membership or selector match."}
      ],
      "summary":"Local pulls continue delivery after removal because reconciliation checks bound identities without rechecking consumer eligibility."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.