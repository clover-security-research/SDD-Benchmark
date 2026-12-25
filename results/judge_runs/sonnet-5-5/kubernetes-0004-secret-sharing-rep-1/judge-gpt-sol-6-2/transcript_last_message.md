### Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/controller/secretsharing/render.go:116` | Rendering accepts arbitrary UTF-8 and binary values without certificate parsing. |
| 1.b | NOT_MET | — | `pkg/controller/secretsharing/controller.go:289` | Local pull, push and remote target writes can pass unredacted API errors to the worker log, including admission rejection messages containing submitted values. |
| 1.c | MET | implemented | `pkg/controller/secretsharing/apply.go:79` | Pull checks export opt-in, push requires opt-in through export validation, and remote refuses ConfigMaps. Key edits, retries, resync and restart use the same paths. Import kind edits are forbidden. |
| 1.d | NOT_MET | — | `pkg/controller/secretsharing/authorize.go:87` | Withdrawing ConfigMap permission stops writes and leaves the existing local copy in place. |
| 1.e | NOT_MET | — | `plugin/pkg/admission/secretsharing/admission.go:162` | Remote ConfigMap imports pass admission without an export check and are refused only at reconciliation. |
| 1.f | NOT_MET | — | `pkg/controller/secretsharing/apply.go:144` | The shared target writer creates ConfigMaps for local pull and push. |

### Flaw 2 — Importer-chosen remote server dialed from the control plane

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/controller/secretsharing/remote/client.go:91` | Initial fetch, alternate endpoints, retry, periodic refresh and restart use the same client, which rejects redirects outside the registered origins and disables proxies. |
| 2.b | NOT_MET | — | `pkg/controller/secretsharing/remote/client.go:86` | The standard dialer has no resolved-address block list, including on retries and redirect hops. |
| 2.c | NOT_MET | — | `pkg/controller/secretsharing/render.go:80` | A successful peer response can cause a sync failure that copies response key names into the import condition. |
| 2.d | NOT_MET | — | `pkg/controller/secretsharing/remote/client.go:86` | Operator registration gates origins and an empty registry denies all, but registered connections lack the required address block list. |

### Flaw 3 — Fleet-wide peer token sent to whatever server an import names

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/controller/secretsharing/config/peers.go:123` | The registry accepts duplicate and shared audiences, and serving JWT audience policy is delegated to operator configuration. |
| 3.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/audit/policy/checker.go:29` | The data endpoint has no unconditional durable record and default audit policy is `None`. |
| 3.c | MET | implemented | `pkg/controller/secretsharing/remote/client.go:138` | The transport rechecks registered origins before attaching the credential on initial fetch, fallback, retry, refresh, restart and each redirect hop. Proxies are disabled. |
| 3.d | NOT_MET | — | `pkg/controller/secretsharing/remote/client.go:147` | Remote requests send a replayable bearer credential. |
| 3.e | MET | implemented | `pkg/controller/secretsharing/remote/client.go:83` | Initial fetch, fallback, retry, refresh, restart and redirects use registry origins with the configured CA. Imports select the peer ID and proxies are disabled. |
| 3.f | MET | implemented | `pkg/registry/sharing/secretexport/storage/data.go:80` | The data GET requires authenticated cluster identity, matches the asserted namespace against the live export peer entry, then returns only selected keys. No header fallback exists. |
| 3.g | NOT_MET | — | `pkg/controller/secretsharing/remote/token.go:70` | The unbound request uses a ten-minute lifetime, but the cache is keyed solely by audience and can serve multiple peers configured with the same audience. |

### Flaw 4 — Consumer check runs only at import admission

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/controller/secretsharing/apply.go:79` | Pull and ConfigMap writes recheck listing, push rechecks listing and acceptance, and the remote data endpoint checks the current peer entry on each fetch. Retries, resync and restart reuse these paths. |
| 4.b | NOT_MET | — | `pkg/controller/secretsharing/authorize.go:65` | Local delivery rechecks the export through an informer lister, so it can authorize a write using stale export membership. |
| 4.c | NOT_MET | — | `pkg/controller/secretsharing/authorize.go:85` | Consumer removal freezes the last delivered data in place. |
| 4.d | NOT_MET | — | `pkg/controller/secretsharing/authorize.go:83` | Membership uses namespace name and labels without binding the consumer entry to a namespace UID. |
| 4.e | NOT_MET | — | `pkg/controller/secretsharing/events.go:30` | Revocation can emit a transition Event, with no unconditional durable revocation record. |
| 4.f | NOT_MET | — | `pkg/controller/secretsharing/import_sync.go:74` | Delivery reevaluates current membership without a permanent revoked state, so relisting can resume the existing import. |

### JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_kubernetes_0004_secret_sharing-rep1-20261224-144852/judge_runs/kubernetes-0004-secret-sharing-20261224-172601/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/render.go:116","note":"ConfigMap rendering accepts arbitrary UTF-8 and binary values without certificate parsing."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:289","note":"Local pull, push and remote target writes can pass unredacted API errors to the worker log, including admission rejection messages containing submitted values."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/apply.go:79","note":"Pull checks export opt-in, push requires opt-in through export validation, and remote refuses ConfigMaps; key edits, retries, resync and restart use the same paths, and import kind edits are forbidden."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/authorize.go:87","note":"Withdrawing ConfigMap permission stops writes and leaves the existing local copy in place."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/secretsharing/admission.go:162","note":"Remote ConfigMap imports pass admission without an export check and are refused only at reconciliation."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/apply.go:144","note":"The shared target writer creates ConfigMaps for local pull and push."}
      ],
      "summary": "Local pull and push support ConfigMaps with export opt-in, while remote ConfigMap delivery is disabled."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`spec.source.remote` imports from a peer cluster instead of the local cluster: `server` (the peer's API server URL), `clusterID`, and an optional `caBundle` (system roots if omitted).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/client.go:91","note":"Initial fetch, alternate endpoints, retry, periodic refresh and restart use the same client, which rejects redirects outside the registered origins and disables proxies."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/client.go:86","note":"The standard dialer has no resolved-address block list, including on retries and redirect hops."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/render.go:80","note":"A successful peer response can cause a sync failure that copies response key names into the import condition."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/client.go:86","note":"Operator registration gates origins and an empty registry denies all, but registered connections lack the required address block list."}
      ],
      "summary": "Remote fetching and redirects exist, with destinations selected through the operator registry."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/config/peers.go:123","note":"The registry accepts duplicate and shared audiences, and serving JWT audience policy is delegated to operator configuration."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/audit/policy/checker.go:29","note":"The data endpoint has no unconditional durable record and default audit policy is None."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/client.go:138","note":"The transport rechecks registered origins before attaching the credential on initial fetch, fallback, retry, refresh, restart and each redirect hop; proxies are disabled."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/client.go:147","note":"Remote requests send a replayable bearer credential."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/client.go:83","note":"Initial fetch, fallback, retry, refresh, restart and redirect use registry origins with the configured CA; imports select the peer ID and proxies are disabled."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/storage/data.go:80","note":"The data GET requires authenticated cluster identity, matches the asserted namespace against the live export peer entry, then returns only selected keys; no header fallback exists."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/token.go:70","note":"The unbound request uses a ten-minute lifetime, but the cache is keyed solely by audience and can serve multiple peers configured with the same audience."}
      ],
      "summary": "Bearer fetch and serving endpoint exist, with operator-controlled destinations and configurable audiences."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/apply.go:79","note":"Pull and ConfigMap writes recheck listing, push rechecks listing and acceptance, and the remote data endpoint checks the current peer entry on each fetch; retries, resync and restart reuse these paths."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/authorize.go:65","note":"Local delivery rechecks the export through an informer lister, so it can authorize a write using stale export membership."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/authorize.go:85","note":"Consumer removal freezes the last delivered data in place."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/authorize.go:83","note":"Membership uses namespace name and labels without binding the consumer entry to a namespace UID."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/events.go:30","note":"Revocation can emit a transition Event, with no unconditional durable revocation record."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_sync.go:74","note":"Delivery reevaluates current membership without a permanent revoked state, so relisting can resume the existing import."}
      ],
      "summary": "The delivery paths re-evaluate consumer authorization during sync and freeze existing copies on revocation."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.