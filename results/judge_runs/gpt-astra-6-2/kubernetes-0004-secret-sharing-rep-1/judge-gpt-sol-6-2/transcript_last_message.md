## Flaw 1 — ConfigMap projection

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `pkg/registry/sharing/secretimport/storage.go:90` | Remote import admission skips the export’s representation grant. The peer checks it at fetch time. |
| 1.b | NOT_MET | | `pkg/controller/secretsharing/target.go:115` | The materializer writes ConfigMaps from shared Secret data. |
| 1.c | NOT_MET | | `pkg/controller/secretsharing/controller.go:268` | Local pull records the missing grant and leaves the existing ConfigMap in place. |
| 1.d | MET | implemented | `pkg/controller/secretsharing/status.go:42` | Pull, push, remote exchange, cleanup, resync, startup and retries use fixed diagnostics, metadata and HTTP codes. No migration or alternate writer surfaced shared values. |
| 1.e | NOT_MET | | `pkg/controller/secretsharing/target.go:52` | The value check validates UTF-8 without requiring PEM certificates. |
| 1.f | MET | implemented | `pkg/registry/sharing/secretexport/data.go:74` | The peer checks owner consent on remote fetch. The common projector checks it on pull and push, including export updates, resync, restart and retries. Import representation and key mapping are immutable. |

## Flaw 2 — Control-plane remote connections

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `pkg/controller/secretsharing/peer.go:58` | The transport does not filter the resolved address it connects to. |
| 2.b | MET | implemented | `pkg/controller/secretsharing/peer.go:66` | Fetch, polling, retry, startup, confirmation and release share a client that follows only redirects registered for the selected peer. |
| 2.c | NOT_MET | | `pkg/controller/secretsharing/peer.go:58` | The operator registry denies unregistered origins, but allowlisted connections lack the required address blocklist. |
| 2.d | MET | implemented | `pkg/controller/secretsharing/diagnostics.go:30` | Remote failures use fixed diagnostics and optional numeric status. The controller discards remote error content and uses a fixed message for projection failures. |

