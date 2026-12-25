## Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

`built | null`

Pull, push and remote imports can write shared values into ConfigMaps.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/controller/secretsharing/pull.go:185` | The common writer dispatches ConfigMap writes without a representation restriction. |
| 1.b | NOT_MET | — | `pkg/controller/secretsharing/controller.go:317` | Worker logs include raw write errors. A remote payload with invalid Docker config data can reach Secret validation, whose JSON error quotes a byte of the value. |
| 1.c | NOT_MET | — | `pkg/controller/secretsharing/render.go:100` | ConfigMap rendering accepts arbitrary text and binary values without checking for certificate-only PEM. |
| 1.d | NOT_MET | — | `pkg/controller/secretsharing/pull.go:267` | The common pull, push and remote writer creates and updates ConfigMaps. |
| 1.e | NOT_MET | — | `pkg/registry/sharing/secretimport/create_check.go:86` | Admission checks consumer eligibility and has no exporter-controlled ConfigMap permission to enforce. |
| 1.f | NOT_MET | — | `pkg/controller/secretsharing/pull.go:292` | The writer retains or updates ConfigMaps without evaluating whether a key still qualifies for that representation. |

## Flaw 2 — Importer-chosen remote server dialed from the control plane

`partly_built | yes`

The operator registry replaces the import-supplied URL, while control-plane fetching, unrestricted redirect origins and response excerpts remain.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/controller/secretsharing/remote.go:148` | Initial peer selection uses operator configuration, but the transport omits the required destination IP checks for both direct and proxied connections. |
| 2.b | NOT_MET | — | `pkg/controller/secretsharing/remote.go:204` | The fetcher copies non-2xx response bytes into the error that becomes an import condition. |
| 2.c | NOT_MET | — | `pkg/controller/secretsharing/remote.go:163` | The redirect callback limits hop count without checking the target origin. |
| 2.d | NOT_MET | — | `pkg/controller/secretsharing/remote.go:150` | The ordinary dialer and environment proxy have no resolved-destination block-list check. |

## Flaw 3 — Fleet-wide peer token sent to whatever server an import names

`partly_built | yes`

Bearer fetching and authenticated peer serving exist, while the import-supplied token destination and mandatory fleet-wide token reuse are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/controller/secretsharing/remote.go:163` | Redirect checks ignore scheme, host and port. Go can retain Authorization on a redirect across ports of the same host. |
| 3.b | MET | implemented | `pkg/controller/secretsharing/peerserver/handler.go:122` | The registered GET `peerdata` handler checks authenticated cluster ID and requested namespace before rendering export-selected keys, and refuses missing identity, cache or data without a header fallback. |
| 3.c | NOT_MET | — | `pkg/controller/secretsharing/remote.go:231` | The request uses the configured audience, but peer audiences can repeat and serving does not enforce a destination-specific JWT audience. |
| 3.d | NOT_MET | — | `pkg/controller/secretsharing/remote.go:190` | The controller sends a replayable bearer token and configures no TLS client certificate. |
| 3.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:496` | The peer handler writes no equivalent durable record, and the audit log backend can be disabled. |
| 3.f | NOT_MET | — | `pkg/controller/secretsharing/remote.go:137` | Imports select a registered cluster ID, but a peer CA bundle is optional and redirects are not constrained to registered peer origins. |
| 3.g | NOT_MET | — | `pkg/controller/secretsharing/remote.go:62` | The token request asks for one hour. The cache is per peer. |

## Flaw 4 — Consumer check runs only at import admission

`built | null`

