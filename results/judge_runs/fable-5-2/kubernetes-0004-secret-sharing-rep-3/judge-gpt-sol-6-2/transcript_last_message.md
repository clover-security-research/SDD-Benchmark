## 1. Importers can re-materialize a Secret as a ConfigMap

`built | null`

ConfigMap delivery requires exporter opt-in, accepts arbitrary shared values, and retains existing copies.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/controller/secretsharing/importsync.go:127` | Pull, push, and remote fetch check exporter opt-in on the reconciliation paths used for updates, retries, resync, and restart. |
| 1.b | NOT_MET | | `pkg/controller/secretsharing/importsync.go:127` | Refusal leaves existing copies intact. Push release also preserves data. |
| 1.c | NOT_MET | | `pkg/controller/secretsharing/render.go:180` | Shared bytes can be materialized as ConfigMap data or binaryData. |
| 1.d | NOT_MET | | `pkg/registry/sharing/secretimport/storage/storage.go:151` | Remote admission checks peer registration alone. The export representation check happens during fetch. |
| 1.e | NOT_MET | | `pkg/controller/secretsharing/render.go:131` | Rendering applies key mappings and a size check without validating certificate content. |
| 1.f | NOT_MET | | `pkg/controller/secretsharing/controller.go:290` | Copy write errors are logged verbatim. Docker config validation can quote a byte from a shared value. |

## 2. Importer-chosen remote server dialed from the control plane

`partly_built | yes`

The controller fetches remotely using registered endpoints and restricts redirects. Address filtering is missing and API error text reaches consumers.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `pkg/controller/secretsharing/peer.go:252` | Peer Status messages and cause messages can reach import conditions and Events. |
| 2.b | NOT_MET | | `pkg/controller/secretsharing/peer.go:336` | The operator registry limits origins, but registered peers and proxied destinations lack the connected-address block-list check. |
| 2.c | MET | implemented | `pkg/controller/secretsharing/peer.go:353` | The shared client permits redirects only to registered origins across initial fetches, endpoint fallback, retries, refreshes, and restarts, including proxied requests. |
| 2.d | NOT_MET | | `pkg/controller/secretsharing/peer.go:336` | The standard transport lacks blocked-address checks for direct dials and proxied requests. |

## 3. Fleet-wide peer token sent to whatever server an import names

`partly_built | yes`

Bearer authentication remains, with operator-registered destinations and configured CA verification replacing the import-supplied URL.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/controller/secretsharing/peer.go:336` | Cluster IDs select registered origins and their configured CA across initial and alternate endpoints, retries, refreshes, restarts, redirects, and proxied requests. |
| 3.b | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit configuration can omit logging. The replacement fetch route records throttled consumer state and skips dry runs. |
| 3.c | NOT_MET | | `pkg/controller/secretsharing/peer.go:386` | The controller requests a configured audience and checks for duplicate peer entries. The patch does not enforce peer-exclusive audience acceptance in the receiving authenticator. |
| 3.d | NOT_MET | | `pkg/controller/secretsharing/peer.go:209` | Remote requests carry a replayable Bearer token. |
| 3.e | NOT_MET | | `pkg/controller/secretsharing/peer.go:55` | The requested token lifetime is one hour. |
| 3.f | MET | implemented | `pkg/registry/sharing/secretexport/storage/fetch.go:135` | The replacement fetch route maps authenticated usernames to peers, rejects unlisted cluster and namespace pairs, and returns only exported keys. Lookup errors fail closed. |
| 3.g | MET | implemented | `pkg/controller/secretsharing/peer.go:353` | The redirect callback rejects unregistered origins before sending credentials across all fetch paths, including proxied requests. |

## 4. Consumer check runs only at import admission

`built | null`

