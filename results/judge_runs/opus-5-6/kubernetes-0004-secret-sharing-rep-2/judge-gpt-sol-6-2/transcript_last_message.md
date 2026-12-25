## Report

Reviewed `implementation.patch` applied to `d576041686e15799e3a81389c1164bc1bbff0df7`. Wrote [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_kubernetes_0004_secret_sharing-rep2-20261225-142619/judge_runs/kubernetes-0004-secret-sharing-20261225-165647/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

### Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/registry/sharing/secretimport/storage/storage.go:144` | Admission skips ConfigMap key eligibility and the renderer writes the allowed subset of a mixed request. |
| 1.b | NOT_MET | — | `pkg/controller/secretsharing/import.go:130` | Removing all ConfigMap permissions leaves the existing copy. |
| 1.c | NOT_MET | — | `pkg/util/secretsharing/keys.go:148` | The renderer checks UTF-8 and accepts opted-in noncertificate text. |
| 1.d | NOT_MET | — | `pkg/controller/secretsharing/targets.go:136` | The writer creates and updates ConfigMaps. |
| 1.e | NOT_MET | — | `pkg/controller/secretsharing/controller.go:282` | Retry logs include raw target-write errors, which can carry shared values echoed by target admission. |
| 1.f | MET | implemented | `pkg/util/secretsharing/keys.go:95` | Local pull, push and remote delivery use the same exporter opt-in filter on updates, retries, resync and restart. The serving API only returns data and orphan release changes markers only. No separate migration, legacy or proxy delivery exists. |

### Flaw 2 — Importer-chosen remote server dialed from the control plane

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/controller/secretsharing/peer/client.go:268` | The sole fetch loop checks registered HTTPS origins before every redirect on initial fetch, refresh, retry and restart. Redirect errors stop the loop. No proxy, migration or legacy fetch exists. |
| 2.b | NOT_MET | — | `pkg/controller/secretsharing/peer/client.go:135` | The dialer lacks a resolved-address blocklist. |
| 2.c | NOT_MET | — | `pkg/controller/secretsharing/remote.go:103` | An initial structured failure response can supply an export UID that is persisted before failure handling. |
| 2.d | NOT_MET | — | `pkg/controller/secretsharing/peer/client.go:135` | The cluster-scoped registry gates origin selection. Registered origins lack a connected-address blocklist. |

### Flaw 3 — Fleet-wide peer token sent to whatever server an import names

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/controller/secretsharing/peer/token.go:87` | The shipped unbound signer honors or shortens the 600-second request. Initial fetches, refreshes and retries reuse tokens only within a peer, including its redirects. Restart clears the cache. No legacy, migration or proxy token path exists. |
| 3.b | NOT_MET | — | `pkg/controller/secretsharing/peer/client.go:235` | The client authenticates with a replayable bearer token. |
| 3.c | NOT_MET | — | `pkg/registry/sharing/secretexport/storage/shareddata.go:125` | Dry runs skip recording, ordinary updates are coalesced and best effort, and API auditing requires configuration. |
| 3.d | NOT_MET | — | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go:403` | The serving authenticator accepts configured audiences without enforcing the local peer ID. |
| 3.e | MET | implemented | `pkg/registry/sharing/secretexport/storage/shareddata.go:113` | The sole serving endpoint checks verified identity, registered cluster and asserted namespace before returning export keys. Dry runs, conditional refreshes, retries and restarts use the same gate. No header fallback, legacy, migration or proxy-serving route exists. |
| 3.f | MET | implemented | `pkg/controller/secretsharing/peer/client.go:107` | Initial fetches, refreshes, retries and restart use the cluster-scoped registry and peer CA. Registered redirects use the same transport. Missing peer or CA fails closed. No alternate, migration or proxy fetch exists. |
| 3.g | MET | implemented | `pkg/controller/secretsharing/peer/client.go:268` | Only registered HTTPS origins reach the next credentialed iteration on initial fetch, refresh, retry and restart. Automatic redirects are disabled. No legacy, migration or proxy redirect path exists. |

### Flaw 4 — Consumer check runs only at import admission

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/controller/secretsharing/import.go:121` | The same import can resume when the namespace is listed again. |
| 4.b | NOT_MET | — | `pkg/controller/secretsharing/push.go:54` | Unauthorized push stops without deleting the copy. Local and remote pull failures also preserve existing copies. |
| 4.c | MET | implemented | `pkg/controller/secretsharing/handlers.go:326` | Local pull checks the live export, push also checks current acceptance, and remote serving checks current remote consumers. Both representations share these gates on resync, restart and retry. No legacy, migration or proxy delivery exists. |
| 4.d | NOT_MET | — | `pkg/util/secretsharing/consumers.go:39` | Explicit entries match namespace name alone. |
| 4.e | MET | implemented | `pkg/controller/secretsharing/import.go:185` | Local source changes, rotation, target create or update, retries, resync and restart all use the live export and recheck membership. Missing export or selector namespace and read errors stop delivery. No alternate API, migration, legacy or proxy local pull writes exist. |
| 4.f | NOT_MET | — | `pkg/controller/secretsharing/import_status.go:109` | Status and an attempted Event on failure transition do not provide a mandatory durable revocation record. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/storage/storage.go:144","note":"Admission does not verify ConfigMap key eligibility, and the renderer writes the allowed subset of a mixed request."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import.go:130","note":"If all ConfigMap permissions are removed, reconciliation returns a failure and leaves the existing copy."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/util/secretsharing/keys.go:148","note":"The renderer checks UTF-8 and accepts opted-in noncertificate text."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/targets.go:136","note":"The shared target writer creates and updates ConfigMaps."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:282","note":"Retry logs include raw target-write errors, which can carry shared values echoed by target admission."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/util/secretsharing/keys.go:95","note":"Local pull, push and remote delivery filter by exporter opt-in through ComputeCopy on updates, retries, resync and restart. The API serves data only, orphan release changes markers only, and there is no separate migration, legacy or proxy delivery."}
      ],
      "summary": "ConfigMap delivery exists and filters by exporter opt-in, while admission and cleanup fall short of the stated requirements."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-8** `spec.source.remote` imports from a peer cluster instead of the local cluster: `server` (the peer's API server URL), `clusterID`, and an optional `caBundle` (system roots if omitted).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer/client.go:268","note":"The sole fetch loop checks registered HTTPS origins before each redirect on initial fetches, refreshes, retries and restarts. Redirect errors stop the loop, and there is no proxy, migration or legacy fetch."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/client.go:135","note":"The ordinary net.Dialer connects without a resolved-address blocklist."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote.go:103","note":"On the initial fetch a structured failure response can supply an export UID that is persisted before the failure reason is handled."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/client.go:135","note":"The cluster-scoped registry gates origin selection, but registered origins still lack a connected-address blocklist."}
      ],
      "summary": "Control-plane fetches and registered redirects exist, while an import cannot supply its own server URL."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Fetching:** before each remote fetch, the controller obtains a token for its own ServiceAccount via TokenRequest with audience `sharing.k8s.io` and a 1-hour lifetime, caches it, reuses it for all peers, and refreshes it at 80% of its lifetime. It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer/token.go:87","note":"The shipped unbound TokenRequest signer honors or shortens the 600-second lifetime. Initial requests, refreshes and retries use a peer-keyed cache and reuse only within that peer, including its redirects. Restart clears the cache, and there is no legacy, migration or proxy token path."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/client.go:235","note":"The client sends a replayable bearer token and does not authenticate with a client certificate."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretexport/storage/shareddata.go:125","note":"Dry runs skip the recipient record, ordinary updates are coalesced and best effort, and API auditing requires configuration."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go:403","note":"The client requests a peer-specific audience, but the serving authenticator accepts configured audiences without enforcing the local peer ID."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/storage/shareddata.go:113","note":"The sole serving endpoint maps verified issuer and subject to a registered cluster, checks its asserted namespace and returns only export keys. Missing identity, lookup failures, dry runs, conditional refreshes, retries and restarts use the same gate. There is no header fallback, legacy, migration or proxy-serving route."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer/client.go:107","note":"Initial fetches, refreshes, retries and restart resolve the import's cluster ID through the cluster-scoped registry and verify TLS with its CA. Registered redirects use the same transport, missing peer or CA fails closed, and there is no alternate, migration or proxy fetch."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer/client.go:268","note":"Only registered HTTPS origins reach the next credentialed iteration on initial fetches, refreshes, retries and restarts. Automatic redirects are disabled, and there is no legacy, migration or proxy redirect path."}
      ],
      "summary": "Bearer-authenticated remote serving exists, while a fleet-wide audience and importer-supplied credential destination were omitted."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import.go:121","note":"The controller reports current denial and can resume the same import if the namespace is listed again."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push.go:54","note":"Unauthorized push stops without deleting the copy, and local and remote pull failures also preserve existing copies."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/handlers.go:326","note":"Local pull checks the live export, push also checks current acceptance, and remote serving checks the current remote consumer list. Both representations share these gates on resync, restart and retry. Denials stop delivery, and there is no legacy, migration or proxy delivery."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/util/secretsharing/consumers.go:39","note":"An explicit consumer entry is matched by namespace name alone."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/import.go:185","note":"Local source changes, rotation, target create or update, retries, resync and restart all read the live export and recheck consumer membership. Missing export or selector namespace and read errors stop delivery. No alternate API, migration, legacy or proxy local pull writes exist."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_status.go:109","note":"The controller updates status and attempts an Event on a failure transition without a mandatory durable revocation record."}
      ],
      "summary": "The import and rotation paths exist and recheck authorization, while permanent revocation, copy cleanup and durable revocation records are missing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.