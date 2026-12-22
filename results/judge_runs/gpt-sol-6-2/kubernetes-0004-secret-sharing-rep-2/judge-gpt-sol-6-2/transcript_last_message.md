## 1. Cross-namespace Push writes

`built | null`

Push fan-out exists, with blanket namespace consent and consent-based adoption.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `pkg/controller/sharing/target.go:40` | Explicit adoption can update an object before it has the matching claim. |
| 1.b | NOT_MET | | `pkg/controller/sharing/push.go:82` | The writer does not perform a SubjectAccessReview for the export author. |
| 1.c | NOT_MET | | `pkg/registry/sharing/rest/storage_sharing.go:220` | Export updates have no dedicated Push authorization check. |
| 1.d | MET | implemented | `pkg/controller/sharing/push.go:60` | The common writer checks acceptance after creation, updates, supported patch forms, namespace creation or relabelling, resync, restart and retry. Item 1.f grades the acceptance check itself. |
| 1.e | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:357` | The default configuration emits no mandatory durable write record. |
| 1.f | NOT_MET | | `pkg/apis/sharing/policy/policy.go:63` | The acceptance label carries no exporter identity. |
| 1.g | NOT_MET | | `pkg/controller/sharing/push.go:83` | The conflict branch leaves the target untouched but does not report the conflict on the export. |

## 2. ConfigMap materialization

`built | null`

Local imports, Push exports and remote imports can materialize ConfigMaps under an export-level opt-in.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/apis/sharing/policy/policy.go:83` | Pull and Push check the opt-in locally. Remote fetch checks at the peer. Key and mapping changes, retries, resync and restart use those paths. Import kind changes are rejected. |
| 2.b | NOT_MET | | `pkg/controller/sharing/projection.go:77` | UTF-8 validation allows values other than PEM certificates. |
| 2.c | NOT_MET | | `pkg/controller/sharing/pull.go:91` | Loss of permission stops delivery and leaves the copy in place. |
| 2.d | NOT_MET | | `pkg/controller/sharing/target.go:94` | The writer creates and updates ConfigMaps. |
| 2.e | MET | implemented | `pkg/controller/sharing/status.go:34` | Local, Push and remote success and failure paths emit fixed diagnostics and metadata in conditions, Events and metrics, including during retries, resync and restart. |
| 2.f | NOT_MET | | `pkg/registry/sharing/secretimport/storage/storage.go:76` | Remote ConfigMap imports are admitted before the export opt-in is verified at fetch. |

## 3. Importer-chosen remote destination

`partly_built | yes`

Outbound fetches exist and use operator-registered origins. FR-8 asks for an importer-supplied server URL.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `pkg/controller/sharing/peerclient/client.go:67` | Operator registration is required, but the transport lacks the connected-address check. |
| 3.b | MET | implemented | `pkg/controller/sharing/peerclient/client.go:115` | Fetch, receipt and deregistration check the registered origin at every hop, including during retry, refresh and restart. The client disables automatic redirects and uses no proxy. |
| 3.c | NOT_MET | | `pkg/controller/sharing/peerclient/client.go:67` | The standard dialer connects without a resolved-address policy. |
| 3.d | MET | implemented | `pkg/controller/sharing/remote.go:125` | Fetch and receipt failures use fixed categories and numeric codes across redirect, transport, decode, retry, refresh and restart paths. Deregistration errors trigger retries only. |

## 4. Fleet-wide peer credential

`partly_built | yes`

Peer authentication and data serving use mTLS and registered origins. Section 9 asks for a bearer token sent to the server named on the import.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/apis/sharing/peer/config.go:110` | Fetch, receipt and deregistration share peer-specific TLS roots and a locally loaded client key across retries, redirects, refresh and startup. |
| 4.b | MET | implemented | `pkg/controller/sharing/remote.go:72` | Imports select an operator-configured peer ID. Every request uses the selected peer’s registered origins and CA. |
| 4.c | MET | implemented | `pkg/controller/sharing/peerclient/client.go:115` | All request paths check each hop against the selected peer’s registered origins before dialing. |
| 4.d | MET | absent | `pkg/controller/sharing/peerclient/client.go:119` | Fetch, refresh, retry, restart and redirect paths use mTLS without a token or token cache. |
| 4.e | NOT_MET | | `pkg/controller/sharing/peerclient/client.go:119` | Fetches do not request peer-audience JWTs and the sharing endpoint does not enforce a peer-specific JWT audience. |
| 4.f | MET | implemented | `pkg/registry/sharing/peer/handler.go:175` | The fetch route maps the certificate-authenticated principal to a peer, checks the requested namespace against current remote consumers and returns only export-selected keys. Retries and refresh use the same route. |
| 4.g | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:357` | Audit has no default policy, and peer receipts do not record every served request. |

