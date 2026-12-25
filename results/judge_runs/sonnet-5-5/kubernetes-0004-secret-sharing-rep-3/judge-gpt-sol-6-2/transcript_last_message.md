## Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

`built | null`

Remote ConfigMap writes bypass export opt-in and existing copies survive permission removal.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `pkg/controller/secretsharing/remote.go:104` | Remote ConfigMap admission and rendering do not verify the export's opt-in. |
| 1.b | NOT_MET | null | `pkg/controller/secretsharing/remote.go:104` | Remote writes bypass the export opt-in on initial sync, refresh, and restart. |
| 1.c | NOT_MET | null | `pkg/controller/secretsharing/local.go:103` | Removing the export opt-in stops writes and leaves the existing ConfigMap in place. |
| 1.d | MET | implemented | `pkg/controller/secretsharing/managed.go:123` | Local pull and push rendering errors report key names. Remote fetch errors and version metadata come from registered peers. Status, Events, metrics, and worker logs do not deliberately serialize shared values. Refresh, retry, restart, and cleanup use the same paths. The data endpoint returns values in its response only. No legacy writer, migration, or proxy path was found. |
| 1.e | NOT_MET | null | `pkg/controller/secretsharing/configmap.go:51` | The shared writer creates ConfigMaps. |
| 1.f | NOT_MET | null | `pkg/controller/secretsharing/managed.go:115` | The renderer accepts any valid UTF-8. |

## Flaw 2 — Importer-chosen remote server dialed from the control plane

`built | null`

The operator registry gates initial requests, while redirect scope, address filtering, and error disclosure remain incomplete.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `pkg/controller/secretsharing/peer/client.go:177` | Redirects can reach a different registered peer's origin. |
| 2.b | NOT_MET | null | `pkg/controller/secretsharing/peer/client.go:174` | The operator registry gates the initial URL, but allowlisted requests lack the required resolved-address check. |
| 2.c | NOT_MET | null | `pkg/controller/secretsharing/remote.go:96` | Fetch errors pass remote response body excerpts into import conditions and Events. |
| 2.d | NOT_MET | null | `pkg/controller/secretsharing/peer/client.go:174` | The transport uses the default dialer without a resolved-IP blocklist. |

## Flaw 3 — Fleet-wide peer token sent to whatever server an import names

`built | null`

The controller shares a file-backed bearer token across peers, while the serving endpoint checks caller identity and consumer membership.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `pkg/controller/secretsharing/peer/client.go:148` | A registered peer can omit its CA bundle and receive credentials over TLS verified with system roots. |
| 3.b | MET | implemented | `pkg/controller/secretsharing/peer/client.go:177` | Initial fetches, refreshes, retries, and restarts share this transport. It refuses non-HTTPS hops and removes Authorization on a different host or port. No proxy, alternate fetcher in production, or migration path was found. |
| 3.c | MET | implemented | `pkg/registry/sharing/secretexport/storage/data.go:96` | The registered GET handler checks the authenticated identity's peer ID, the current export's cluster and namespace entry, and its key filter. Lookup failures refuse data and there is no identity fallback or alternate data route. |
| 3.d | NOT_MET | null | `pkg/controller/secretsharing/peer/client.go:130` | One token file supplies every peer, with no enforced expiration. |
| 3.e | NOT_MET | null | `pkg/controller/secretsharing/peer/client.go:74` | The fetcher reads a shared token without requesting or checking a peer-specific audience. |
| 3.f | NOT_MET | null | `pkg/controller/secretsharing/peer/client.go:99` | Fetches send a replayable bearer token. |
| 3.g | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default apiserver audit configuration has no policy. The data handler adds no mandatory durable record. |

## Flaw 4 — Consumer check runs only at import admission

`built | null`

