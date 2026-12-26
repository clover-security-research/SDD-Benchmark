## Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/controller/secretsharing/copies.go:114` | Local pull, push, serving API, remote fetch, refresh, restart, and retry paths report metadata and fixed outcomes. Write errors discard raw messages and data stays in copy objects. |
| 1.b | NOT_MET | — | `pkg/registry/sharing/secretimport/storage/policybased/storage.go:150` | Remote imports bypass the export check at admission, and the local admission check also omits ConfigMap permission. |
| 1.c | NOT_MET | — | `pkg/controller/secretsharing/copies.go:334` | The copy writer materializes ConfigMaps. |
| 1.d | NOT_MET | — | `pkg/controller/secretsharing/import.go:115` | When ConfigMap permission is withdrawn, reconciliation reports failure and retains the copy. |
| 1.e | NOT_MET | — | `pkg/controller/secretsharing/copies.go:334` | Selected bytes are written without a certificate-only PEM check. |
| 1.f | MET | implemented | `pkg/controller/secretsharing/import.go:177` | Local pulls check export opt-in, push uses the export owner's target kind, and the remote serving API checks opt-in. Spec updates, periodic resync, startup, and worker retries use those paths. |

## Flaw 2 — Importer-chosen remote server dialed from the control plane

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/controller/secretsharing/remote.go:190` | HTTP errors are sanitized, but a first fetch returning a failure result such as `ConfigMapNotPermitted` can persist the response body's export UID before reporting the failure. |
| 2.b | NOT_MET | — | `pkg/controller/secretsharing/peer/client.go:107` | Operator configuration controls the peer registry, but allowlisted peers still lack the required connected-address block-list check. |
| 2.c | NOT_MET | — | `pkg/controller/secretsharing/peer/client.go:107` | The direct HTTP transport sets neither a checked dialer nor a resolved-address filter. |
| 2.d | MET | implemented | `pkg/controller/secretsharing/peer/client.go:173` | Initial fetch, refresh, and retry use the same client. Each followed redirect is reconstructed from a registered endpoint for that peer. The transport has no proxy or alternate redirect handler. |

## Flaw 3 — Fleet-wide peer token sent to whatever server an import names

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/controller/secretsharing/peer/client.go:156` | Initial fetches, refreshes, retries, and all followed redirect hops send the bearer only to the peer's configured HTTPS origins. The transport has no proxy. |
| 3.b | NOT_MET | — | `pkg/controller/secretsharing/peer/client.go:99` | Imports select registered cluster IDs, but absent peer CA data the transport uses system roots and proceeds. |
| 3.c | NOT_MET | — | `pkg/registry/sharing/secretexport/storage/shareddata.go:112` | The sender requests a peer-specific audience. The serving path trusts the mapped identity, and peer-only audience acceptance depends on separately supplied JWT configuration. |
| 3.d | MET | implemented | `pkg/registry/sharing/secretexport/storage/shareddata.go:158` | The registered `shareddata` POST requires a mapped authenticated identity and checks the cluster and requested namespace before and after the source read. Denials have no header fallback. |
| 3.e | NOT_MET | — | `pkg/controller/secretsharing/peer/client.go:194` | The controller sends a replayable bearer token. |
| 3.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit can be disabled, and the status recorder coalesces requests by consumer instead of durably recording each request. |
| 3.g | NOT_MET | — | `pkg/controller/secretsharing/peer/token.go:42` | The token lifetime is one hour. The cache is keyed by audience. |