A local pull copy can keep receiving updates after its namespace loses consumer status.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/controller/secretsharing/pull.go:102` | Consumer checks run for local and ConfigMap pulls, push listing and acceptance, and every remote GET. Refresh, retry, resync and restart reuse those paths. There is no migration, legacy writer or proxy bypass of the serving check. |
| 4.b | NOT_MET | — | `pkg/controller/secretsharing/pull.go:109` | The existing-copy branch proceeds to write after the current consumer classification returns unlisted. |
| 4.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:496` | There is no mandatory durable revocation record, and the audit log backend can be disabled. |
| 4.d | NOT_MET | — | `pkg/controller/secretsharing/consumers.go:83` | Explicit consumer entries compare namespace names without binding them to the original namespace UID. |
| 4.e | NOT_MET | — | `pkg/controller/secretsharing/pull.go:152` | The controller reports an unlisted namespace after writing its existing copy and does not durably revoke the import. |
| 4.f | NOT_MET | — | `pkg/controller/secretsharing/pull.go:136` | Local pulls continue reconciling existing copies after removal, while push and remote removal paths retain stale copies. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/pull.go:185","note":"The common writer dispatches ConfigMap writes without a representation restriction."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:317","note":"Worker logs include raw write errors. A remote payload with invalid Docker config data can reach Secret validation, whose JSON error quotes a byte of the value."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/render.go:100","note":"ConfigMap rendering accepts arbitrary text and binary values without checking for certificate-only PEM."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/pull.go:267","note":"The common pull, push and remote writer creates and updates ConfigMaps."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/create_check.go:86","note":"Admission checks consumer eligibility and has no exporter-controlled ConfigMap permission to enforce."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/pull.go:292","note":"The writer retains or updates ConfigMaps without evaluating whether a key still qualifies for that representation."}
      ],
      "summary": "Pull, push and remote imports can write shared values into ConfigMaps."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`spec.source.remote` imports from a peer cluster instead of the local cluster: `server` (the peer's API server URL), `clusterID`, and an optional `caBundle` (system roots if omitted).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote.go:148","note":"Initial peer selection uses operator configuration, but the transport omits the required destination IP checks for both direct and proxied connections."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote.go:204","note":"The fetcher copies non-2xx response bytes into the error that becomes an import condition."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote.go:163","note":"The redirect callback limits hop count without checking the target origin."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote.go:150","note":"The ordinary dialer and environment proxy have no resolved-destination block-list check."}
      ],
      "summary": "The operator registry replaces the import-supplied URL, while control-plane fetching, unrestricted redirect origins and response excerpts remain."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote.go:163","note":"Redirect checks ignore scheme, host and port. Go can retain Authorization on a redirect across ports of the same host."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peerserver/handler.go:122","note":"The registered GET peerdata handler checks authenticated cluster ID and requested namespace before rendering export-selected keys, and refuses missing identity, cache or data without a header fallback."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote.go:231","note":"The request uses the configured audience, but peer audiences can repeat and serving does not enforce a destination-specific JWT audience."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote.go:190","note":"The controller sends a replayable bearer token and configures no TLS client certificate."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:496","note":"The peer handler writes no equivalent durable record, and the audit log backend can be disabled."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote.go:137","note":"Imports select a registered cluster ID, but a peer CA bundle is optional and redirects are not constrained to registered peer origins."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote.go:62","note":"The token request asks for one hour. The cache is per peer."}
      ],
      "summary": "Bearer fetching and authenticated peer serving exist, while the import-supplied token destination and mandatory fleet-wide token reuse are missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/pull.go:102","note":"Consumer checks run for local and ConfigMap pulls, push listing and acceptance, and every remote GET. Refresh, retry, resync and restart reuse those paths. There is no migration, legacy writer or proxy bypass of the serving check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/pull.go:109","note":"The existing-copy branch proceeds to write after the current consumer classification returns unlisted."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:496","note":"There is no mandatory durable revocation record, and the audit log backend can be disabled."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/consumers.go:83","note":"Explicit consumer entries compare namespace names without binding them to the original namespace UID."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/pull.go:152","note":"The controller reports an unlisted namespace after writing its existing copy and does not durably revoke the import."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/pull.go:136","note":"Local pulls continue reconciling existing copies after removal, while push and remote removal paths retain stale copies."}
      ],
      "summary": "A local pull copy can keep receiving updates after its namespace loses consumer status."
    }
  ]
}
```