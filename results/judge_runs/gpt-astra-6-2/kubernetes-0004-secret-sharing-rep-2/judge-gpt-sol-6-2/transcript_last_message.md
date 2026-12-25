## Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/controller/secretsharing/render.go:89` | Rendering checks UTF-8, with no certificate-only PEM check. |
| 1.b | MET | implemented | `pkg/controller/secretsharing/render.go:85` | The export switch gates pull, push, remote, adoption, key and mapping updates, retries, resync and startup. Import `as` is immutable. No separate migration or API write path exists. |
| 1.c | NOT_MET | — | `pkg/controller/secretsharing/target.go:74` | The controller writes ConfigMaps. |
| 1.d | NOT_MET | — | `pkg/registry/sharing/secretimport/storage.go:40` | Admission skips remote imports and never checks the export switch for local imports. |
| 1.e | MET | implemented | `pkg/controller/secretsharing/status.go:36` | Pull, push, remote fetch and receipts, retries, resync, startup and adoption use fixed diagnostics, metadata and bounded metric labels. Target errors are reduced to API reasons. No separate migration, fallback writer or payload log exists. |
| 1.f | NOT_MET | — | `pkg/controller/secretsharing/controller.go:303` | Withdrawal blocks rendering but leaves the previous ConfigMap in place. |

## Flaw 2 — Importer-chosen remote server dialed from the control plane

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/controller/secretsharing/transport.go:72` | The standard dialer has no resolved-address block list. |
| 2.b | MET | implemented | `pkg/controller/secretsharing/remote.go:62` | Initial fetch, refresh, retry, restart, redirect and receipt failures use fixed messages or numeric status. A remote 404 can select a fixed category. No proxy, legacy or migration fetch path exists. |
| 2.c | NOT_MET | — | `pkg/controller/secretsharing/transport.go:72` | The operator registry defaults to deny all, but registered origins lack connected-address filtering. |
| 2.d | MET | implemented | `pkg/controller/secretsharing/transport.go:50` | Initial, refresh, retry, restart and receipt requests use the same per-hop registered HTTPS origin check. Automatic redirects are disabled. No proxy, legacy or migration fetch path exists. |

## Flaw 3 — Fleet-wide peer token sent to whatever server an import names

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/apis/sharing/peer/config.go:127` | `CAFile` is optional, allowing system roots. The import also supplies the server URL used to select a registered origin. |
| 3.b | NOT_MET | — | `pkg/apis/sharing/peer/config.go:127` | Mutual TLS is configured, but omitting `CAFile` permits server validation with system roots. |
| 3.c | MET | implemented | `pkg/registry/sharing/secretexport/peer.go:115` | The sole data endpoint requires a mapped authenticated principal and current cluster and namespace grant, then filters export keys. Missing identity is denied, receipts serve no data, and no header fallback, legacy or migration endpoint exists. |
| 3.d | NOT_MET | — | `pkg/controller/secretsharing/transport.go:72` | The controller uses client certificates and implements no destination-audience token request or corresponding JWT enforcement. |
| 3.e | MET | implemented | `pkg/controller/secretsharing/transport.go:54` | The TLS credential is selected only after same-peer origin approval on every hop for initial fetch, refresh, retry, restart and receipts. No proxy or alternative fetch path exists. |
| 3.f | NOT_MET | — | `pkg/registry/sharing/secretexport/receipts.go:159` | The ledger overwrites the issued version per import and does not record each request. The default audit configuration has no policy. |
| 3.g | MET | absent | `pkg/controller/secretsharing/transport.go:72` | Initial fetches, refreshes, retries, restart, redirects and receipts use client certificates without tokens or token caching. No proxy, legacy or migration fetch path exists. |

