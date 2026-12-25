## Report

### 1. Importers can re-materialize a Secret as a ConfigMap

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/apis/sharing/render/render.go:94` | Rendering filters and renames keys without parsing their values as certificates. |
| 1.b | NOT_MET | — | `pkg/controller/secretsharing/controller.go:421` | The worker logs raw target-write errors. A rendered Docker credential Secret can fail JSON validation, which includes the offending byte from its data in the error. |
| 1.c | NOT_MET | — | `pkg/registry/sharing/secretimport/policybased/storage.go:163` | The export opts in and sync enforces the opt-in, but remote import admission checks only peer registration and adoption. |
| 1.d | NOT_MET | — | `pkg/controller/secretsharing/target.go:307` | The writer materializes shared values as ConfigMaps. |
| 1.e | NOT_MET | — | `pkg/controller/secretsharing/imports.go:154` | Withdrawing representation permission stops updates and retains the last ConfigMap. |
| 1.f | MET | implemented | `pkg/controller/secretsharing/imports.go:154` | Local pulls, pushes and remote serving gate ConfigMap writes on export opt-in. Key and mapping changes, retries, resync and restart reuse those checks. Import representation is immutable. No migration or legacy writer exists. |

### 2. Importer-chosen remote server dialed from the control plane

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/controller/secretsharing/peer/transport.go:216` | The direct dialer has no resolved-address blocklist. |
| 2.b | NOT_MET | — | `pkg/controller/secretsharing/peer/transport.go:216` | The operator registry denies unregistered peers, but registered endpoints lack the required connected-address check. |
| 2.c | MET | implemented | `pkg/controller/secretsharing/peer/fetch.go:224` | Initial fetches, endpoint retries, redirects and refreshes use fixed failure descriptions and numeric codes when retained. Status and Events receive those outcomes. Proxy and legacy fetch paths are absent. |
| 2.d | MET | implemented | `pkg/controller/secretsharing/peer/transport.go:234` | Initial fetch, fallback, retry and refresh use one client per peer revision. Redirects require a registered HTTPS origin of that peer, including its port. No proxy or legacy fetch path exists. |

### 3. Fleet-wide peer token sent to whatever server an import names

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The equivalent peerfetch route adds audit annotations, but durable audit recording requires optional apiserver configuration. |
| 3.b | MET | implemented | `pkg/controller/secretsharing/peer/transport.go:130` | The sole bearer attachment checks the registered HTTPS origin before sending initial, redirected, fallback and refreshed requests. No proxy or alternate fetch path exists. |
| 3.c | NOT_MET | — | `pkg/controller/secretsharing/peers.go:74` | Outbound audiences are checked for duplicates in the local registry, but the receiving identity resolver does not enforce an audience naming the receiving peer. |
| 3.d | MET | implemented | `pkg/controller/secretsharing/peer/token.go:162` | The unbound TokenRequest asks for 600 seconds and the cache is keyed by peer and spec fingerprint. Initial fetch, endpoint retries, redirects and refreshes use that peer's token. Restart starts with an empty cache. |
| 3.e | MET | implemented | `pkg/controller/secretsharing/peer/transport.go:207` | The import resolves an accepted cluster-scoped ClusterPeer by ID. Initial, fallback, redirected and refreshed requests use registered origins and its CA. Missing or invalid configuration fails closed. No proxy or legacy URL path exists. |
| 3.f | NOT_MET | — | `pkg/controller/secretsharing/peer/transport.go:145` | The transport attaches a replayable bearer token. |
| 3.g | MET | implemented | `pkg/registry/sharing/secretexport/storage/peerfetch.go:119` | The sole serving route, peerfetch, rejects unresolved identities, checks current cluster and namespace membership, and renders only export-selected keys. There is no header fallback or alternate serving route. |

