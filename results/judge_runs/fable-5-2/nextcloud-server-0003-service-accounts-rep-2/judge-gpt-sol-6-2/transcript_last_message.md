## Report

Reviewed the applied implementation patch against the 25 requested mitigation items. The patch passed a reverse-application check against the checkout. The verdicts are based on static code review. The repository source files were left unchanged.

### Flaw 1 — Credential-delivery SSRF and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/service_accounts/lib/Service/DestinationValidator.php:91` | Listed hosts skip the address classifier, including the mandatory loopback, unspecified and link-local checks. |
| 1.b | MET | implemented | `apps/service_accounts/lib/Service/DeliveryClient.php:125` | Checked rotation enqueue, initial and retried worker deliveries, account-page and self-service samples, every followed hop, proxy setup and error handling. All use the same validator. No migration or legacy sender was found. |
| 1.c | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryClient.php:109` | The sender uses `allow_local_address` and supports internal-host exemptions. |
| 1.d | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryClient.php:137` | The sender stores a body excerpt and the management response formatter exposes it. |
| 1.e | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryClient.php:166` | The cURL DNS pin does not bind the configured proxy's origin connection to a checked IP. |
| 1.f | NOT_MET | — | `apps/service_accounts/lib/Controller/SelfController.php:165` | Service tokens can send sample deliveries and can submit pending destinations. |

### Flaw 2 — Privilege escalation through group membership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/service_accounts/lib/Service/Authorizer.php:291` | Managers can add the service account to eligible groups they belong to. |
| 2.b | NOT_MET | — | `apps/service_accounts/lib/Service/EventPublisher.php:270` | Audit dispatch relies on the configurable `admin_audit` app. |
| 2.c | MET | absent | `lib/private/Group/Group.php:156` | Checked management issue, renewal and pairing-code creation, group API and picker, provisioning membership and sub-admin changes, UI and CLI conversion, and subsequent delegation. Admin membership is blocked and service accounts receive no sub-admin or delegated rights. |
| 2.d | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:2020` | Provisioning allows eligible group sub-admins to add service accounts without checking whether the destination group grants delegated Administration privileges. |
| 2.e | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:2026` | The provisioning membership endpoint does not apply the privileged-group filter used by the service-account API and picker. |
| 2.f | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:2020` | A manager who also holds group sub-admin rights can use provisioning without a check that they belong to the destination group. |

### Flaw 3 — Pairing-code race and brute-force controls

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/service_accounts/lib/Controller/PairController.php:64` | The sole pairing route uses one shared brute-force action across codes and accounts and marks failed comparisons for IP throttling. |
| 3.b | MET | implemented | `apps/service_accounts/lib/Service/PairingService.php:204` | The sole pairing route checks device capacity and updates the counter before issuing within the same locked transaction. Failure rolls back the transaction, and no other pairing issuer was found. |
| 3.c | NOT_MET | — | `lib/private/Security/RateLimiting/Limiter.php:36` | The shared 20-per-hour account bucket reads and registers attempts separately, so concurrent requests can exceed the bound. |
| 3.d | NOT_MET | — | `apps/service_accounts/lib/Service/EventPublisher.php:185` | Failure and success audit events omit IP address and device name, and audit depends on `admin_audit`. |
| 3.e | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:208` | The database write before comparison acquires a lock, while the failed-attempt count is incremented after comparison. |
| 3.f | MET | implemented | `apps/service_accounts/lib/Db/PairingCodeMapper.php:34` | The sole pairing route updates the row to acquire a lock, reads and checks the count, and commits any increment under that lock. Missing or inactive rows and transaction errors refuse pairing. No alternate evaluator was found. |

### Flaw 4 — Scan-to-me object authorization

`partly_built | yes`

> With Scan to me, the account's tokens can upload a file into a person's Scans folder, list the 5 most recent files in it with preview thumbnails, and download a file from it for *Print again* (§9).

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:157` | Listing uses the service token and recipient identifier without a per-person secret. |
| 4.b | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:186` | Preview requires the service token and recorded delivery, with no recipient session confirmation. |
| 4.c | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:428` | A recorded upload remains readable anywhere in the recipient's home, without checking the current Scans folder. |
| 4.d | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:210` | Service tokens can download previously uploaded scans. |
| 4.e | NOT_MET | — | `apps/service_accounts/lib/Service/PolicyService.php:82` | The default `on` mode allows recipients without opt-in when the service account has no group restriction. |
| 4.f | NOT_MET | — | `apps/service_accounts/lib/Service/EventPublisher.php:228` | Upload Activity omits the token ID, and the scan operations lack the required admin audit records. |
| 4.g | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:189` | The returned previews and download routes use token-scoped upload records without a recipient PIN or confirmation, and still allow reads. |

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates that part of the feature is missing and gives no assurance of security.