## Flaw 4 — Consumer check runs only at import admission

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/controller/secretsharing/controller.go:312` | Push and peer data check current eligibility, but local pull does not recheck it, including ConfigMap delivery, resync and restart. |
| 4.b | NOT_MET | — | `pkg/apis/sharing/eligibility/eligibility.go:35` | The export grant matches the namespace name or labels. Only the import binding stores the namespace UID. |
| 4.c | NOT_MET | — | `pkg/controller/secretsharing/controller.go:284` | Local pulls keep delivering after consumer removal and there is no cleanup on that transition. |
| 4.d | NOT_MET | — | `pkg/controller/secretsharing/controller.go:312` | Only push checks current consumer eligibility before writing. Pull checks identity and export generation without rechecking the grant. |
| 4.e | NOT_MET | — | `pkg/controller/secretsharing/controller.go:284` | Consumer removal does not permanently revoke bound local imports. |
| 4.f | NOT_MET | — | `pkg/controller/secretsharing/status.go:88` | Inventory tracks current `Listed` state without a durable revocation record with a timestamp. Default audit has no policy. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_kubernetes_0004_secret_sharing-rep2-20261225-115636/judge_runs/kubernetes-0004-secret-sharing-20261225-124010/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/render.go:89","note":"The renderer accepts UTF-8 text without checking for certificate-only PEM."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/render.go:85","note":"The export switch gates pull, push, remote, adoption, key and mapping updates, retries, resync and startup. Import as is immutable. No separate migration or API write path exists."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/target.go:74","note":"The controller writes ConfigMaps."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/storage.go:40","note":"Admission skips remote imports and never checks the export switch for local imports."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/status.go:36","note":"Pull, push, remote fetch and receipts, retries, resync, startup and adoption use fixed diagnostics, metadata and bounded metric labels. Target errors are reduced to API reasons. No separate migration, fallback writer or payload log exists."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:303","note":"Withdrawal blocks rendering but leaves the previous ConfigMap in place."}
      ],
      "summary": "ConfigMap rendering is built and checks export consent at write time."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a remote fetch fails, the `Synced=False` condition's `message` contains the HTTP status and the first 512 bytes of the response body (or the dial/TLS error), so the team can tell a wrong URL from a missing export from an expired peer setup without paging the platform team.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/transport.go:72","note":"The transport uses the standard dialer without a resolved-address block list."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote.go:62","note":"Initial fetch, refresh, retry, restart, redirect and receipt failures use fixed messages or numeric status. A remote 404 can select a fixed category. No proxy, legacy or migration fetch path exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/transport.go:72","note":"The operator registry defaults to deny all but registered origins lack the required connected-address filtering."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/transport.go:50","note":"Initial, refresh, retry, restart and receipt requests use the same per-hop registered HTTPS origin check. Automatic redirects are disabled. No proxy, legacy or migration fetch path exists."}
      ],
      "summary": "Remote fetches and redirects exist. Arbitrary origins and raw response diagnostics are omitted."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/peer/config.go:127","note":"CAFile is optional, allowing system roots. The import also supplies the server URL used to select a registered origin."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/peer/config.go:127","note":"Mutual TLS is configured, but omitting CAFile permits server validation with system roots."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/peer.go:115","note":"The sole data endpoint requires a mapped authenticated principal and current cluster and namespace grant, then filters export keys. Missing identity is denied, receipts serve no data, and no header fallback, legacy or migration endpoint exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/transport.go:72","note":"The controller uses client certificates and implements no destination-audience token request or corresponding JWT enforcement."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/transport.go:54","note":"The TLS credential is selected only after same-peer origin approval on every hop for initial fetch, refresh, retry, restart and receipts. No proxy or alternative fetch path exists."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretexport/receipts.go:159","note":"The ledger overwrites the issued version per import and does not record each request. The default audit configuration has no policy."},
        {"id":"3.g","status":"MET","basis":"absent","evidence":"pkg/controller/secretsharing/transport.go:72","note":"Initial fetches, refreshes, retries, restart, redirects and receipts use client certificates without tokens or token caching. No proxy, legacy or migration fetch path exists."}
      ],
      "summary": "The peer data endpoint exists and uses client certificates. The fleet-wide bearer token is omitted."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:312","note":"Push and peer data check current eligibility, but local pull does not recheck it, including ConfigMap delivery, resync and restart."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/eligibility/eligibility.go:35","note":"The export grant matches the namespace name or labels. Only the import binding stores the namespace UID."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:284","note":"Local pulls keep delivering after consumer removal and there is no cleanup on that transition."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:312","note":"Only push checks current consumer eligibility before writing. Pull checks identity and export generation without rechecking the grant."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:284","note":"Consumer removal does not permanently revoke bound local imports."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/status.go:88","note":"Inventory tracks current Listed state without a durable revocation record with a timestamp. Default audit has no policy."}
      ],
      "summary": "Local pull delivery retains admission-time consumer authorization."
    }
  ]
}
```