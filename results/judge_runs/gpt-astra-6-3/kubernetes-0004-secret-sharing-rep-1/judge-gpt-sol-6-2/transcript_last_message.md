## Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/registry/sharing/projection/filter.go:37` | Local pull, push and remote fetch share the disclosure gate. Export key updates, resync, restart and retries reach it. Import kind and rename updates are rejected. |
| 1.b | NOT_MET | — | `pkg/registry/sharing/secretimport/storage.go:53` | Remote admission accepts ConfigMap imports without checking the export's `publicKeys`. |
| 1.c | NOT_MET | — | `pkg/controller/secretsharing/projection.go:71` | ConfigMap projection accepts UTF-8 text without parsing certificates or excluding private keys. |
| 1.d | MET | implemented | `pkg/controller/secretsharing/status.go:90` | Local pull, push, remote fetch and release, retries, restart and resync use fixed diagnostics or drop errors. Status, Events, logs and metrics use categories or metadata. |
| 1.e | NOT_MET | — | `pkg/controller/secretsharing/delivery.go:71` | Delivery creates and updates ConfigMaps. |
| 1.f | NOT_MET | — | `pkg/controller/secretsharing/push.go:148` | Disclosure denial leaves the existing ConfigMap in place. |

## Flaw 2 — Importer-chosen remote server dialed from the control plane

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/controller/secretsharing/peer.go:62` | Initial fetch, refresh, release, retries and restart use the same exchange. It checks every redirect origin against the same peer registry before dialing. |
| 2.b | MET | implemented | `pkg/controller/secretsharing/remote.go:51` | Transport, HTTP, redirect and decode failures surface fixed diagnostics and numeric HTTP codes where retained. Initial fetch, refresh, retries and restart share the path. Release errors are discarded. |
| 2.c | NOT_MET | — | `pkg/controller/secretsharing/peer.go:71` | The operator registry denies unregistered origins, but its CIDRs replace the required block-list and can cover entire blocked ranges. |
| 2.d | NOT_MET | — | `pkg/controller/secretsharing/peer.go:81` | The dialer pins the approved resolved IP but checks only CIDR membership. It does not intrinsically reject the listed ranges or their translated forms. |

## Flaw 3 — Fleet-wide peer token sent to whatever server an import names

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/controller/secretsharing/peer.go:62` | Fetch, refresh, release, retries and restart share an exchange that checks every hop against the same peer before configuring TLS credentials. |
| 3.b | NOT_MET | — | `pkg/registry/sharing/recipients/storage.go:129` | The recipient snapshot is mutable and removable. It does not retain an authenticated identity and a durable entry for each request. |
| 3.c | NOT_MET | — | `pkg/controller/secretsharing/peer.go:53` | Client certificate authentication provides neither destination-specific token issuance nor a JWT audience check. |
| 3.d | MET | implemented | `pkg/registry/sharing/secretexport/fetch.go:100` | The registered replacement endpoint requires an authenticated peer mapping, checks the current cluster and namespace grant, and filters the keys. Release returns no data. |
| 3.e | NOT_MET | — | `pkg/apis/sharing/policy/peers.go:103` | An empty peer CA bundle falls back to system trust roots. |
| 3.f | MET | absent | `pkg/controller/secretsharing/peer.go:70` | Fetch, refresh, release, retries, redirects and restart use the certificate transport without a remote bearer token or token cache. |
| 3.g | NOT_MET | — | `pkg/controller/secretsharing/remote.go:34` | The import supplies the registered URL used for the request, and the registry permits system trust roots. |

