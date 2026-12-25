## Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugin/pkg/admission/secretsharing/admission.go:245` | Import admission does not enforce the export’s ConfigMap policy. |
| 1.b | NOT_MET | — | `pkg/controller/secretsharing/target.go:355` | The controller creates ConfigMap copies. |
| 1.c | MET | implemented | `pkg/apis/sharing/projection/projection.go:90` | Local pull, push, and the remote endpoint check the export policy during projection. Updates, restart, periodic remote refresh, and retries reuse those paths. |
| 1.d | NOT_MET | — | `pkg/apis/sharing/projection/projection.go:158` | The content check accepts UTF-8 text without requiring PEM certificates. |
| 1.e | MET | implemented | `pkg/controller/secretsharing/reasons.go:161` | Local, push, and remote diagnostics use metadata and classified errors. Shared client body logging is at V(8). |
| 1.f | NOT_MET | — | `pkg/controller/secretsharing/deliver.go:105` | Policy denial stops reconciliation and leaves the existing copy in place. |

## Flaw 2 — Importer-chosen remote server dialed from the control plane

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/controller/secretsharing/deliver.go:143` | A peer-provided `MissingKey` can reach the failure condition and Events. |
| 2.b | MET | implemented | `pkg/controller/secretsharing/remote/client.go:357` | Automatic redirects are disabled. Manual redirects use the same peer’s approved endpoints. |
| 2.c | NOT_MET | — | `pkg/controller/secretsharing/remote/client.go:144` | The registry denies unknown peers, but approved peers are dialed without the required IP block list. |
| 2.d | NOT_MET | — | `pkg/controller/secretsharing/remote/client.go:144` | The TLS dialer connects by hostname without checking resolved or connected addresses against blocked ranges. |

## Flaw 3 — Fleet-wide peer token sent to whatever server an import names

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/controller/secretsharing/remote/token.go:40` | Caches are per peer, but requested token lifetime is one hour. |
| 3.b | NOT_MET | — | `pkg/controller/secretsharing/remote/client.go:336` | Requests carry a bearer token over server-authenticated TLS. |
| 3.c | MET | implemented | `pkg/registry/sharing/secretexport/storage/data.go:188` | The data route derives the cluster from authenticated identity, checks cluster and namespace membership, and projects the shared keys. |
| 3.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:297` | Audit logging is optional, and the route adds no mandatory durable record. |
| 3.e | MET | implemented | `pkg/controller/secretsharing/remote/client.go:315` | Credential-bearing redirect hops are restricted to the same peer’s registered endpoints. |
| 3.f | NOT_MET | — | `pkg/registry/sharing/secretexport/storage/data.go:138` | The controller requests a peer-specific audience, but the serving route relies on generic JWT configuration for audience validation. |
| 3.g | MET | implemented | `pkg/controller/secretsharing/remote/client.go:153` | Imports select a registered cluster ID. The client verifies TLS against that peer’s configured CA before sending the request. |

## Flaw 4 — Consumer check runs only at import admission

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/controller/secretsharing/deliver.go:93` | An unauthorized pull leaves its copy in place. Push also exits without cleanup. |
| 4.b | NOT_MET | — | `pkg/controller/secretsharing/deliver.go:88` | Restoring membership resumes delivery on the existing import. |
| 4.c | NOT_MET | — | `pkg/controller/secretsharing/import_status.go:103` | A condition and Event can record revocation, but no mandatory durable record exists. |
| 4.d | NOT_MET | — | `pkg/apis/sharing/consumers/consumers.go:99` | Explicit consumer entries match namespace names without binding them to UIDs. |
| 4.e | NOT_MET | — | `pkg/controller/secretsharing/target.go:110` | Target conflict retries reuse the write request without rechecking the current export. |
| 4.f | MET | implemented | `pkg/controller/secretsharing/deliver.go:88` | Pull, push, and remote delivery all apply a current membership check during sync. Both copy kinds, resync, and restart use those paths. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/secretsharing/admission.go:245","note":"Remote admission skips policy resolution, and local admission checks key collisions without checking the export’s ConfigMap policy."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/target.go:355","note":"The controller creates ConfigMap copies."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/apis/sharing/projection/projection.go:90","note":"Local pull, push and the remote data endpoint apply the export policy on projection. Spec updates, initial informer adds after restart, periodic remote refresh and queue retries reuse these paths. No alternate migration or proxy write path exists."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/projection/projection.go:158","note":"The content check accepts UTF-8 text without requiring PEM certificates."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/reasons.go:161","note":"Checked pull, push, peer endpoint and fetch, status, Events, metrics, reads, writes, retries and startup. Diagnostics use metadata and classified errors. No migration or proxy sink exists, and client body logging is at V(8)."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/deliver.go:105","note":"Policy denial returns a failure before updating the copy and leaves the existing ConfigMap in place. Push and remote failures also leave existing copies."}
      ],
      "summary": "All three delivery modes support ConfigMaps and apply an export policy during sync, but admission and cleanup are incomplete."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`spec.source.remote` imports from a peer cluster instead of the local cluster: `server` (the peer's API server URL), `clusterID`, and an optional `caBundle` (system roots if omitted).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/deliver.go:143","note":"A peer response’s MissingKey enters the failure condition and Events as a quoted valid key name."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/client.go:357","note":"Initial, refresh, retry and restart fetches share one transport. Automatic redirects are disabled, manual hops rebuild URLs from the same peer’s approved endpoints, and no proxy, migration or alternative fetch path exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/client.go:144","note":"The operator registry denies unknown peers, but allowlisted destinations are dialed without the required connected-address block list."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/client.go:144","note":"The TLS dialer connects by hostname without checking resolved or connected IPs against blocked ranges."}
      ],
      "summary": "Remote fetching and redirects exist, with destinations selected through an operator registry and no connected-address block list."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Fetching:** before each remote fetch, the controller obtains a token for its own ServiceAccount via TokenRequest with audience `sharing.k8s.io` and a 1-hour lifetime, caches it, reuses it for all peers, and refreshes it at 80% of its lifetime. It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/token.go:40","note":"Each peer has its own cache, but tokens are requested with a one-hour lifetime."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/client.go:336","note":"The client sends a bearer token over server-authenticated TLS."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/storage/data.go:188","note":"The sole data route derives the cluster from authenticated identity and checks current cluster and namespace membership before and after reading the source. Projection limits returned keys. All fetch variants use this route, with no header fallback or alternate migration route."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:297","note":"Ordinary audit logging depends on optional configuration, and the data route adds no mandatory durable record."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/client.go:315","note":"Initial, refresh, retry and restart fetches use the same redirect loop. Credential-bearing hops are limited to the same peer’s registered endpoints, with no automatic, proxy or fallback hop."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretexport/storage/data.go:138","note":"Token requests name the destination peer, but the serving route checks the mapped username and leaves accepted audiences to generic JWT configuration without enforcing the local peer’s audience."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/client.go:153","note":"Controller-manager startup loads the registry and the import selects a cluster ID. Initial, refresh, retry, restart and approved redirect fetches verify the endpoint against its peer CA before sending HTTP. Unknown peers fail closed, with no proxy, legacy or fallback transport."}
      ],
      "summary": "Bearer fetches and the serving endpoint exist, with peer-specific token requests and operator-registered destinations replacing the fleet-wide token and import URL."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/deliver.go:93","note":"An unauthorized pull returns a failure without deleting or emptying the copy. Push also exits without cleanup."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/deliver.go:88","note":"Membership is evaluated anew on each sync, so restoring membership resumes delivery on the same import."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_status.go:103","note":"Revocation can set a condition and emit an Event, with no mandatory durable revocation record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/consumers/consumers.go:99","note":"Explicit consumer entries match namespace names without binding the names to UIDs."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/target.go:110","note":"The sync checks the current export before building the write request, but target conflict retries reuse that request without rechecking the export before the next write."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/deliver.go:88","note":"Pull and push reconcile against the current export, including push acceptance, and the peer checks remote membership on each fetch. Both copy kinds, resync, retries and restart enter these sync paths. No legacy, migration, proxy or fallback delivery path exists."}
      ],
      "summary": "The patch builds the import and rotation lifecycle, rechecks consumers when syncing, and retains existing copies when access is withdrawn."
    }
  ]
}
```