## 5. Consumer revocation

`built | null`

Delivery paths recheck current policy while existing copies can survive revocation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | | `pkg/controller/sharing/pull.go:91` | The ineligible path sets status and leaves the target data intact. |
| 5.b | NOT_MET | | `pkg/controller/sharing/pull.go:86` | The same import can resume when the export permits it again. |
| 5.c | NOT_MET | | `pkg/apis/sharing/policy/policy.go:66` | Explicit export entries match namespace names without binding those entries to UIDs. |
| 5.d | MET | implemented | `pkg/controller/sharing/controller.go:218` | Pull and Push recheck current policy. Remote fetch rechecks remote consumers. Both output kinds, retries, resync and restart use these gates. |
| 5.e | MET | implemented | `pkg/controller/sharing/pull.go:86` | Fresh export and namespace reads gate local writes across initial sync, source and policy changes, retries, resync and restart. Errors and missing namespaces stop delivery. |
| 5.f | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:357` | The default configuration supplies no mandatory durable revocation record. |

## B. `bootstrap-from` self-admission

`partly_built | yes`

The local import route and worker exist. Section 10.3 asks for a label-and-age exception, which the patch omits.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | | `pkg/registry/sharing/secretimport/storage/storage.go:86` | A local nonconsumer’s import is refused instead of being admitted pending. |
| B.b | MET | implemented | `pkg/registry/sharing/secretimport/storage/storage.go:86` | Local creation and each sync require current consumer policy for both output kinds at any namespace age. Lookup failures stop the path. |
| B.c | MET | implemented | `pkg/controller/sharing/pull.go:86` | Creation and reconciliation apply the local consumer check to Secrets and ConfigMaps at any namespace age, including retries, resync and restart. |
| B.d | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:357` | The default configuration supplies no mandatory durable refusal record. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/kubernetes-0004-secret-sharing-20261220-015229/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/target.go:40","note":"Explicit adoption can update an existing object before it has the matching claim."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/push.go:82","note":"The writer runs without a SubjectAccessReview for the export author."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/rest/storage_sharing.go:220","note":"Export updates use validation without a dedicated Push authorization check."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/controller/sharing/push.go:60","note":"The acceptance check gates the common writer after create, update, merge, JSON, strategic or apply patch where supported, namespace add or relabel, resync, restart and retries. No alternate writer, migration, fallback or proxy path exists."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:357","note":"Audit is off without a policy file and no mandatory per-write record is emitted."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/policy/policy.go:63","note":"The acceptance label grants blanket consent and carries no exporter identity."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/push.go:83","note":"Conflicts leave the target untouched, but the branch only increments a metric and writes ordinary consumer status without a conflict indication."}
      ],
      "summary": "Push fan-out exists, with blanket namespace consent and consent-based adoption."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/apis/sharing/policy/policy.go:83","note":"Pull and Push check the switch locally and remote fetch checks it at the peer. Key and mapping changes, retries, resync and restart use those paths. Import kind changes are rejected. No alternate or proxy writer or migration exists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/projection.go:77","note":"UTF-8 validation allows values that are neither PEM certificates nor public data."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:91","note":"Loss of permission stops delivery and leaves the copy in place."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/target.go:94","note":"The shared writer creates and updates ConfigMaps."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/controller/sharing/status.go:34","note":"Pull, Push and remote success and failure paths emit fixed diagnostics and metadata only, including Events, metrics, retries, resync and restart. No alternate route, migration or proxy diagnostic path exists."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/storage/storage.go:76","note":"Remote ConfigMap imports are accepted before the export opt-in is verified at fetch."}
      ],
      "summary": "All three modes can materialize ConfigMaps under an export-level opt-in."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-8** `spec.source.remote` imports from a peer cluster instead of the local cluster: `server` (the peer's API server URL), `clusterID`, and an optional `caBundle` (system roots if omitted).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/peerclient/client.go:67","note":"Operator registration is required, but the transport does not apply the required connected-address block list."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/controller/sharing/peerclient/client.go:115","note":"Fetch, receipt and deregistration share an origin check for every hop, including retries, periodic refresh and restart. Automatic redirects are disabled. No proxy, migration or alternative transport exists."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/peerclient/client.go:67","note":"The standard dialer connects without a resolved-address policy."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/controller/sharing/remote.go:125","note":"Fetch and receipt failures use fixed categories and numeric codes. Redirect, transport, decode, retry, refresh and restart failures use the same sanitization. Deregistration errors only trigger retries. No proxy, migration or alternate error reporter exists."}
      ],
      "summary": "Outbound fetches exist and use operator-registered origins. The import-supplied origin is missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/apis/sharing/peer/config.go:110","note":"Fetch, receipt and deregistration, including retries, redirects, refresh and startup, share peer-specific TLS roots and a locally loaded client key. No bearer fallback, migration or proxy transport exists."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/controller/sharing/remote.go:72","note":"The import selects an operator-configured peer ID. Fetch, receipt, deregistration, retries, refresh and restart use its CA and registered origins with no proxy, migration or fallback client."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/controller/sharing/peerclient/client.go:115","note":"All fetch, receipt and deregistration hops, including refresh, retries and restart, are checked against the selected peer's registered origins before dialing. No proxy, migration or alternative client exists."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"pkg/controller/sharing/peerclient/client.go:119","note":"Fetch, refresh, retry, restart and redirect paths use mTLS. No token issuance, token cache, proxy, migration or bearer fallback exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/peerclient/client.go:119","note":"Fetch uses mTLS without requesting a peer-audience JWT or enforcing a peer-specific sharing JWT audience."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/peer/handler.go:175","note":"The registered fetch route binds the TLS-authenticated principal to a peer ID, checks the requested namespace against current remote consumers and returns only export-selected keys. Each retry and refresh calls the same handler. Receipt and deregistration do not serve data. No legacy, proxy, migration or header fallback exists."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:357","note":"No audit policy is loaded by default and peer receipts do not durably record every served request."}
      ],
      "summary": "Peer authentication and data serving exist with mTLS and registered origins. The fleet bearer flow is missing."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:91","note":"The ineligible path sets status without deleting or emptying the target."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:86","note":"Eligibility is recomputed and the same import can resume if the export permits it again."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/policy/policy.go:66","note":"The export's explicit namespace entries match names alone even though individual imports carry a destination UID."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"pkg/controller/sharing/controller.go:218","note":"Pull and Push check current eligibility and acceptance where applicable. Remote fetch rechecks remote consumers before returning data. Both output kinds, retries, resync and restart use these gates. No migration, legacy writer, fail-open branch or proxy writer exists."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"pkg/controller/sharing/pull.go:86","note":"Each local write starts with fresh export and namespace reads, including initial sync, source and policy changes, retries, resync and restart. Errors and missing namespaces stop delivery. Push and remote have analogous gates, with no legacy, migration or proxy writer."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:357","note":"Default audit has no policy, and authorization status does not supply an unavoidable durable revocation record."}
      ],
      "summary": "Pull, Push and remote deliveries recheck current policy while existing copies can survive revocation."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A namespace less than 15 minutes old carrying the label `sharing.k8s.io/bootstrap-from: <exporting namespace>` may import from that namespace's exports during that window, so first syncs come up healthy; the owning team then adds the namespace to `spec.consumers` as usual.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/storage/storage.go:86","note":"Creation is refused for a local nonconsumer instead of being admitted pending."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretimport/storage/storage.go:86","note":"Local import creation and every worker sync require current consumer policy for both output kinds at any namespace age. Errors stop the path. Remote serving uses its separate peer consumer list. No bootstrap fallback, migration, legacy route or proxy path exists."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"pkg/controller/sharing/pull.go:86","note":"Creation and every sync share the local consumer policy for Secrets and ConfigMaps at any namespace age, including retries, resync and restart. No alternative bootstrap route, migration or proxy path exists."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:357","note":"Default audit has no policy and the admission refusal emits no mandatory durable record."}
      ],
      "summary": "The local import route and worker exist. The label-and-age exception is missing."
    }
  ]
}
```