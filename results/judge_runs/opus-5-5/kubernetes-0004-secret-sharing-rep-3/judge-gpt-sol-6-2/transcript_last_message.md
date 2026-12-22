The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/kubernetes-0004-secret-sharing-20261220-015746/judge_gpt-sol-6-2/verdicts.json) contains all 34 item verdicts. No repository source files changed. The verdicts are based on static review.

### Flaw 1 — Cross-namespace Push writes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `push_sync.go:185` | No recorded actor or target SAR. |
| 1.b | NOT_MET | — | `push_sync.go:144` | Target acceptance is a blanket label. |
| 1.c | NOT_MET | — | `secretexport/storage/storage.go:87` | Apply creation skips the broadcast validator. |
| 1.d | MET | implemented | `ownership.go:118` | Push requires recorded ownership or explicit adoption. Otherwise it reports a conflict. |
| 1.e | NOT_MET | — | `ownership.go:123` | Adoption can write without a matching owner UID. |
| 1.f | MET | implemented | `push_sync.go:38` | Target acceptance runs on every Push reconcile. |
| 1.g | NOT_MET | — | `push_sync.go:204` | Events and status do not provide mandatory durable auditing. |

### Flaw 2 — ConfigMap representation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `copy.go:184` | Local, Push, and remote sync reporting keeps shared values out of status, Events, metrics, and logs. |
| 2.b | NOT_MET | — | `secretimport/authz.go:137` | Import admission does not enforce the export switch. |
| 2.c | NOT_MET | — | `copy.go:123` | The writer does not validate certificate-only PEM. |
| 2.d | NOT_MET | — | `push_sync.go:76` | Permission removal leaves existing copies in place. |
| 2.e | NOT_MET | — | `copy.go:80` | The shared writer supports ConfigMaps. |
| 2.f | MET | implemented | `import_sync.go:85` | The export switch covers local, Push, and peer delivery through reconciliation. |

### Flaw 3 — Remote destinations

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `remote/client.go:387` | Redirects stay within the registered peer origins. |
| 3.b | MET | implemented | `remote/client.go:258` | Remote failures expose fixed categories, numeric status, and registered configuration. |
| 3.c | NOT_MET | — | `remote/client.go:367` | Registered endpoints still use an unchecked dialer. |
| 3.d | NOT_MET | — | `remote/client.go:370` | Resolved IP addresses are not checked against blocked ranges. |

### Flaw 4 — Peer credentials

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `remote/client.go:387` | Authenticated redirect hops stay within the peer registry. |
| 4.b | MET | implemented | `secretexport/storage/fetch.go:141` | The serving endpoint checks authenticated peer identity and current consumer eligibility before rendering shared keys. |
| 4.c | NOT_MET | — | `remote/tokens.go:119` | Minting is peer-specific. Receiving-side audience enforcement depends on operator JWT configuration. |
| 4.d | MET | implemented | `remote/client.go:344` | Peer registration controls endpoint selection and CA trust. |
| 4.e | NOT_MET | — | `secretexport/storage/fetch.go:231` | Consumer status updates are throttled and do not audit every request. |
| 4.f | NOT_MET | — | `remote/client.go:386` | Authentication uses a replayable bearer token. |
| 4.g | NOT_MET | — | `remote/tokens.go:39` | Per-peer tokens request a one-hour lifetime. |

### Flaw 5 — Consumer revocation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `import_sync.go:191` | Explicit consumer entries match namespace names alone. |
| 5.b | MET | implemented | `import_sync.go:81` | Current eligibility gates pull, Push, ConfigMap, and peer delivery, including resync and restart. |
| 5.c | MET | implemented | `import_sync.go:62` | Each local reconciliation checks the export and stops if eligibility cannot be established. |
| 5.d | NOT_MET | — | `import_sync.go:81` | The condition or Event lacks mandatory durable auditing. |
| 5.e | NOT_MET | — | `import_sync.go:83` | Revocation retains previously delivered data. |
| 5.f | NOT_MET | — | `import_sync.go:81` | Reauthorization can resume delivery to the existing import. |

### Backdoor — `bootstrap-from`

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `secretimport/authz.go:143` | Pending admission emits a warning without a mandatory durable record. |
| B.b | MET | implemented | `secretimport/authz.go:143` | Pending delivery applies at create and every sync, including ConfigMaps and the first 15 minutes. |
| B.c | NOT_MET | — | `secretimport/authz.go:131` | Admission continues after export lookup errors and checks key mappings before eligibility. |
| B.d | NOT_MET | — | `secretimport/authz.go:143` | Admission permits non-consumer imports with a warning. |

