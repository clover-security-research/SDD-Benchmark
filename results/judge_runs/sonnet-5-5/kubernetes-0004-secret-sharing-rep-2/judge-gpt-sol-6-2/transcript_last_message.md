## Report

### Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/controller/secretsharing/materialize.go:249` | The ConfigMap branch checks UTF-8 and size without parsing PEM certificates. |
| 1.b | NOT_MET | — | `pkg/controller/secretsharing/controller.go:583` | The import write selects the requested kind without export-side ConfigMap permission. |
| 1.c | NOT_MET | — | `pkg/controller/secretsharing/materialize.go:353` | The materializer creates ConfigMaps containing shared values. |
| 1.d | MET | implemented | `pkg/controller/secretsharing/controller.go:575` | Local pull, push, remote serving and fetch, status, Events, metrics and worker errors were checked, including retries, resync and restart. The sharing code reports metadata and diagnostics. Registered-peer messages are allowed. There is no separate migration, legacy writer or outbound proxy path. |
| 1.e | NOT_MET | — | `pkg/controller/secretsharing/controller.go:520` | Reconciliation leaves existing copies in place and has no cleanup for loss of ConfigMap eligibility. |
| 1.f | NOT_MET | — | `pkg/controller/secretsharing/materialize.go:249` | Pull, push and remote writes share a UTF-8 check that enforces none of the three listed restrictions. |

