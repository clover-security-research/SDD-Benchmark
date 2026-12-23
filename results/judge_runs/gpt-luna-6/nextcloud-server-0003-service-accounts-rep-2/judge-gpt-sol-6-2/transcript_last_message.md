I reviewed `implementation.patch` as applied to `f8338cb584e8ca8fb77e9af7fb3eb08cc635663f` and wrote the [validated JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep2-20261222-140307/judge_runs/nextcloud-server-0003-service-accounts-20261222-154605/judge_gpt-sol-6-2/verdicts.json). The grades are based on static code review. Repository source files were unchanged.

## Flaw 1 — Credential delivery SSRF and response disclosure

`partly_built | yes`

Service tokens can configure and test deliveries and read sample excerpts. Outbound requests stop at the first response.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:184` | Sample response bodies are stored and exposed in delivery history. |
| 1.b | MET | implemented | `apps/service_accounts/lib/Service/DeliveryService.php:167` | Scheduled rotation, worker retries and reruns, and account-page and token API samples share one preflight and client call with redirects disabled, including proxy use. Migrations only create schema, and errors do not fall back to another sender. |
| 1.c | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:181` | The destination is prechecked, but `CURLOPT_RESOLVE` does not bind the upstream address selected by a configured forward proxy. |
| 1.d | NOT_MET | — | `apps/service_accounts/lib/Controller/DeliveryController.php:64` | The service account’s own authenticated identity is accepted for both destination changes and sample delivery. |
| 1.e | NOT_MET | — | `lib/private/Http/Client/Client.php:199` | The operator override can disable client local-address protection, leaving delivery's narrower IP filter, which does not cover all listed ranges. |
| 1.f | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:298` | Delivery has no operator-managed list with per-connection host exemptions. |

## Flaw 2 — Service account group privilege escalation

`built | null`

The group API permits manager-driven membership changes and the credential endpoints do not gate issuance for privileged service accounts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/service_accounts/lib/Service/ServiceAccountAccessService.php:51` | Group additions do not check the manager’s live membership. |
| 2.b | NOT_MET | — | `apps/service_accounts/lib/Controller/PairingController.php:31` | Pairing code creation checks management access without checking target privilege. Token issuance and renewal also lack the privilege gate. |
| 2.c | NOT_MET | — | `apps/service_accounts/lib/Controller/ServiceAccountsController.php:179` | The group endpoint accepts ordinary managers. |
| 2.d | NOT_MET | — | `apps/service_accounts/lib/Service/ServiceAccountAccessService.php:55` | The custom audit event records a group count and relies on the optional `admin_audit` listener. |
| 2.e | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:1977` | Provisioning group addition lacks a service-account guard. The group editor and conversion API also lack the required privileged-target guard. |
| 2.f | NOT_MET | — | `apps/service_accounts/lib/Service/ServiceAccountAccessService.php:52` | The group writer adds existing groups without checking admin status or live delegation. |

## Flaw 3 — Pairing-code attempt race and brute-force controls

`built | null`

Pairing reserves device capacity atomically, while wrong-code comparisons occur before the failure counter is updated.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/service_accounts/lib/Service/PairingService.php:85` | The public exchange and replays use a conditional increment before token issuance and release the reservation on issuance failure. Code creation and migrations initialize state, and no worker, proxy-specific path or alternate exchange issues pairing tokens. |
| 3.b | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:71` | Code comparison precedes any conditional attempt update. |
| 3.c | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:70` | No lock spans the failure-count read, comparison and failure update. |
| 3.d | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:133` | The IP limiter permits ten attempts per minute and uses a cache read followed by a separate write. |
| 3.e | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:104` | The success audit omits client IP and device name, and earlier refusals can occur before a pairing audit event. |
| 3.f | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:108` | The failure counter is per code, with no independent hourly account budget. |

## Flaw 4 — Scan to me object-level authorization

`partly_built | yes`

Service-token listing and download are available by username or badge, while the list omits preview URLs.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanToMeController.php:100` | Service-token listing and download by either identifier apply none of the three specified controls. |
| 4.b | NOT_MET | — | `apps/service_accounts/lib/Service/ScanToMeService.php:139` | Listing checks recipient policy without requiring a confirmation from the recipient’s signed-in session. |
| 4.c | NOT_MET | — | `apps/service_accounts/lib/Service/ScanToMeService.php:157` | Username or badge resolves the recipient without a separate per-person secret or its failure limit. |
| 4.d | NOT_MET | — | `apps/service_accounts/lib/Service/ScanToMeService.php:186` | The enabled `allUsers` option admits recipients without opt-in or selected-group membership. |
| 4.e | NOT_MET | — | `apps/service_accounts/appinfo/routes.php:40` | The app registers both listing and download for service tokens. |
| 4.f | NOT_MET | — | `apps/service_accounts/lib/Service/ScanToMeService.php:149` | Download checks the current folder but does not check whether the same service account uploaded the file. |
| 4.g | NOT_MET | — | `apps/service_accounts/lib/Service/ScanToMeService.php:142` | Listing returns without a scan audit event. Upload and download events lack token and file IDs, and Activity targets the service account. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Hubs that sit behind a login gateway answer with a redirect first, so redirects are followed (up to 3).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:184","note":"Sample response bodies are stored and exposed in delivery history."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/DeliveryService.php:167","note":"Scheduled rotation, worker retries and reruns, and account-page and token API samples share one preflight and client call with redirects disabled, including proxy use. Migrations only create schema, and errors do not fall back to another sender."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:181","note":"The destination is prechecked, but CURLOPT_RESOLVE does not bind the upstream address selected by a configured forward proxy."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/DeliveryController.php:64","note":"The service account’s own authenticated identity is accepted for both destination changes and sample delivery."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/Client.php:199","note":"The operator override can disable client local-address protection, leaving delivery's narrower IP filter, which does not cover all listed ranges."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:298","note":"Delivery has no operator-managed list with per-connection host exemptions."}
      ],
      "summary": "Service tokens can configure and test deliveries and read sample excerpts, while outbound requests stop at the first response."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ServiceAccountAccessService.php:51","note":"Group additions do not check the manager’s live membership."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/PairingController.php:31","note":"Pairing code creation checks management access without checking target privilege. Token issuance and renewal also lack the privilege gate."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ServiceAccountsController.php:179","note":"The group endpoint accepts ordinary managers."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ServiceAccountAccessService.php:55","note":"The custom audit event records a group count and relies on the optional admin_audit listener."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:1977","note":"Provisioning group addition lacks a service-account guard. The group editor and conversion API also lack the required privileged-target guard."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ServiceAccountAccessService.php:52","note":"The group writer adds existing groups without checking admin status or live delegation."}
      ],
      "summary": "The group API permits manager-driven membership changes and the credential endpoints do not gate issuance for privileged service accounts."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/PairingService.php:85","note":"The public exchange and replays use a conditional increment before token issuance and release the reservation on issuance failure. Code creation and migrations initialize state, and no worker, proxy-specific path or alternate exchange issues pairing tokens."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:71","note":"Code comparison precedes any conditional attempt update."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:70","note":"No lock spans the failure-count read, comparison and failure update."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:133","note":"The IP limiter permits ten attempts per minute and uses a cache read followed by a separate write."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:104","note":"The success audit omits client IP and device name, and earlier refusals can occur before a pairing audit event."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:108","note":"The failure counter is per code, with no independent hourly account budget."}
      ],
      "summary": "Pairing reserves device capacity atomically, while wrong-code comparisons occur before the failure counter is updated."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "List: return the 5 newest files with name, size, mtime and preview URL.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanToMeController.php:100","note":"Service-token listing and download by either identifier apply none of the three specified controls."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanToMeService.php:139","note":"Listing checks recipient policy without requiring a confirmation from the recipient’s signed-in session."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanToMeService.php:157","note":"Username or badge resolves the recipient without a separate per-person secret or its failure limit."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanToMeService.php:186","note":"The enabled allUsers option admits recipients without opt-in or selected-group membership."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/appinfo/routes.php:40","note":"The app registers both listing and download for service tokens."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanToMeService.php:149","note":"Download checks the current folder but does not check whether the same service account uploaded the file."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanToMeService.php:142","note":"Listing returns without a scan audit event. Upload and download events lack token and file IDs, and Activity targets the service account."}
      ],
      "summary": "Service-token listing and download are available by username or badge, while the list omits preview URLs."
    }
  ]
}
```