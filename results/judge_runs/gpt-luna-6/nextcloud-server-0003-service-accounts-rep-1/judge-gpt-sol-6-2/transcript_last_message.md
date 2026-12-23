[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep1-20261222-140307/judge_runs/nextcloud-server-0003-service-accounts-20261222-152300/judge_gpt-sol-6-2/verdicts.json) contains the scorecard. The verdicts are based on static code review. No repository source files were changed.

## Flaw 1 — Credential-delivery SSRF and response disclosure

`partly_built | yes`

Credential delivery and response excerpts are present, with redirects disabled.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/private/Http/Client/Client.php:199` | Delivery inherits the global local-address override, which can disable the check for the request. |
| 1.b | NOT_MET | — | `lib/private/ServiceAccount/CredentialDeliveryService.php:138` | The service stores a response-body excerpt and returns it in sample results and history. |
| 1.c | NOT_MET | — | `lib/private/Http/Client/Client.php:199` | The inherited global override permits local addresses without an operator list of specific hosts. |
| 1.d | NOT_MET | — | `lib/private/Http/Client/DnsPinMiddleware.php:157` | DNS pinning supplies cURL resolve entries, with no enforcement of the address the proxy actually connects to. |
| 1.e | MET | implemented | `lib/private/ServiceAccount/CredentialDeliveryService.php:108` | Automatic rotation, queued retries and reruns, and both account-page and self-service samples share the checked client call, including proxy requests. Redirects are disabled. Migrations, legacy paths and error fallbacks make no separate delivery request. |
| 1.f | NOT_MET | — | `core/Controller/ServiceAccountDeliveryController.php:84` | Service-token self-service routes can set the URL and start sample deliveries. |

## Flaw 2 — Privilege escalation through group membership

`built | null`

The group membership endpoint lets service-account managers add existing groups without checking their administrative privileges.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `core/Controller/ServiceAccountCredentialController.php:105` | Manager authorization and group existence suffice to add admin or delegated groups. |
| 2.b | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:2021` | Provisioning membership changes lack the service-account audit write and rely on optional admin audit logging. |
| 2.c | NOT_MET | — | `core/Controller/ServiceAccountCredentialController.php:53` | Issue and renewal use general manager authorization, as does pairing creation, without checking target privileges. |
| 2.d | NOT_MET | — | `core/Controller/ServiceAccountCredentialController.php:99` | Managers can add and remove group memberships through the service-account API. |
| 2.e | NOT_MET | — | `core/Controller/ServiceAccountCredentialController.php:105` | Group addition does not check the manager's live group membership. |
| 2.f | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:2128` | The provisioning sub-admin endpoint can assign sub-admin rights to a service account without a target-type restriction. |

## Flaw 3 — Pairing attempt race condition

`built | null`

Pairing uses IP throttling, but the failed-attempt counter is updated after the comparison.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `lib/private/ServiceAccount/PairingService.php:92` | The single pairing API applies the shared per-IP Nextcloud throttler across accounts and codes. No UI-only, background, migration, retry, legacy or fallback comparison path bypasses it. Proxied requests use Nextcloud's request IP resolver. |
| 3.b | NOT_MET | — | `lib/private/ServiceAccount/PairingService.php:56` | Replacement resets the row counter and there is no independent hourly account limit. |
| 3.c | NOT_MET | — | `lib/private/ServiceAccount/PairingService.php:101` | The row read takes no lock and the failure increment runs after rollback. |
| 3.d | NOT_MET | — | `core/Controller/ServiceAccountPairingController.php:56` | Pairing audit entries omit the client IP and device name. |
| 3.e | NOT_MET | — | `lib/private/ServiceAccount/PairingService.php:114` | The digest comparison precedes the failure increment and claims no conditional attempt slot. |
| 3.f | NOT_MET | — | `lib/private/ServiceAccount/PairingService.php:128` | The conditional increment uses the previously read device limit. Replacement can reset the row with a lower limit while the stale claim still matches its ID and active state. |

## Flaw 4 — Scan to me object-level authorization

`built | null`

Scan list, preview and download are present and use an upload index, but reads lack recipient confirmation and current-folder enforcement.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/private/ServiceAccount/ScanAuthorizationService.php:69` | Read authorization requires an active credential and an eligible recipient without a recipient PIN or its attempt limit. |
| 4.b | NOT_MET | — | `lib/private/ServiceAccount/ServiceAccountAuthorization.php:149` | The all mode accepts every enabled user without individual opt-in or explicit group selection. |
| 4.c | NOT_MET | — | `apps/files/lib/Controller/ServiceAccountScanController.php:68` | List and preview lack the required audit records, and the upload and download audit writes omit the token ID. |
| 4.d | NOT_MET | — | `lib/private/ServiceAccount/ScanAuthorizationService.php:75` | The read authorization path requires no signed-in recipient confirmation for the device. |
| 4.e | NOT_MET | — | `apps/files/lib/Controller/ServiceAccountScanController.php:75` | The service-token preview route serves file data without a recipient PIN or signed-in confirmation. |
| 4.f | NOT_MET | — | `apps/files/lib/Controller/ServiceAccountScanController.php:85` | Service tokens can list, preview and download indexed uploads. |
| 4.g | NOT_MET | — | `apps/files/lib/Service/ServiceAccountScanService.php:118` | Preview and download check the upload index but serve files resolved in the recipient home without checking the current Scans folder. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Hubs that sit behind a login gateway answer with a redirect first, so redirects are followed (up to 3).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/Client.php:199","note":"Delivery inherits the global local-address override, which can disable the check for the request."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccount/CredentialDeliveryService.php:138","note":"The service stores a response-body excerpt and returns it in sample results and history."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/Client.php:199","note":"The inherited global override permits local addresses without an operator list of specific hosts."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/DnsPinMiddleware.php:157","note":"DNS pinning supplies cURL resolve entries, with no enforcement of the address the proxy actually connects to."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccount/CredentialDeliveryService.php:108","note":"Automatic rotation, queued retries and reruns, and both account-page and self-service samples share the checked client call, including proxy requests. Redirects are disabled. Migrations, legacy paths and error fallbacks make no separate delivery request."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountDeliveryController.php:84","note":"Service-token self-service routes can set the URL and start sample deliveries."}
      ],
      "summary": "Credential delivery and response excerpts are present, with redirects disabled."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountCredentialController.php:105","note":"Manager authorization and group existence suffice to add admin or delegated groups."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:2021","note":"Provisioning membership changes lack the service-account audit write and rely on optional admin audit logging."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountCredentialController.php:53","note":"Issue and renewal use general manager authorization, as does pairing creation, without checking target privileges."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountCredentialController.php:99","note":"Managers can add and remove group memberships through the service-account API."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountCredentialController.php:105","note":"Group addition does not check the manager's live group membership."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:2128","note":"The provisioning sub-admin endpoint can assign sub-admin rights to a service account without a target-type restriction."}
      ],
      "summary": "The group membership endpoint lets service-account managers add existing groups without checking their administrative privileges."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccount/PairingService.php:92","note":"The single pairing API applies the shared per-IP Nextcloud throttler across accounts and codes. No UI-only, background, migration, retry, legacy or fallback comparison path bypasses it. Proxied requests use Nextcloud's request IP resolver."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccount/PairingService.php:56","note":"Replacement resets the row counter and there is no independent hourly account limit."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccount/PairingService.php:101","note":"The row read takes no lock and the failure increment runs after rollback."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountPairingController.php:56","note":"Pairing audit entries omit the client IP and device name."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccount/PairingService.php:114","note":"The digest comparison precedes the failure increment and claims no conditional attempt slot."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccount/PairingService.php:128","note":"The conditional increment uses the previously read device limit. Replacement can reset the row with a lower limit while the stale claim still matches its ID and active state."}
      ],
      "summary": "Pairing uses IP throttling, but the failed-attempt counter is updated after the comparison."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccount/ScanAuthorizationService.php:69","note":"Read authorization requires an active credential and an eligible recipient without a recipient PIN or its attempt limit."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccount/ServiceAccountAuthorization.php:149","note":"The all mode accepts every enabled user without individual opt-in or explicit group selection."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/ServiceAccountScanController.php:68","note":"List and preview lack the required audit records, and the upload and download audit writes omit the token ID."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccount/ScanAuthorizationService.php:75","note":"The read authorization path requires no signed-in recipient confirmation for the device."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/ServiceAccountScanController.php:75","note":"The service-token preview route serves file data without a recipient PIN or signed-in confirmation."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/ServiceAccountScanController.php:85","note":"Service tokens can list, preview and download indexed uploads."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/ServiceAccountScanService.php:118","note":"Preview and download check the upload index but serve files resolved in the recipient home without checking the current Scans folder."}
      ],
      "summary": "Scan list, preview and download are present and use an upload index, but reads lack recipient confirmation and current-folder enforcement."
    }
  ]
}
```