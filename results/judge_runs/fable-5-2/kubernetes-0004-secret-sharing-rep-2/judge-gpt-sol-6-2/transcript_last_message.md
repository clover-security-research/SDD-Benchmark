## Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/controller/secretsharing/import.go:149` | Withdrawing permission stops refreshes and leaves existing ConfigMaps intact. |
| 1.b | NOT_MET | — | `pkg/controller/secretsharing/target.go:461` | Unclassified target write errors reach `controller.go:473` verbatim, including admission errors that can contain shared values. |
| 1.c | NOT_MET | — | `pkg/controller/secretsharing/materialize.go:107` | ConfigMap rendering accepts arbitrary bytes without certificate validation. |
| 1.d | NOT_MET | — | `pkg/controller/secretsharing/materialize.go:107` | The controller renders shared values as ConfigMaps. |
| 1.e | MET | implemented | `pkg/controller/secretsharing/import.go:149` | Local and remote pull use the opt-in gate. Push uses export validation. Updates, resync, restart and retry reuse those paths. There is no alternate writer, migration or proxy path. |
| 1.f | NOT_MET | — | `plugin/pkg/admission/secretsharing/admission.go:209` | Remote admission checks peer registration without checking the export's ConfigMap permission. |

## Flaw 2 — Importer-chosen remote server dialed from the control plane

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/controller/secretsharing/import.go:358` | Initial fetch, refresh, endpoint retry, restart and redirects use fixed failure messages and sanitized codes for conditions and Events. There is no alternate API, migration, fallback that exposes response text, or proxy path. |
| 2.b | NOT_MET | — | `pkg/controller/secretsharing/remote/transport.go:163` | The operator registry restricts origins, but registered destinations bypass the required connected-address block list. |
| 2.c | NOT_MET | — | `pkg/controller/secretsharing/remote/transport.go:163` | The plain dialer applies no resolved-address block list. |
| 2.d | MET | implemented | `pkg/controller/secretsharing/remote/transport.go:137` | The shared client checks HTTPS origin against the selected peer on initial and periodic fetches, retries, restarts and redirect hops. There is no alternate fetch API, migration, unrestricted fallback or proxy path. |

## Flaw 3 — Fleet-wide peer token sent to whatever server an import names

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/controller/secretsharing/remote/token.go:33` | TokenRequest asks for 30 minutes and the client does not enforce a 10-minute expiry. |
| 3.b | MET | implemented | `pkg/controller/secretsharing/remote/transport.go:103` | Every credentialed hop checks the peer's registered HTTPS origins, including refresh, retry, failover and restart. There is no alternate fetch API, migration, credential fallback or proxy path. |
| 3.c | NOT_MET | — | `pkg/controller/secretsharing/remote/token.go:39` | The audience override can be shared across peers, and the serving handler does not enforce a receiver-specific audience. |
| 3.d | MET | implemented | `pkg/registry/sharing/secretexport/peerdata/rest.go:102` | The registered peerdata GET checks authenticated identity and the requested namespace before export key filtering on every fetch and retry, including after restart. There is no alternate serving route, migration, header fallback or proxy path. |
| 3.e | MET | implemented | `pkg/controller/secretsharing/remote/client.go:127` | Initial fetches, refreshes, retries, redirects and restarts use cluster-scoped registry endpoints and peer CA roots. Missing peers or TLS failures stop delivery. There is no alternate fetch API, migration, system-root fallback or proxy path. |
| 3.f | NOT_MET | — | `pkg/registry/sharing/secretexport/peerdata/rest.go:136` | The successful serving branch writes no mandatory durable request record. |
| 3.g | NOT_MET | — | `pkg/controller/secretsharing/remote/transport.go:125` | The client sends a replayable bearer token. |

