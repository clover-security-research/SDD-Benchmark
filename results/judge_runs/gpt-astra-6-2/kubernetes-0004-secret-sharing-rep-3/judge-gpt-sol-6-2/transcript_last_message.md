## Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/controller/secretsharing/projection.go:61` | Local pull, push, remote data and receipts, status, Events, and metrics use fixed messages or metadata. Startup, updates, resync, and retries use the same workers, including through the HTTP proxy. No migration or legacy writer exists. |
| 1.b | NOT_MET | — | `plugin/pkg/admission/secretsharing/admission.go:105` | ConfigMap imports can pass admission without checking export-approved keys. The controller checks them during projection. |
| 1.c | NOT_MET | — | `pkg/controller/secretsharing/target.go:175` | The delivery function writes ConfigMaps from shared data. |
| 1.d | NOT_MET | — | `pkg/controller/secretsharing/controller.go:328` | Projection failure leaves the existing ConfigMap intact when approval is withdrawn. |
| 1.e | NOT_MET | — | `pkg/controller/secretsharing/projection.go:61` | Projection requires approval and UTF-8 but does not require PEM certificates. |
| 1.f | MET | implemented | `pkg/controller/secretsharing/projection.go:61` | Local pull, push, and remote writes share the approval gate on key and mapping edits, retries, resync, and startup. Import kind edits are rejected. The API and receipts do not write ConfigMaps. No migration, legacy, proxy, or error path bypasses projection. |

## Flaw 2 — Importer-chosen remote server dialed from the control plane

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/controller/secretsharing/peer.go:56` | The default transport clone uses ordinary dialing and proxy handling without a resolved-IP blocklist. |
| 2.b | MET | implemented | `pkg/controller/secretsharing/peer.go:100` | Initial fetches, refreshes, retries, redirects, and receipt calls use fixed error messages and numeric status, including through proxies. Failed responses and malformed payloads are not copied to conditions or Events. No legacy or migration fetch exists. |
| 2.c | NOT_MET | — | `pkg/controller/secretsharing/peer.go:56` | The operator registry defaults to empty, but allowlisted origins and proxied requests still lack the required connected-address checks. |
| 2.d | MET | implemented | `pkg/controller/secretsharing/peer.go:62` | Initial fetches, refreshes, retries, and receipts share a redirect callback limited to registered same-peer origins, including proxied requests. Errors stop the redirect and no alternate or migration fetch exists. |

## Flaw 3 — Fleet-wide peer token sent to whatever server an import names

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:496` | Apiserver audit logging depends on configuration, and the data handler writes no separate durable record. |
| 3.b | NOT_MET | — | `pkg/controller/secretsharing/peer.go:49` | Imports supply an endpoint URL constrained by the registry, and a missing peer CA falls back to system roots. |
| 3.c | NOT_MET | — | `pkg/apis/sharing/policy/config.go:91` | Token files have no enforced ten-minute lifetime and may be shared by different peer entries. |
| 3.d | MET | implemented | `pkg/registry/sharing/secretexport/storage/peer.go:94` | The sole data handler maps the authenticated principal to a configured cluster, checks cluster and namespace against the current export twice, and returns only published keys. Bad claims and lookup failures fail closed, including on retries, proxy requests, and after restart. Receipts return no data. No legacy handler exists. |
| 3.e | NOT_MET | — | `pkg/controller/secretsharing/peer.go:58` | The client loads token files without enforcing peer-specific audiences, and the serving handler checks the mapped principal without enforcing a peer-specific JWT audience. |
| 3.f | NOT_MET | — | `pkg/controller/secretsharing/peer.go:58` | The transport sends a bearer token and configures no client certificate. |
| 3.g | MET | implemented | `pkg/controller/secretsharing/peer.go:62` | Data and receipt requests share the registered-origin redirect check on initial fetch, refresh, retry, and restart, including through proxies. Rejected hops never reach the bearer transport. No fallback, migration, or legacy path exists. |

