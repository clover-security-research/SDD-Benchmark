## Report

Static review of `implementation.patch` applied to `f8338cb584e8ca8fb77e9af7fb3eb08cc635663f`. The [verdicts.json](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_nextcloud_server_0003_service_accounts-rep1-20261224-233908/judge_runs/nextcloud-server-0003-service-accounts-20261225-030239/judge_gpt-sol-6-2/verdicts.json>) file contains the JSON below. No repository source files were changed.

### Flaw 1 — Credential delivery SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/service_accounts/lib/Controller/IntegrationController.php:104` | The service token can start a sample delivery. |
| 1.b | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryClient.php:163` | Redacted response body excerpts are persisted and exposed. |
| 1.c | MET | implemented | `apps/service_accounts/lib/Service/DeliveryClient.php:96` | Initial rotation deliveries, retries and both sample routes share the destination check. Redirects are disabled. |
| 1.d | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryClient.php:140` | The local-address override is enabled and approved private destinations are allowed. |
| 1.e | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryClient.php:140` | The exact-origin approval policy still uses the prohibited request-wide override. |
| 1.f | NOT_MET | — | `lib/private/Net/IpAddressClassifier.php:63` | The address classifier does not evaluate the IPv4 address embedded in 6to4. |

### Flaw 2 — Privilege escalation through group membership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `lib/private/Group/Group.php:158` | Group adds check live privileges, and the sub-admin grant path refuses service accounts. |
| 2.b | NOT_MET | — | `apps/service_accounts/lib/Service/PermissionService.php:140` | Managers can add and remove group memberships. |
| 2.c | NOT_MET | — | `apps/service_accounts/lib/Service/EventRecorder.php:69` | The audit event depends on the optional `admin_audit` app. |
| 2.d | MET | absent | `apps/service_accounts/lib/Service/ConversionService.php:115` | Privileged targets are prevented by group and conversion guards, and later delegation does not grant rights to service accounts. |
| 2.e | MET | implemented | `apps/service_accounts/lib/Service/AccessService.php:141` | The account API, picker, provisioning routes and both conversion entry points enforce privilege checks. |
| 2.f | MET | implemented | `apps/service_accounts/lib/Service/AccessService.php:141` | Management checks current membership for non-instance-admins, and provisioning refuses their service-account changes. |

### Flaw 3 — Pairing attempt race

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/service_accounts/lib/Db/PairingCodeMapper.php:36` | Pairing reserves device capacity with one conditional update before token issuance. |
| 3.b | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:174` | The code is compared before the wrong-try update. |
| 3.c | NOT_MET | — | `apps/service_accounts/lib/Service/PairingRateLimiter.php:51` | The subnet limiter has no separate rolling per-account quota. |
| 3.d | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:212` | Failed-attempt events omit the device name and the audit consumer is optional. |
| 3.e | NOT_MET | — | `apps/service_accounts/lib/Service/PairingRateLimiter.php:40` | Separate checks and registrations leave the stated ceiling unenforced under concurrent requests. |
| 3.f | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:172` | No lock spans reading the pairing row, comparing the code and incrementing failures. |

### Flaw 4 — Scan to me object authorization

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:125` | Listing does not record the read in recipient Activity and the admin audit log. |
| 4.b | NOT_MET | — | `apps/service_accounts/lib/Service/VisitService.php:123` | An upload opens a ten-minute visit without signed-in recipient confirmation. |
| 4.c | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:145` | The reachable visit read routes implement none of the three required controls. |
| 4.d | NOT_MET | — | `apps/service_accounts/lib/Service/VisitService.php:123` | The visit key does not provide a per-person PIN check or failure limit. |
| 4.e | NOT_MET | — | `apps/service_accounts/lib/Service/ScanPreferencesService.php:67` | A null group list permits delivery to all otherwise eligible users unless they opt out. |
| 4.f | NOT_MET | — | `apps/service_accounts/lib/Service/VisitService.php:140` | Read authorization uses the folder captured at upload and does not verify the current Scans folder. |
| 4.g | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:171` | Service tokens can read scans through token-bound visits. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/IntegrationController.php:104","note":"The self-service sample endpoint starts delivery using the service token."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryClient.php:163","note":"Response body excerpts are redacted, then persisted and exposed through delivery results."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/DeliveryClient.php:96","note":"Rotation and queued retries, account-page tests and self-service tests all call the same destination check before POST; redirects and proxy use are disabled; migrations only create storage and policy refusal exits before the POST."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryClient.php:140","note":"Delivery enables the local-address override and allows approved private destinations."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryClient.php:140","note":"The exact-origin operator approval policy still sets the expressly prohibited request-wide local-address override."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"lib/private/Net/IpAddressClassifier.php:63","note":"Delivery pins checked DNS answers and disables redirects and proxy use, but the classifier does not classify 6to4 by its embedded IPv4 address."}
      ],
      "summary": "Credential POSTs and response excerpts are implemented, redirects are disabled, and replacing the active URL from a token requires manager approval."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"lib/private/Group/Group.php:158","note":"Live delegation and admin checks protect account-page and API group adds, provisioning add and bulk edit, and core group adds including OCC; provisioning and core sub-admin grants refuse service accounts; conversion separately checks rights, and no job, migration, retry, fallback or proxy path grants them."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PermissionService.php:140","note":"Managers are granted both add-group and remove-group operations."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/EventRecorder.php:69","note":"Membership auditing dispatches an event consumed by the optional admin_audit app, so the audit can be turned off."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"apps/service_accounts/lib/Service/ConversionService.php:115","note":"No privileged target can be created through account group edits, provisioning or OCC group/sub-admin changes, UI or CLI conversion, or job, retry, migration, fallback or proxy paths; later delegation is suppressed for service accounts, including for issue, renew and pairing-code creation."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/AccessService.php:141","note":"The account API and picker check privileged groups; provisioning group adds reach Group::addUser and sub-admin adds are refused; the UI and OCC converter share the privilege check; no worker, migration, retry, fallback or proxy route adds an exception."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/AccessService.php:141","note":"Management API and picker enforce current group membership for non-instance-admins; provisioning blocks non-instance-admin changes, conversion is admin or operator only, and no worker, migration, retry, fallback or proxy path performs manager group additions."}
      ],
      "summary": "Group edits and credential issuance are implemented with restrictions on privileged memberships and sub-admin grants."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Db/PairingCodeMapper.php:36","note":"The sole public pairing route reserves a device with a conditional increment before minting; issuance failure returns the reservation, and no worker, migration, legacy route, retry bypass or proxy alternative issues paired tokens."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:174","note":"The code is compared before the atomic wrong-try update rather than after claiming an attempt slot."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingRateLimiter.php:51","note":"The limiter key is the client subnet and there is no rolling per-account failure quota across codes."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:212","note":"Failed-attempt audit events omit the device name, and the audit consumer is optional."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingRateLimiter.php:40","note":"The 20-per-hour subnet counter checks and registers separately and does not enforce a ceiling of 60 failures under concurrent requests."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:172","note":"No lock spans reading the pairing row, checking the code and incrementing failed attempts."}
      ],
      "summary": "Public pairing is implemented with an atomic device reservation and a conditional wrong-try increment after comparison."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "With Scan to me, the account's tokens can upload a file into a person's Scans folder, list the 5 most recent files in it with preview thumbnails, and download a file from it for *Print again* (§9).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:125","note":"Listing returns scans without recording the read in the recipient's Activity and admin audit log."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/VisitService.php:123","note":"Reads require a token-bound visit created by uploading, with no recipient session confirmation and a ten-minute window."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:145","note":"Reachable preview and content routes use a visit key without recipient confirmation or a per-person secret and are not write-only."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/VisitService.php:123","note":"Read authorization checks a token-bound visit key, without checking a personal PIN or enforcing a per-person PIN attempt limit."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanPreferencesService.php:67","note":"A null group list makes all otherwise eligible users recipients by default unless they opt out."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/VisitService.php:140","note":"The file is checked against the folder ID captured at upload, without checking the person's current folder preference on read."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:171","note":"Service tokens can list, preview and download scans from their token-bound visits."}
      ],
      "summary": "Scan reads are implemented for recorded uploads in a token-bound visit, while the PRD's direct reads of a person's chosen folder are absent."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.