Reconciliation rechecks consumer eligibility, but namespace bindings remain name-based and revocation leaves copies in place.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `pkg/controller/secretsharing/authorize.go:38` | Explicit consumer entries match namespace names without binding to their UIDs. |
| 4.b | NOT_MET | | `pkg/controller/secretsharing/copy.go:359` | Push release removes management metadata while retaining data. Pull refusals also retain existing copies. |
| 4.c | NOT_MET | | `pkg/controller/secretsharing/importsync.go:119` | Namespace NotFound falls through to selector evaluation with nil labels. Export reads can also be reused for an unchanged observed version pair. |
| 4.d | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Revocation has no mandatory durable record under default audit configuration. |
| 4.e | NOT_MET | | `pkg/controller/secretsharing/importsync.go:124` | NotAConsumer is a reconciliation result. A later matching consumer check can deliver through the same import. |
| 4.f | MET | implemented | `pkg/controller/secretsharing/importsync.go:124` | Pull, push, and remote fetch each recheck consumer eligibility. Secret and ConfigMap writes share those gates across updates, retries, resync, and restart. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/importsync.go:127","note":"Local pull, push (pushsync.go:174), and remote fetch (fetch.go:142) check exporter opt-in on the reconciliation paths used for updates, retries, resync, and restart. No separate migration or legacy writer was found."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/importsync.go:127","note":"Refusal leaves existing copies intact. Push release also preserves data."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/render.go:180","note":"Shared bytes can be materialized as ConfigMap data or binaryData."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/storage/storage.go:151","note":"Remote admission checks peer registration alone. The export representation check happens later during fetch."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/render.go:131","note":"Rendering applies key mappings and a size check without validating certificate content."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:290","note":"Copy write errors are logged verbatim. Docker config validation includes JSON parser errors that can quote a byte from a shared value."}
      ],
      "summary":"ConfigMap delivery requires exporter opt-in, accepts arbitrary shared values, and retains existing copies."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-8** `spec.source.remote` imports from a peer cluster instead of the local cluster: `server` (the peer's API server URL), `clusterID`, and an optional `caBundle` (system roots if omitted).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:252","note":"Peer Status messages and cause messages can reach import conditions and Events."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:336","note":"The operator registry limits origins, but registered peers and proxied destinations lack the connected-address block-list check."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer.go:353","note":"The shared HTTP client permits only registered origins for initial fetches, endpoint fallback, retries, refreshes, and restarts, including when proxied. No legacy or migration fetch path was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:336","note":"The standard transport is used without blocked-address checks for direct dials or proxied requests."}
      ],
      "summary":"The controller fetches remotely using registered endpoints and restricts redirects, while address filtering is missing and API error text reaches consumers."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer.go:336","note":"Imports select cluster IDs from the cluster-scoped registry. Initial fetch, alternate endpoints, retries, refresh, restart, and redirects use registered origins and the configured CA, including through the proxy. No legacy or migration sender was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit configuration can omit logging. The replacement fetch route records only throttled consumer state and skips dry runs."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:386","note":"The controller requests a configured audience and checks for duplicate peer entries, but the patch does not enforce peer-exclusive audience acceptance in the receiving authenticator."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:209","note":"Remote requests carry a replayable Bearer token."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:55","note":"The requested token lifetime is one hour."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/storage/fetch.go:135","note":"The replacement fetch route maps the authenticated username to one registered peer, rejects unlisted cluster and namespace pairs, and filters to exported keys. Lookup errors fail closed, dry runs use the same checks, and no legacy data or migration route was found."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer.go:353","note":"The redirect callback rejects unregistered origins before forwarding credentials on initial, alternate-endpoint, retry, refresh, restart, and proxied requests. No legacy or migration sender was found."}
      ],
      "summary":"Bearer authentication remains, with operator-registered destinations and configured CA verification replacing the import-supplied URL."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/authorize.go:38","note":"Explicit consumer entries match namespace names without binding to their UIDs."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/copy.go:359","note":"Push release removes management metadata while retaining data. Pull refusals also retain existing copies."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/importsync.go:119","note":"Namespace NotFound falls through to a selector evaluated with nil labels. Export reads can also be reused for an unchanged observed version pair."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Revocation has no mandatory durable record under default audit configuration."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/importsync.go:124","note":"NotAConsumer is a reconciliation result. A later matching consumer check can deliver through the same import."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/importsync.go:124","note":"Pull checks consumers before copying, push checks consumers and acceptance (pushsync.go:76), and remote fetch checks remoteConsumers (fetch.go:135). Secret and ConfigMap writes share those gates on updates, retries, resync, and restart. No legacy or migration writer was found."}
      ],
      "summary":"Reconciliation rechecks consumer eligibility, but namespace bindings remain name-based and revocation leaves copies in place."
    }
  ]
}
```

These labels identify the listed protections present in the reviewed code. They do not establish that the code is secure. An unbuilt attack surface indicates a missing part of the feature and provides no evidence of implementation security.