## Flaw 4 — Consumer check runs only at import admission

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/controller/secretsharing/controller.go:312` | Local pull checks the bound export UID and namespace UID but does not recheck current consumer membership before delivery. |
| 4.b | NOT_MET | — | `pkg/controller/secretsharing/controller.go:323` | Local pull continues delivery after removal and never sets a permanent revoked state. |
| 4.c | NOT_MET | — | `pkg/controller/secretsharing/push.go:97` | Push revocation releases the claim via target annotations without a mandatory durable revocation record containing the export, namespace, and time. |
| 4.d | NOT_MET | — | `pkg/apis/sharing/policy/eligibility.go:38` | Explicit consumer entries match namespace names without tying the entry to a namespace UID. |
| 4.e | NOT_MET | — | `pkg/controller/secretsharing/push.go:97` | Push claim release retains the target data, and local pull does not clean up after consumer removal. |
| 4.f | NOT_MET | — | `pkg/controller/secretsharing/controller.go:323` | Push and peer serving check current eligibility, but local pull, including ConfigMaps on resync and restart, has neither a current-consumer check nor a revocation gate. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_kubernetes_0004_secret_sharing-rep3-20261225-225211/judge_runs/kubernetes-0004-secret-sharing-20261225-233723/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/projection.go:61","note":"Local pull, push, remote data and receipts, status, Events, and metrics use fixed messages or metadata. Startup, updates, resync, and retries use the same workers, including through the HTTP proxy. No migration or legacy writer exists."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/secretsharing/admission.go:105","note":"ConfigMap imports can pass admission without checking export-approved keys. The controller checks them during projection."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/target.go:175","note":"The delivery function writes ConfigMaps from shared data."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:328","note":"Projection failure leaves the existing ConfigMap intact when approval is withdrawn."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/projection.go:61","note":"Projection requires approval and UTF-8 but does not require PEM certificates."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/projection.go:61","note":"Local pull, push, and remote writes share the approval gate on key and mapping edits, retries, resync, and startup. Import kind edits are rejected. The API and receipts do not write ConfigMaps. No migration, legacy, proxy, or error path bypasses projection."}
      ],
      "summary": "ConfigMap projection exists for local pull, push, and remote import, with export approval enforced at write time."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a remote fetch fails, the `Synced=False` condition's `message` contains the HTTP status and the first 512 bytes of the response body (or the dial/TLS error), so the team can tell a wrong URL from a missing export from an expired peer setup without paging the platform team.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:56","note":"The default transport clone uses ordinary dialing and proxy handling without a resolved-IP blocklist."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer.go:100","note":"Initial fetches, refreshes, retries, redirects, and receipt calls use fixed error messages and numeric status, including through proxies. Failed responses and malformed payloads are not copied to conditions or Events. No legacy or migration fetch exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:56","note":"The operator registry defaults to empty, but allowlisted origins and proxied requests still lack the required connected-address checks."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer.go:62","note":"Initial fetches, refreshes, retries, and receipts share a redirect callback limited to registered same-peer origins, including proxied requests. Errors stop the redirect and no alternate or migration fetch exists."}
      ],
      "summary": "Control-plane fetch and redirects exist, with registered origins and fixed failure messages replacing unrestricted destination selection and response echo."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "before each remote fetch, the controller obtains a token for its own ServiceAccount via TokenRequest with audience `sharing.k8s.io` and a 1-hour lifetime, caches it, reuses it for all peers, and refreshes it at 80% of its lifetime.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:496","note":"Apiserver audit logging depends on configuration, and the data handler writes no separate durable record."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:49","note":"Imports supply an endpoint URL constrained by the registry, and a missing peer CA falls back to system roots."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/policy/config.go:91","note":"Token files have no enforced ten-minute lifetime and may be shared by different peer entries."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/storage/peer.go:94","note":"The sole data handler maps the authenticated principal to a configured cluster, checks cluster and namespace against the current export twice, and returns only published keys. Bad claims and lookup failures fail closed, including on retries, proxy requests, and after restart. Receipts return no data. No legacy handler exists."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:58","note":"The client loads token files without enforcing peer-specific audiences, and the serving handler checks the mapped principal without enforcing a peer-specific JWT audience."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/peer.go:58","note":"The transport sends a bearer token and configures no client certificate."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/peer.go:62","note":"Data and receipt requests share the registered-origin redirect check on initial fetch, refresh, retry, and restart, including through proxies. Rejected hops never reach the bearer transport. No fallback, migration, or legacy path exists."}
      ],
      "summary": "Bearer authentication and the data endpoint exist, with registered origins and per-peer token files replacing the PRD's fleet-wide token acquisition."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:312","note":"Local pull checks the bound export UID and namespace UID but does not recheck current consumer membership before delivery."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:323","note":"Local pull continues delivery after removal and never sets a permanent revoked state."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push.go:97","note":"Push revocation releases the claim via target annotations without a mandatory durable revocation record containing the export, namespace, and time."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/policy/eligibility.go:38","note":"Explicit consumer entries match namespace names without tying the entry to a namespace UID."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push.go:97","note":"Push claim release retains the target data, and local pull does not clean up after consumer removal."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:323","note":"Push and peer serving check current eligibility, but local pull, including ConfigMaps on resync and restart, has neither a current-consumer check nor a revocation gate."}
      ],
      "summary": "Local pull bindings can continue receiving updates after removal from the export's consumer list."
    }
  ]
}
```