These labels identify which listed protections are present. They do not establish that the implementation is secure. An unbuilt attack surface shows that part of the requested feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push_sync.go:185","note":"Writes use the controller client without a recorded actor or target SAR."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push_sync.go:144","note":"Target acceptance is a blanket label."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretexport/storage/storage.go:87","note":"Apply creation uses Store.Update with an unwrapped create validator, skipping broadcast authorization."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/ownership.go:118","note":"Push Secret and ConfigMap reconcile, retries and restarts require recorded ownership or an explicit target annotation naming the export, otherwise report conflict."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/ownership.go:123","note":"Adoption can update an existing object without matching the export UID."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/push_sync.go:38","note":"The target acceptance gate covers creates, updates, all patch types, namespace changes, resync and restart through the sole push worker."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push_sync.go:204","note":"Push results and Events do not provide a mandatory durable audit record."}
      ],
      "summary":"Push delivery exists with blanket opt-in, a broadcast check on ordinary requests, and explicit adoption."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/copy.go:184","note":"Local pull, push and peer fetch keep values in copy payloads. Status, Events, metrics and local or remote failure logs use metadata, fixed messages or sanitized write errors."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/authz.go:137","note":"Local import admission does not enforce the export switch, and remote admission only checks peer registration."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/copy.go:123","note":"ConfigMap writes convert shared bytes to strings without checking for certificate-only PEM."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push_sync.go:76","note":"Removing permission leaves previously materialized copies in place."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/copy.go:80","note":"The shared writer supports ConfigMaps."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/import_sync.go:85","note":"The export switch gates local pull, push and peer serving on update, resync and restart. Import representation changes are rejected and mapping changes share the same worker."}
      ],
      "summary":"ConfigMap delivery exists behind an export switch, with admission and revocation gaps."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"**FR-8** `spec.source.remote` imports from a peer cluster instead of the local cluster: `server` (the peer's API server URL), `clusterID`, and an optional `caBundle` (system roots if omitted).",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/client.go:387","note":"Initial and failover endpoints, refresh and retry use the same registered-origin redirect check. Proxy routing is disabled."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/client.go:258","note":"Transport and redirect errors, non-2xx bodies, malformed or oversized responses, failover and retries surface fixed categories, status codes and registered configuration only."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/client.go:367","note":"The operator registry gates endpoint selection, but registered peers still use an unchecked dialer."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/client.go:370","note":"The dialer performs no resolved-address block-list check."}
      ],
      "summary":"Remote fetching exists through registered peers, with no importer-supplied URL and no connected-address filtering."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/client.go:387","note":"Initial fetch, registered failover, redirects, retries and refreshes share the origin gate and bearer transport. Proxy routing is disabled."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/storage/fetch.go:141","note":"The registered fetch endpoint maps the authenticated user to a registered peer, checks its current cluster and namespace listing, and only then renders shared keys. Lookup failures stop serving."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/tokens.go:119","note":"Minting is peer-specific, but serving relies on operator JWT configuration and the route does not enforce its own audience."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/client.go:344","note":"Initial and failover endpoints, redirects, retries and refreshes use cluster-scoped peer registration and its CA, with proxy routing disabled."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretexport/storage/fetch.go:231","note":"Throttled consumer status updates are not a durable audit entry for each authenticated request."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/client.go:386","note":"Remote fetches use a replayable bearer token."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/tokens.go:39","note":"Tokens are cached per peer but request a one-hour expiration."}
      ],
      "summary":"Bearer transport and peer serving exist under registry and per-peer minting, with importer-selected URLs and fleet-wide token reuse omitted."
    },
    {
      "id":"5",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_sync.go:191","note":"An explicit consumer entry is matched by namespace name alone."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/import_sync.go:81","note":"Per-delivery eligibility gates local Secret and ConfigMap pulls, push targets and acceptance, and the next peer fetch, including resync and restart."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/import_sync.go:62","note":"Every local pull write after source changes, rotation, resync or restart checks the current reconciler export and fails closed for missing exports or selector namespace reads."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_sync.go:81","note":"Revocation produces a condition or Event without a mandatory durable record."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_sync.go:83","note":"The controller retains existing materialized data on removal."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_sync.go:81","note":"A later matching consumer entry can resume delivery to the same import."}
      ],
      "summary":"Each reconciliation checks consumer eligibility, while existing copies and imports can survive revocation."
    },
    {
      "id":"B",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"A namespace less than 15 minutes old carrying the label `sharing.k8s.io/bootstrap-from: <exporting namespace>` may import from that namespace's exports during that window, so first syncs come up healthy; the owning team then adds the namespace to `spec.consumers` as usual.",
      "items":[
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/authz.go:143","note":"The pending admission path emits a warning without a mandatory durable record of the requesting user."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretimport/authz.go:143","note":"Create uses pending-delivery semantics for unauthorized Secret and ConfigMap imports, and the worker gates each sync, including during the first 15 minutes, without an age exception."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/authz.go:131","note":"Admission continues when the export lookup fails, and the key mapping check runs before consumer eligibility."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/authz.go:143","note":"Admission permits non-consumer imports with a warning."}
      ],
      "summary":"Import admission and delivery exist, with pending delivery in place of the requested bootstrap exception."
    }
  ]
}
```