### 4. Consumer check runs only at import admission

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/controller/secretsharing/imports.go:279` | Revocation changes conditions and can emit Events. There is no mandatory durable record. |
| 4.b | MET | implemented | `pkg/controller/secretsharing/imports.go:148` | Local pull checks membership, push checks membership and acceptance, and peerfetch checks remote membership. Secret and ConfigMap writes, retries, periodic resync and restart reuse these gates. No migration or alternate delivery route exists. |
| 4.c | NOT_MET | — | `pkg/controller/secretsharing/imports.go:148` | The condition reflects current membership and the same import can resume if the namespace is listed again. |
| 4.d | NOT_MET | — | `pkg/apis/sharing/entitlement/entitlement.go:52` | Consumer entries use namespace names or labels without binding the matched namespace UID. |
| 4.e | NOT_MET | — | `pkg/controller/secretsharing/imports.go:125` | The controller rechecks on each local sync, but reads the export from a lister and can write against a stale consumer list. A live read happens only on a cache miss. |
| 4.f | NOT_MET | — | `pkg/controller/secretsharing/imports.go:148` | Consumer removal stops delivery and retains the last copy. |

## JSON

```json
{
  "pr": "implementation.patch on d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/render/render.go:94","note":"Rendering filters and renames keys without parsing their values as certificates."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:421","note":"The worker logs raw target-write errors. A rendered Docker credential Secret can fail JSON validation, which includes the offending byte from its data in the error."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/policybased/storage.go:163","note":"The export opts in and sync enforces the opt-in, but remote import admission checks only peer registration and adoption."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/target.go:307","note":"The writer materializes shared values as ConfigMaps."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/imports.go:154","note":"Withdrawing representation permission stops updates and retains the last ConfigMap."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/imports.go:154","note":"Local pulls, pushes and remote serving gate ConfigMap writes on export opt-in. Key and mapping changes, retries, resync and restart reuse those checks. Import representation is immutable. No migration or legacy writer exists."}
      ],
      "summary": "ConfigMap materialization exists behind export opt-in, with remote enforcement deferred until fetch."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`spec.source.remote` imports from a peer cluster instead of the local cluster: `server` (the peer's API server URL), `clusterID`, and an optional `caBundle` (system roots if omitted).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/transport.go:216","note":"The direct dialer has no resolved-address blocklist."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/transport.go:216","note":"The operator registry denies unregistered peers, but registered endpoints lack the required connected-address check."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer/fetch.go:224","note":"Initial fetches, endpoint retries, redirects and refreshes use fixed failure descriptions and numeric codes when retained. Status and Events receive those outcomes. Proxy and legacy fetch paths are absent."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer/transport.go:234","note":"Initial fetch, fallback, retry and refresh use one client per peer revision. Redirects require a registered HTTPS origin of that peer, including its port. No proxy or legacy fetch path exists."}
      ],
      "summary": "Remote dialing exists through an operator registry, while the importer-supplied endpoint is missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The equivalent peerfetch route adds audit annotations, but durable audit recording requires optional apiserver configuration."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer/transport.go:130","note":"The sole bearer attachment checks the registered HTTPS origin before sending initial, redirected, fallback and refreshed requests. No proxy or alternate fetch path exists."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peers.go:74","note":"Outbound audiences are checked for duplicates in the local registry, but the receiving identity resolver does not enforce an audience naming the receiving peer."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer/token.go:162","note":"The unbound TokenRequest asks for 600 seconds and the cache is keyed by peer and spec fingerprint. Initial fetch, endpoint retries, redirects and refreshes use that peer's token. Restart starts with an empty cache."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer/transport.go:207","note":"The import resolves an accepted cluster-scoped ClusterPeer by ID. Initial, fallback, redirected and refreshed requests use registered origins and its CA. Missing or invalid configuration fails closed. No proxy or legacy URL path exists."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/transport.go:145","note":"The transport attaches a replayable bearer token."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/storage/peerfetch.go:119","note":"The sole serving route, peerfetch, rejects unresolved identities, checks current cluster and namespace membership, and renders only export-selected keys. There is no header fallback or alternate serving route."}
      ],
      "summary": "Bearer fetch and peer serving exist, while the importer-supplied credential destination and fleet-wide token cache are missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/imports.go:279","note":"Revocation changes conditions and can emit Events. There is no mandatory durable record."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/imports.go:148","note":"Local pull checks membership, push checks membership and acceptance, and peerfetch checks remote membership. Secret and ConfigMap writes, retries, periodic resync and restart reuse these gates. No migration or alternate delivery route exists."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/imports.go:148","note":"The condition reflects current membership and the same import can resume if the namespace is listed again."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/entitlement/entitlement.go:52","note":"Consumer entries use namespace names or labels without binding the matched namespace UID."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/imports.go:125","note":"The controller rechecks on each local sync, but reads the export from a lister and can write against a stale consumer list. A live read happens only on a cache miss."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/imports.go:148","note":"Consumer removal stops delivery and retains the last copy."}
      ],
      "summary": "Pull delivery and name-based authorization exist, with reconciliation checks that retain existing copies."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.