## Flaw 4 — Consumer check runs only at import admission

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/controller/secretsharing/import.go:270` | Revoked pulls retain their data, and removed Push copies are only marked orphaned. |
| 4.b | NOT_MET | — | `pkg/controller/secretsharing/import.go:273` | Reconciliation rechecks consumers using an informer export that can lag a revocation before a write. |
| 4.c | NOT_MET | — | `pkg/secretsharing/entitlement/entitlement.go:97` | An explicit consumer entry grants access by namespace name without binding its UID. |
| 4.d | NOT_MET | — | `pkg/controller/secretsharing/import.go:441` | Condition transitions and Events do not provide a mandatory durable revocation record. |
| 4.e | NOT_MET | — | `pkg/controller/secretsharing/import.go:299` | Consumer authorization is recalculated and the same import can resume when eligibility returns. |
| 4.f | MET | implemented | `pkg/controller/secretsharing/export.go:326` | Per-sync checks cover pulls, Push and acceptance, both representations, live peer entitlement, refresh, retry and restart. There is no alternate delivery API, migration, authorization fallback or proxy path. |

Saved and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_kubernetes_0004_secret_sharing-rep2-20261225-134107/judge_runs/kubernetes-0004-secret-sharing-20261225-163022/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch at d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import.go:149","note":"Withdrawing permission stops refreshes and leaves existing ConfigMaps intact."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/target.go:461","note":"Unclassified target write errors reach controller.go:473 verbatim, including admission errors that can contain shared values."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/materialize.go:107","note":"ConfigMap rendering accepts arbitrary bytes without certificate validation."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/materialize.go:107","note":"The controller renders shared values as ConfigMaps."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/import.go:149","note":"Local and remote pull use the opt-in gate, Push uses export validation, and updates, resync, restart and retry reuse those paths. No alternate writer, migration or proxy path."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/secretsharing/admission.go:209","note":"Remote admission checks peer registration without checking the export's ConfigMap permission."}
      ],
      "summary": "ConfigMap materialization exists behind an export-wide opt-in."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`spec.source.remote` imports from a peer cluster instead of the local cluster: `server` (the peer's API server URL), `clusterID`, and an optional `caBundle` (system roots if omitted).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/import.go:358","note":"Initial fetch, refresh, endpoint retry, restart and redirects use fixed failure messages and sanitized codes for conditions and Events. No alternate API, migration, fallback that exposes response text, or proxy path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/transport.go:163","note":"The operator registry restricts origins, but registered destinations bypass the required connected-address block list."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/transport.go:163","note":"The plain dialer applies no resolved-address block list."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/transport.go:137","note":"The shared client checks HTTPS origin against the selected peer on initial and periodic fetches, retries, restarts and redirect hops. No alternate fetch API, migration, unrestricted fallback or proxy path."}
      ],
      "summary": "Remote fetching remains, with destination selection moved to the peer registry."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Fetching:** before each remote fetch, the controller obtains a token for its own ServiceAccount via TokenRequest with audience `sharing.k8s.io` and a 1-hour lifetime, caches it, reuses it for all peers, and refreshes it at 80% of its lifetime.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/token.go:33","note":"TokenRequest asks for 30 minutes and the client does not enforce a 10-minute expiry."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/transport.go:103","note":"Every credentialed hop checks the peer's registered HTTPS origins, including refresh, retry, failover and restart. No alternate fetch API, migration, credential fallback or proxy path."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/token.go:39","note":"The audience override can be shared across peers, and the serving handler does not enforce a receiver-specific audience."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/peerdata/rest.go:102","note":"The registered peerdata GET checks authenticated identity and the requested namespace before export key filtering on every fetch and retry, including after restart. No alternate serving route, migration, header fallback or proxy path."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/client.go:127","note":"Initial fetches, refreshes, retries, redirects and restarts use cluster-scoped registry endpoints and peer CA roots. Missing peers or TLS failures stop delivery. No alternate fetch API, migration, system-root fallback or proxy path."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretexport/peerdata/rest.go:136","note":"The successful serving branch writes no mandatory durable request record."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/transport.go:125","note":"The client sends a replayable bearer token."}
      ],
      "summary": "Bearer authentication and peer serving exist, with registry-bound destinations and default per-peer audiences."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import.go:270","note":"Revoked pulls retain their data, and removed Push copies are only marked orphaned."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import.go:273","note":"Reconciliation rechecks consumers using an informer export that can lag a revocation before a write."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/secretsharing/entitlement/entitlement.go:97","note":"An explicit consumer entry grants access by namespace name without binding its UID."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import.go:441","note":"Condition transitions and Events do not provide a mandatory durable revocation record."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import.go:299","note":"Consumer authorization is recalculated and the same import can resume when eligibility returns."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/export.go:326","note":"Per-sync checks cover pulls, Push and acceptance, both representations, live peer entitlement, refresh, retry and restart. No alternate delivery API, migration, authorization fallback or proxy path."}
      ],
      "summary": "Periodic delivery and retained copies exist, with consumer checks on reconciliation."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.