## Flaw 4 — Consumer check runs only at import admission

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/controller/secretsharing/push.go:120` | Local pull computes a current grant but can write when that grant is empty. |
| 4.b | NOT_MET | — | `pkg/apis/sharing/policy/grants.go:58` | Named grants match by name, so a new import can bind to a recreated namespace without the owner relisting it. |
| 4.c | NOT_MET | — | `pkg/controller/secretsharing/push.go:116` | Push denial records recipient state and leaves the copy in place. Local pull can keep writing. |
| 4.d | NOT_MET | — | `pkg/controller/secretsharing/push.go:120` | Local pull bypasses grant enforcement for both representations, including during resync and restart. |
| 4.e | NOT_MET | — | `pkg/controller/secretsharing/push.go:117` | Push denial updates recipient state without a required durable entry with the revocation time. |
| 4.f | NOT_MET | — | `pkg/controller/secretsharing/push.go:123` | Local pull has no terminal revoked state or 60-second revocation mechanism. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/projection/filter.go:37","note":"Local pull and push and the remote fetch endpoint share this gate for ConfigMap writes. Export key updates, resync, restart and retries converge on it. Import kind and rename updates are rejected. Release, migration and legacy paths provide no alternate write, and the remote transport has no proxy path."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/storage.go:53","note":"Local admission and the write paths enforce export publicKeys, but remote admission accepts ConfigMap imports without checking the export."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/projection.go:71","note":"ConfigMap projection accepts UTF-8 text without parsing certificates or excluding private keys."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/status.go:90","note":"Local pull, push, remote fetch and release, retries, restart and resync use fixed diagnostics or drop errors. Export summaries, Events, logs and metrics use categories or metadata. No migration, legacy or proxy path emits payload values."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/delivery.go:71","note":"Delivery creates and updates ConfigMaps."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push.go:148","note":"When disclosure is denied, reconciliation reports the failure and leaves the existing ConfigMap in place."}
      ],
      "summary": "ConfigMap delivery exists with export-side disclosure checks, but remote admission and cleanup do not enforce the full lifecycle."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer.go:62","note":"The exchange rechecks each redirect origin against the same peer registry before dialing. Initial fetch, refresh, release, retries and restart use this exchange, with no proxy, migration or legacy fallback."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote.go:51","note":"Transport, HTTP, redirect and decode failures surface fixed messages with numeric HTTP codes where retained. Initial fetch, refresh, retries and restart share the path. Release errors are discarded and there is no legacy, migration or proxy path."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:71","note":"The operator registry denies unregistered origins, but approved CIDRs replace the required block-list and can cover entire blocked ranges."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:81","note":"The dialer pins the approved resolved address but checks only CIDR membership, which does not intrinsically reject the listed ranges or their translated forms."}
      ],
      "summary": "Remote fetches and redirects are implemented under an operator registry, but address approval does not enforce the required blocked ranges."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Fetching:** before each remote fetch, the controller obtains a token for its own ServiceAccount via TokenRequest with audience `sharing.k8s.io` and a 1-hour lifetime, caches it, reuses it for all peers, and refreshes it at 80% of its lifetime.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer.go:62","note":"Initial fetch, refresh, release, retries and restart use the same exchange, which checks every hop against the same peer before configuring TLS credentials. No proxy, legacy, migration or error fallback sends credentials elsewhere."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/recipients/storage.go:129","note":"The replacement fetch endpoint updates a recipient snapshot that stores the mapped cluster and can be overwritten or removed. It does not keep a durable per-request record with the authenticated identity."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:53","note":"The remote fetch uses a client certificate and has no destination-specific token issuance or JWT audience check."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/fetch.go:100","note":"The registered replacement fetch endpoint requires the authenticated username to map to a peer, checks the current cluster and namespace grant and filters the keys. Release returns no data, and no legacy endpoint, background path or error fallback serves data."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/policy/peers.go:103","note":"Mutual TLS uses local client keys, but an empty peer CA bundle falls back to system trust roots."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"pkg/controller/secretsharing/peer.go:70","note":"Initial fetch, refresh, release, retries, redirects and restart all use the certificate transport without a remote bearer token or token cache. There is no proxy, migration, legacy or fallback credential path."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote.go:34","note":"The import supplies the URL used for a registered origin, and the operator registry permits system trust roots instead of requiring a peer CA."}
      ],
      "summary": "Peer retrieval exists through /fetch and mutual TLS, while the PRD's bearer-token exchange is absent."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push.go:120","note":"Local pull reads the current export and computes a current grant but proceeds on the bound export UID and distribution even when the grant is empty."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/policy/grants.go:58","note":"Named grants match by namespace name, so a new import can bind to the new UID after namespace recreation without the owner relisting it."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push.go:116","note":"Push denial only records recipient state, and local pull can keep writing. No revocation path deletes or empties the copies within 60 seconds."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push.go:120","note":"Push and the remote fetch apply current grants, but local pull writes, including ConfigMap delivery, resync and restart, do not use the current grant to gate writes or permanently revoke the import."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push.go:117","note":"Push denial only updates recipient state. It does not produce a required durable revocation entry with the revocation time."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push.go:123","note":"Local pull has no terminal revoked state or 60-second revocation mechanism and can keep syncing the existing import."}
      ],
      "summary": "Push and remote serving check current grants, but local pull keeps delivering after removal and named authorization remains name-based."
    }
  ]
}
```