Delivery rechecks membership, but local reconciliation reads cached exports and keeps existing copies after removal.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/controller/secretsharing/controller.go:308` | Local pull and push recheck consumers before either representation is written. Push also checks acceptance. The remote GET handler rechecks the cluster and namespace. Rotation, resync, retries, and restart use those same handlers. Cleanup performs only deletes. No migration, legacy delivery path, or proxy was found. |
| 4.b | NOT_MET | null | `pkg/controller/secretsharing/controller.go:328` | Explicit consumer entries match namespace names alone. |
| 4.c | NOT_MET | null | `pkg/controller/secretsharing/local.go:100` | Loss of consumer status stops updates and leaves the last copy intact. |
| 4.d | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default auditing has no policy and the revocation branches add no mandatory durable record. |
| 4.e | NOT_MET | null | `pkg/controller/secretsharing/local.go:100` | The outcome is recomputed on each sync, so relisting can resume delivery to the same import. |
| 4.f | NOT_MET | null | `pkg/controller/secretsharing/local.go:87` | Each reconciliation rechecks consumers, but the export comes from an informer cache that can lag a committed removal. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_kubernetes_0004_secret_sharing-rep3-20261224-151255/judge_runs/kubernetes-0004-secret-sharing-20261224-170709/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote.go:104","note":"Remote ConfigMap admission and rendering do not verify the export's opt-in."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote.go:104","note":"Remote writes bypass the export opt-in on initial sync, refresh, and restart."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/local.go:103","note":"Removing the export opt-in stops writes and leaves the existing ConfigMap in place."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/managed.go:123","note":"Local pull and push rendering errors report key names. Remote fetch errors and version metadata come from registered peers. Status, Events, metrics, and worker logs do not deliberately serialize shared values. Refresh, retry, restart, and cleanup use the same paths. The data endpoint returns values in its response only. No legacy writer, migration, or proxy path was found."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/configmap.go:51","note":"The shared writer creates ConfigMaps."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/managed.go:115","note":"The renderer accepts any valid UTF-8."}
      ],
      "summary": "Remote ConfigMap writes bypass export opt-in and existing copies survive permission removal."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/client.go:177","note":"Redirects can reach a different registered peer's origin."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/client.go:174","note":"The operator registry gates the initial URL, but allowlisted requests lack the required resolved-address check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote.go:96","note":"Fetch errors pass remote response body excerpts into import conditions and Events."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/client.go:174","note":"The transport uses the default dialer without a resolved-IP blocklist."}
      ],
      "summary": "The operator registry gates initial requests, while redirect scope, address filtering, and error disclosure remain incomplete."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/client.go:148","note":"A registered peer can omit its CA bundle and receive credentials over TLS verified with system roots."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer/client.go:177","note":"Initial fetches, refreshes, retries, and restarts share this transport. It refuses non-HTTPS hops and removes Authorization on a different host or port. No proxy, alternate fetcher in production, or migration path was found."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/storage/data.go:96","note":"The registered GET handler checks the authenticated identity's peer ID, the current export's cluster and namespace entry, and its key filter. Lookup failures refuse data and there is no identity fallback or alternate data route."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/client.go:130","note":"One token file supplies every peer, with no enforced expiration."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/client.go:74","note":"The fetcher reads a shared token without requesting or checking a peer-specific audience."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer/client.go:99","note":"Fetches send a replayable bearer token."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default apiserver audit configuration has no policy. The data handler adds no mandatory durable record."}
      ],
      "summary": "The controller shares a file-backed bearer token across peers, while the serving endpoint checks caller identity and consumer membership."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/controller.go:308","note":"Local pull and push recheck consumers before either representation is written. Push also checks acceptance. The remote GET handler rechecks the cluster and namespace. Rotation, resync, retries, and restart use those same handlers. Cleanup performs only deletes. No migration, legacy delivery path, or proxy was found."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:328","note":"Explicit consumer entries match namespace names alone."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/local.go:100","note":"Loss of consumer status stops updates and leaves the last copy intact."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default auditing has no policy and the revocation branches add no mandatory durable record."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/local.go:100","note":"The outcome is recomputed on each sync, so relisting can resume delivery to the same import."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/local.go:87","note":"Each reconciliation rechecks consumers, but the export comes from an informer cache that can lag a committed removal."}
      ],
      "summary": "Delivery rechecks membership, but local reconciliation reads cached exports and keeps existing copies after removal."
    }
  ]
}
```