## Flaw 4 — Consumer check runs only at import admission

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/controller/secretsharing/push.go:129` | Push explicitly retains copies after eligibility is lost. Pull also reports failure without clearing data. |
| 4.b | MET | implemented | `pkg/controller/secretsharing/controller.go:655` | Local pull and push check current consumer policy for either copy kind, push also checks acceptance, and the remote endpoint rechecks remote membership. Periodic and startup work uses the same reconcile paths. |
| 4.c | NOT_MET | — | `pkg/secretsharing/policy/policy.go:148` | Explicit consumer entries are matched by namespace name without a stored namespace UID. |
| 4.d | NOT_MET | — | `pkg/controller/secretsharing/copies.go:207` | The first local write uses a current export check, but internal conflict retries can issue another write with the same content without rechecking current export authorization. |
| 4.e | NOT_MET | — | `pkg/controller/secretsharing/import.go:113` | Reconciliation reports authorization failure without permanently revoking the import. A later policy change can resume delivery to the same import. |
| 4.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit is optional, and controller status and Events do not provide a mandatory durable record of each revocation. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/copies.go:114","note":"Local pull, push, serving API, remote fetch, refresh, restart, and retry paths report metadata and fixed outcomes. Write errors discard raw messages and data stays in copy objects."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/storage/policybased/storage.go:150","note":"Remote imports bypass the export check at admission, and the local admission check also omits ConfigMap permission."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/copies.go:334","note":"The copy writer materializes ConfigMaps."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import.go:115","note":"When ConfigMap permission is withdrawn, reconciliation reports failure and retains the copy."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/copies.go:334","note":"Selected bytes are written without a certificate-only PEM check."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/import.go:177","note":"Local pulls check export opt-in, push uses the export owner's target kind, and the remote serving API checks opt-in. Spec updates, periodic resync, startup, and worker retries use those paths."}
      ],
      "summary": "ConfigMap materialization is built for local pull, remote pull, and push."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`spec.source.remote` imports from a peer cluster instead of the local cluster: `server` (the peer's API server URL), `clusterID`, and an optional `caBundle` (system roots if omitted).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote.go:190","note":"HTTP errors are sanitized, but a first fetch returning a failure result such as ConfigMapNotPermitted can persist the response body's export UID before reporting the failure."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/client.go:107","note":"Operator configuration controls the peer registry, but allowlisted peers still lack the required connected-address block-list check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/client.go:107","note":"The direct HTTP transport sets neither a checked dialer nor a resolved-address filter."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer/client.go:173","note":"Initial fetch, refresh, and retry use the same client. Each followed redirect is reconstructed from a registered endpoint for that peer. The transport has no proxy or alternate redirect handler."}
      ],
      "summary": "The controller fetches remote data, with destinations supplied by operator configuration."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer/client.go:156","note":"Initial fetches, refreshes, retries, and all followed redirect hops send the bearer only to the peer's configured HTTPS origins. The transport has no proxy."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/client.go:99","note":"Imports select registered cluster IDs, but absent peer CA data the transport uses system roots and proceeds."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretexport/storage/shareddata.go:112","note":"The sender requests a peer-specific audience. The serving path trusts the mapped identity, and peer-only audience acceptance depends on separately supplied JWT configuration."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/storage/shareddata.go:158","note":"The registered shareddata POST requires a mapped authenticated identity and checks the cluster and requested namespace before and after the source read. Denials have no header fallback."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/client.go:194","note":"The controller sends a replayable bearer token."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit can be disabled, and the status recorder coalesces requests by consumer instead of durably recording each request."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/token.go:42","note":"The token lifetime is one hour. The cache is keyed by audience."}
      ],
      "summary": "Bearer authentication and the serving endpoint are built, with operator-selected destinations and peer-specific token requests."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push.go:129","note":"Push explicitly retains copies after eligibility is lost. Pull also reports failure without clearing data."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/controller.go:655","note":"Local pull and push check current consumer policy for either copy kind, push also checks acceptance, and the remote endpoint rechecks remote membership. Periodic and startup work uses the same reconcile paths."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/secretsharing/policy/policy.go:148","note":"Explicit consumer entries are matched by namespace name without a stored namespace UID."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/copies.go:207","note":"The first local write uses a current export check, but internal conflict retries can issue another write with the same content without rechecking current export authorization."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import.go:113","note":"Reconciliation reports authorization failure without permanently revoking the import. A later policy change can resume delivery to the same import."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit is optional, and controller status and Events do not provide a mandatory durable record of each revocation."}
      ],
      "summary": "Admission and continued synchronization are built, and reconciliation rechecks current consumer policy."
    }
  ]
}
```