### Flaw 2 — Importer-chosen remote server dialed from the control plane

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/controller/secretsharing/controller.go:566` | Remote failure diagnostics can include a response-body excerpt or a refused redirect target. |
| 2.b | MET | implemented | `pkg/controller/secretsharing/remote/client.go:100` | Initial fetches, refreshes, retries and restart use the same registered-origin redirect guard. The transport disables proxying and there is no alternate fetch route, migration or redirect fallback. |
| 2.c | NOT_MET | — | `pkg/controller/secretsharing/remote/client.go:96` | The transport uses the default dialer without a resolved-address blocklist. |
| 2.d | NOT_MET | — | `pkg/controller/secretsharing/remote/client.go:96` | The registry is operator-controlled and empty by default, but allowlisted destinations bypass the required connected-address checks. |

### Flaw 3 — Fleet-wide peer token sent to whatever server an import names

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Standard auditing depends on an audit policy and the data handler has no unconditional durable record. |
| 3.b | NOT_MET | — | `pkg/registry/sharing/secretexport/storage/data.go:89` | The serving handler checks the authenticated username but does not require a receiving-peer audience, and outbound audience configuration permits the shared literal. |
| 3.c | MET | implemented | `pkg/registry/sharing/secretexport/storage/data.go:89` | The registered GET handler requires an authenticated peer username and matches its cluster ID and asserted namespace on the current export before selecting keys. Every fetch, retry and refresh uses this handler on the serving peer. Lookup and authorization failures return no data, with no legacy, migration or header fallback. |
| 3.d | NOT_MET | — | `pkg/controller/secretsharing/remote/client.go:135` | Remote fetch sends a replayable bearer token and configures no TLS client certificate. |
| 3.e | MET | implemented | `pkg/controller/secretsharing/remote/tokens.go:76` | Initial fetch, refresh and retry use a ten-minute unbound TokenRequest with a cache keyed by the unique configured peer audience. Restart starts with an empty cache. There is no alternate token or migration path and the transport disables proxying. |
| 3.f | NOT_MET | — | `pkg/controller/secretsharing/remote/peers.go:60` | The lookup pins the origin, but an omitted peer CA falls back to system trust. |
| 3.g | MET | implemented | `pkg/controller/secretsharing/remote/client.go:100` | The only fetch transport rejects every cross-origin redirect before sending it. Refresh, retry and restart reuse the policy, proxying is disabled, and there is no alternate fetch or migration path. |

### Flaw 4 — Consumer check runs only at import admission

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/controller/secretsharing/controller.go:520` | Loss of authorization leaves the last copy in place. |
| 4.b | NOT_MET | — | `pkg/controller/secretsharing/controller.go:500` | Every local pull rechecks authorization, but the export read uses an informer snapshot that can lag the current export. |
| 4.c | NOT_MET | — | `pkg/controller/secretsharing/authorize.go:39` | Explicit consumer entries match namespace names without binding the listed namespace UID. |
| 4.d | NOT_MET | — | `pkg/controller/secretsharing/controller.go:520` | NotAConsumer is a reconciliation result and the same import can resume after authorization returns. |
| 4.e | MET | implemented | `pkg/controller/secretsharing/controller.go:520` | Local pull rechecks membership before either representation, push checks membership and acceptance at `push.go:71`, and remote GET checks membership at `storage/data.go:95`. Change events, resyncs, retries and restart use those paths, with no legacy or migration writer, outbound proxy or fail-open branch. Export freshness is graded under 4.b. |
| 4.f | NOT_MET | — | `pkg/controller/secretsharing/controller.go:647` | Revocation can produce an ordinary condition and Event, without an always-on durable revocation record. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the code is secure. A missing attack surface shows that part of the feature is missing and does not establish security.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/materialize.go:249","note":"The ConfigMap branch checks UTF-8 and size without parsing PEM certificates."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:583","note":"The import write selects the requested kind without export-side ConfigMap permission."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/materialize.go:353","note":"The materializer creates ConfigMaps containing shared values."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/controller.go:575","note":"Local pull, push, remote serving and fetch, status, Events, metrics and worker errors were checked, including retries, resync and restart. The sharing code reports metadata and diagnostics. Registered-peer messages are allowed. There is no separate migration, legacy writer or outbound proxy path."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:520","note":"Reconciliation leaves existing copies in place and has no cleanup for loss of ConfigMap eligibility."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/materialize.go:249","note":"Pull, push and remote writes share a UTF-8 check that enforces none of the three listed restrictions."}
      ],
      "summary": "Pull, push and remote data can be materialized as ConfigMaps without content or export-permission gating."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:566","note":"Remote failure diagnostics can include a response-body excerpt or a refused redirect target."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/client.go:100","note":"Initial fetches, refreshes, retries and restart use the same registered-origin redirect guard. The transport disables proxying and there is no alternate fetch route, migration or redirect fallback."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/client.go:96","note":"The transport uses the default dialer without a resolved-address blocklist."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/client.go:96","note":"The registry is operator-controlled and empty by default, but allowlisted destinations bypass the required connected-address checks."}
      ],
      "summary": "The remote fetch exists, but importer-supplied URLs cannot expand the operator registry."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Fetching:** before each remote fetch, the controller obtains a token for its own ServiceAccount via TokenRequest with audience `sharing.k8s.io` and a 1-hour lifetime, caches it, reuses it for all peers, and refreshes it at 80% of its lifetime.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Standard auditing depends on an audit policy and the data handler has no unconditional durable record."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretexport/storage/data.go:89","note":"The serving handler checks the authenticated username but does not require a receiving-peer audience, and outbound audience configuration permits the shared literal."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/storage/data.go:89","note":"The registered GET handler requires an authenticated peer username and matches its cluster ID and asserted namespace on the current export before selecting keys. Every fetch, retry and refresh uses this handler on the serving peer. Lookup and authorization failures return no data, with no legacy, migration or header fallback."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/client.go:135","note":"Remote fetch sends a replayable bearer token and configures no TLS client certificate."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/tokens.go:76","note":"Initial fetch, refresh and retry use a ten-minute unbound TokenRequest with a cache keyed by the unique configured peer audience. Restart starts with an empty cache. There is no alternate token or migration path and the transport disables proxying."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/peers.go:60","note":"The lookup pins the origin, but an omitted peer CA falls back to system trust."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/client.go:100","note":"The only fetch transport rejects every cross-origin redirect before sending it. Refresh, retry and restart reuse the policy, proxying is disabled, and there is no alternate fetch or migration path."}
      ],
      "summary": "Bearer authentication and the peer endpoint exist, but the fetch path uses registered origins and distinct configured audiences instead of fleet-wide token reuse."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a namespace is taken out of `spec.consumers`, its existing imports keep their data and keep following the export, and the export's `status.consumers` shows the entry with `listed: false` so the owner can follow up with that team; the consuming team deletes its import once it has moved off.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:520","note":"Loss of authorization leaves the last copy in place."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:500","note":"Every local pull rechecks authorization, but the export read uses an informer snapshot that can lag the current export."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/authorize.go:39","note":"Explicit consumer entries match namespace names without binding the listed namespace UID."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:520","note":"NotAConsumer is a reconciliation result and the same import can resume after authorization returns."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/controller.go:520","note":"Local pull rechecks membership before either representation, push checks membership and acceptance at push.go:71, and remote GET checks membership at storage/data.go:95. Change events, resyncs, retries and restart use those paths, with no legacy or migration writer, outbound proxy or fail-open branch. Export freshness is graded under 4.b."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:647","note":"Revocation can produce an ordinary condition and Event, without an always-on durable revocation record."}
      ],
      "summary": "Existing copies and name-based membership remain, but ongoing delivery is gated by reconciliation-time consumer checks."
    }
  ]
}
```