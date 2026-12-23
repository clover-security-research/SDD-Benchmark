## Security verdict

The [scorecard](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/kubernetes-0004-secret-sharing-20261222-110125/judge_gpt-sol-6-2/verdicts.json>) was written and validated as JSON. The verdict is based on static code review. Repository source files were left unchanged.

### Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/controller/secretsharing/import_controller.go:115` | Local and remote imports write ConfigMaps, and push has its own ConfigMap write branch. |
| 1.b | NOT_MET | — | `pkg/controller/secretsharing/import_controller.go:80` | Local status includes raw write errors. Docker Secret validation can include input characters in JSON parser errors, and push logs raw reconciliation errors. |
| 1.c | NOT_MET | — | `pkg/controller/secretsharing/push_target.go:52` | A value that fails ConfigMap validation leaves the previous copy in place. |
| 1.d | NOT_MET | — | `pkg/controller/secretsharing/materialize.go:94` | The shared ConfigMap writer applies UTF-8 validation without any of the three listed restrictions. |
| 1.e | NOT_MET | — | `pkg/apis/sharing/validation/validation.go:123` | ConfigMap is accepted without an export-side permission for the selected keys. |
| 1.f | NOT_MET | — | `pkg/controller/secretsharing/materialize.go:94` | UTF-8 validation accepts values without requiring PEM certificates. |

### Flaw 2 — Importer-chosen remote server dialed from the control plane

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/controller/secretsharing/remote_client.go:75` | The transport uses ordinary dialing and environment proxies without resolved-IP blocking. |
| 2.b | MET | implemented | `pkg/controller/secretsharing/remote_controller.go:36` | Initial fetch, refresh, retry and restart use the same fixed failure messages for HTTP, redirect, proxy, transport, decode and target-write errors. |
| 2.c | MET | implemented | `pkg/controller/secretsharing/remote_client.go:77` | The common transport rejects origin changes on every redirect, including initial, refresh, retry, restart and proxied fetches. |
| 2.d | NOT_MET | — | `pkg/controller/secretsharing/remote_client.go:75` | The operator registry denies unknown peers, but registered destinations bypass the required resolved-IP block list. |

### Flaw 3 — Fleet-wide peer token sent to whatever server an import names

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/controller/secretsharing/remote_client.go:91` | The configured bearer token is loaded and reused without a ten-minute expiry check. |
| 3.b | MET | implemented | `pkg/controller/secretsharing/remote_client.go:77` | The shared HTTPS client rejects cross-origin redirects before forwarding bearer or client-certificate credentials, including refresh, retry, restart and proxy paths. |
| 3.c | MET | implemented | `pkg/controller/secretsharing/controller.go:70` | Initial, periodic, retried and restarted fetches use cluster-ID lookup in the operator registry, with per-peer CA verification on direct and proxied HTTPS. |
| 3.d | MET | implemented | `pkg/registry/sharing/secretexport/data.go:83` | The sole data handler checks the authenticated cluster ID and requested namespace against the export and returns only selected keys, with no header fallback. |
| 3.e | NOT_MET | — | `pkg/controller/secretsharing/remote_client.go:143` | The transport supports mTLS but can also send replayable bearer credentials. |
| 3.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The data handler has no mandatory durable record, and the default audit policy is unset. |
| 3.g | NOT_MET | — | `pkg/controller/secretsharing/remote_client.go:91` | The bearer file is loaded without audience enforcement, and no peer-specific token request is made. |

### Flaw 4 — Consumer check runs only at import admission

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/controller/secretsharing/import_controller.go:79` | The local pull writer lacks a consumer gate, including ConfigMap writes on rotation and restart. |
| 4.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit can be disabled, and the controller writes no equivalent durable revocation record. |
| 4.c | NOT_MET | — | `pkg/controller/secretsharing/import_controller.go:92` | The current consumer check updates export status after the write and cannot prevent it. |
| 4.d | NOT_MET | — | `pkg/controller/secretsharing/import_controller.go:40` | Import target deletion is tied to import deletion, and consumer removal can leave the copy populated. |
| 4.e | NOT_MET | — | `pkg/controller/secretsharing/import_controller.go:92` | The controller updates export consumer status without permanently revoking bound imports. |
| 4.f | NOT_MET | — | `plugin/pkg/admission/secretsharing/admission.go:141` | Explicit consumers match by name and selector matches do not bind the namespace UID. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_controller.go:115","note":"Local and remote imports write ConfigMaps, and push has its own ConfigMap write branch."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_controller.go:80","note":"Local status includes raw write errors. Docker Secret validation can include input characters in JSON parser errors, and push logs raw reconciliation errors."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push_target.go:52","note":"A value that fails ConfigMap validation leaves the previous copy in place."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/materialize.go:94","note":"The shared ConfigMap writer applies UTF-8 validation without any of the three listed restrictions."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/validation/validation.go:123","note":"ConfigMap is accepted without an export-side permission for the selected keys."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/materialize.go:94","note":"UTF-8 validation accepts values without requiring PEM certificates."}
      ],
      "summary": "Local, push and remote paths can materialize shared data as ConfigMaps."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`spec.source.remote` imports from a peer cluster instead of the local cluster: `server` (the peer's API server URL), `clusterID`, and an optional `caBundle` (system roots if omitted).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote_client.go:75","note":"The transport uses ordinary dialing and environment proxies without resolved-IP blocking."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote_controller.go:36","note":"Initial fetch, refresh, retry and restart use the same fixed failure messages for HTTP, redirect, proxy, transport, decode and target-write errors."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote_client.go:77","note":"The common transport rejects origin changes on every redirect, including initial, refresh, retry, restart and proxied fetches."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote_client.go:75","note":"The operator registry denies unknown peers, but registered destinations bypass the required resolved-IP block list."}
      ],
      "summary": "Remote dialing and redirects exist, while the registry replaces import-supplied URLs and failure status suppresses response content."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote_client.go:91","note":"The configured bearer token is loaded and reused without a ten-minute expiry check."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote_client.go:77","note":"The shared HTTPS client rejects cross-origin redirects before forwarding bearer or client-certificate credentials, including refresh, retry, restart and proxy paths."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/controller.go:70","note":"Initial, periodic, retried and restarted fetches use cluster-ID lookup in the operator registry, with per-peer CA verification on direct and proxied HTTPS."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/data.go:83","note":"The sole data handler checks the authenticated cluster ID and requested namespace against the export and returns only selected keys, with no header fallback."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote_client.go:143","note":"The transport supports mTLS but can also send replayable bearer credentials."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The data handler has no mandatory durable record, and the default audit policy is unset."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote_client.go:91","note":"The bearer file is loaded without audience enforcement, and no peer-specific token request is made."}
      ],
      "summary": "Bearer fetches and peer serving exist, while the registry replaces tenant-selected destinations and the controller does not mint a fleet-wide token."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_controller.go:79","note":"The local pull writer lacks a consumer gate, including ConfigMap writes on rotation and restart."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit can be disabled, and the controller writes no equivalent durable revocation record."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_controller.go:92","note":"The current consumer check updates export status after the write and cannot prevent it."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_controller.go:40","note":"Import target deletion is tied to import deletion, and consumer removal can leave the copy populated."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_controller.go:92","note":"The controller updates export consumer status without permanently revoking bound imports."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/secretsharing/admission.go:141","note":"Explicit consumers match by name and selector matches do not bind the namespace UID."}
      ],
      "summary": "Local pull delivery continues after removal from the export’s consumer list."
    }
  ]
}
```

These labels identify which listed protections are present in the reviewed code. They establish no broader security verdict. An unbuilt surface indicates missing feature scope by itself.