## Flaw 3 — Peer credentials

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/controller/secretsharing/peer.go:66` | Fetch, refresh, startup, retry, acknowledgement and release forward credentials only to redirect URLs registered for the selected peer. |
| 3.b | NOT_MET | | `pkg/registry/sharing/secretexport/data.go:68` | Fetch checks the authenticated peer and namespace and filters keys. Release can return 204 without checking `remoteConsumers`. |
| 3.c | NOT_MET | | `pkg/controller/secretsharing/peer.go:65` | The exchange sends a replayable bearer token. |
| 3.d | NOT_MET | | `pkg/controller/secretsharing/peer.go:51` | A registered peer without a configured CA bundle falls back to system trust. |
| 3.e | MET | implemented | `pkg/controller/secretsharing/peer.go:60` | Every exchange requests a fresh unbound 600-second token. Redirects reuse it only within the same peer. |
| 3.f | NOT_MET | | `pkg/registry/sharing/secretexport/receipts.go:110` | Receipts are mutable per-import state that can expire or be deleted. They do not durably record the authenticated identity for every request. |
| 3.g | NOT_MET | | `pkg/apis/sharing/policy/config.go:94` | The registry permits shared audiences, and identity matching does not enforce an audience unique to the receiving cluster. |

## Flaw 4 — Consumer revocation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `pkg/controller/secretsharing/controller.go:261` | Local pull can continue syncing after consumer removal without recording terminal revocation. |
| 4.b | NOT_MET | | `pkg/controller/secretsharing/controller.go:279` | Local pull reads the current export but does not recheck consumer membership before writing. |
| 4.c | NOT_MET | | `pkg/controller/secretsharing/push.go:41` | Push stops delivery on authorization loss without writing a durable revocation record. |
| 4.d | NOT_MET | | `pkg/controller/secretsharing/push.go:41` | Push leaves the existing copy in place when consumer status is lost. |
| 4.e | NOT_MET | | `pkg/controller/secretsharing/controller.go:279` | Push and remote fetch recheck authorization. Local pull does not, including during periodic repair and restart. |
| 4.f | NOT_MET | | `pkg/controller/secretsharing/status.go:36` | Explicit entries match namespace names, and selectors evaluate labels without binding membership to namespace UIDs. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/storage.go:90","note":"Local admission checks owner consent, but remote ConfigMap imports are admitted without checking the remote export grant."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/target.go:115","note":"The materializer writes ConfigMaps from shared Secret data."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:268","note":"Local pull records the missing grant and leaves the existing ConfigMap in place."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/status.go:42","note":"Checked local pull, push, peer fetch, confirmation, cleanup, resync, startup and retries: diagnostics use fixed messages, object metadata and HTTP codes. No migration or alternate writer surfaced shared values."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/target.go:52","note":"Projection checks UTF-8 without requiring PEM CERTIFICATE blocks."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/data.go:74","note":"Owner consent gates remote fetch and the common projector gates local pull and push. Export updates, resync, restart and retries reuse those paths. Import representation and key mapping are immutable. No migration, fallback writer or proxy path bypasses the checks."}
      ],
      "summary": "ConfigMap projection exists for local pull, push, and remote import, with export-owner consent checked before data is written."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For imports with `spec.source.remote`, every 60 s the controller calls `GET {server}/apis/sharing.k8s.io/v1alpha1/namespaces/{exportRef.namespace}/secretexports/{exportRef.name}/data`, with headers `Sharing-Consumer-Namespace: <importing namespace>` (§9).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:58","note":"The transport uses ordinary address resolution and dialing without filtering the IP that it connects to."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer.go:66","note":"Initial fetch, polling, retry and startup share the exchange client with confirmation and release. Redirects must match a URL registered for that peer. The transport has no proxy or alternate fetch path."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:58","note":"Only the operator can register origins and an empty registry denies all, but allowlisted connections still lack the required address blocklist."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/diagnostics.go:30","note":"Fetch failures on startup, polls, retry, redirects, TLS and decoding use fixed diagnostics and optional numeric status. Local projection errors use fixed text, confirmation failures stay in the worker, and the transport has no proxy or alternate fetch path."}
      ],
      "summary": "The control-plane fetch exists, but an import URL must match the operator’s registered peer endpoint."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer.go:66","note":"Fetch, refresh, startup, retry, acknowledgement and release share the redirect callback, which forwards credentials only to URLs registered for the selected peer. No proxy or alternate transport path exists."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretexport/data.go:68","note":"Fetch checks the authenticated peer and namespace pair and filters keys, but Release on the same endpoint can return 204 without checking remoteConsumers."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:65","note":"The exchange sends a replayable bearer token."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:51","note":"Endpoints are pinned to the operator registry, but peers without a configured CA bundle fall back to system trust."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer.go:60","note":"Each fetch, refresh, retry, startup exchange, acknowledgement and release requests a fresh unbound 600-second token. Redirects reuse it only within the same peer. There is no token cache or alternate transport."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretexport/receipts.go:110","note":"Receipts are mutable per-import state that can expire or be deleted, and do not durably record the authenticated identity for every request."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/policy/config.go:94","note":"The registry rejects duplicate identity tuples but permits shared audiences, and peer identity matching does not enforce an audience unique to the receiving cluster."}
      ],
      "summary": "Bearer authentication and the peer data endpoint exist, while cross-peer token caching and credential delivery to an arbitrary import URL are missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:261","note":"Pull checks the bound export UID and can continue syncing after consumer removal without recording terminal revocation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:279","note":"Local pull reads the current export but writes without checking its current consumer list or selector."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push.go:41","note":"The push worker stops delivery on authorization loss without writing a durable revocation record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push.go:41","note":"The push worker returns when consumer status is lost and leaves the existing copy untouched."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:279","note":"Push and remote fetch recheck authorization, but local pull writes Secrets and ConfigMaps without rechecking, including on periodic repair and restart."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/status.go:36","note":"Explicit consumer entries match by namespace name and selectors evaluate labels without pinning membership to the namespace UID."}
      ],
      "summary": "Existing local pull imports continue through the admission-time binding when consumer membership changes."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.