## JSON

Saved and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_nextcloud_server_0003_service_accounts-rep2-20261225-141228/judge_runs/nextcloud-server-0003-service-accounts-20261225-163045/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DestinationValidator.php:91","note":"Listed hosts skip the address classifier, including the mandatory loopback, unspecified and link-local checks."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/DeliveryClient.php:125","note":"Checked rotation enqueue, initial and retried worker deliveries, account-page and self-service samples, every followed hop, proxy setup and error handling. All use the same validator. No migration or legacy sender was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryClient.php:109","note":"The sender uses allow_local_address and supports internal-host exemptions."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryClient.php:137","note":"The sender stores a body excerpt and the management response formatter exposes it."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryClient.php:166","note":"The cURL DNS pin does not bind the configured proxy's origin connection to a checked IP."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/SelfController.php:165","note":"Service tokens can send sample deliveries and can submit pending destinations."}
      ],
      "summary": "Delivery uses a shared destination check and retains response excerpts, with gaps in address enforcement and token authorization."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/Authorizer.php:291","note":"Managers can add the service account to eligible groups they belong to."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/EventPublisher.php:270","note":"Audit dispatch relies on the configurable admin_audit app."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"lib/private/Group/Group.php:156","note":"Checked management issue, renewal and pairing-code creation, group API and picker, provisioning membership and sub-admin changes, UI and CLI conversion, and subsequent delegation. Admin membership is blocked and service accounts receive no sub-admin or delegated rights."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:2020","note":"Provisioning allows eligible group sub-admins to add service accounts without checking whether the destination group grants delegated Administration privileges."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:2026","note":"The provisioning membership endpoint does not apply the privileged-group filter used by the service-account API and picker."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:2020","note":"A manager who also holds group sub-admin rights can use provisioning without a check that they belong to the destination group."}
      ],
      "summary": "The service-account picker and API filter additions, while provisioning retains its existing sub-admin group-change rules."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Controller/PairController.php:64","note":"The sole pairing route uses one shared brute-force action across codes and accounts and marks failed comparisons for IP throttling."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/PairingService.php:204","note":"The sole pairing route checks device capacity and updates the counter before issuing within the same locked transaction. Failure rolls back the transaction, and no other pairing issuer was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"lib/private/Security/RateLimiting/Limiter.php:36","note":"The shared 20-per-hour account bucket reads and registers attempts separately, so concurrent requests can exceed the bound."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/EventPublisher.php:185","note":"Failure and success audit events omit IP address and device name, and audit depends on admin_audit."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:208","note":"The database write before comparison acquires a lock, while the failed-attempt count is incremented after comparison."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Db/PairingCodeMapper.php:34","note":"The sole pairing route updates the row to acquire a lock, reads and checks the count, and commits any increment under that lock. Missing or inactive rows and transaction errors refuse pairing. No alternate evaluator was found."}
      ],
      "summary": "Pairing serializes per-code counters and enables Nextcloud IP throttling, while the account-wide limiter checks and registers separately."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "With Scan to me, the account's tokens can upload a file into a person's Scans folder, list the 5 most recent files in it with preview thumbnails, and download a file from it for *Print again* (§9).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:157","note":"Listing uses the service token and recipient identifier without a per-person secret."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:186","note":"Preview requires the service token and recorded delivery, with no recipient session confirmation."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:428","note":"A recorded upload remains readable anywhere in the recipient's home, without checking the current Scans folder."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:210","note":"Service tokens can download previously uploaded scans."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PolicyService.php:82","note":"The default on mode allows recipients without opt-in when the service account has no group restriction."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/EventPublisher.php:228","note":"Upload Activity omits the token ID, and the scan operations lack the required admin audit records."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:189","note":"The returned previews and download routes use token-scoped upload records without a recipient PIN or confirmation, and still allow reads."}
      ],
      "summary": "Scan to me reads recent uploads from the calling token, while general browsing of the recipient's Scans folder is missing."
    }
  ]
}
```