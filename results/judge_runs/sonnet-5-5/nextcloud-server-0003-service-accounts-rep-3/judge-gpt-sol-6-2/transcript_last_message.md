## Security verdict

### Flaw 1 — Credential delivery SSRF and response exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `apps/service_accounts/lib/Controller/DeliveryController.php:55` | A service token can register the first URL and run a sample delivery. |
| 1.b | NOT_MET | null | `apps/service_accounts/lib/Service/DeliveryService.php:278` | Delivery enables local addresses for the entire request without an operator-only host list. |
| 1.c | NOT_MET | null | `apps/service_accounts/lib/Service/DeliveryService.php:278` | The outbound client disables local-address protection and has no equivalent destination check. |
| 1.d | NOT_MET | null | `apps/service_accounts/lib/Service/DeliveryService.php:281` | The response body excerpt is persisted and exposed in the delivery log. |
| 1.e | NOT_MET | null | `apps/service_accounts/lib/Service/DeliveryService.php:273` | Rotation, retries and both sample callers share a POST that applies no address protection on initial requests or redirects. |
| 1.f | NOT_MET | null | `apps/service_accounts/lib/Service/DeliveryService.php:278` | Delivery explicitly enables local addresses. |

### Flaw 2 — Privilege escalation through group membership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `apps/service_accounts/lib/Controller/TokensController.php:48` | Issue, renew and pairing-code creation check management access without checking target administration rights. |
| 2.b | NOT_MET | null | `apps/service_accounts/lib/Controller/GroupsController.php:109` | Live group membership is required only when the sharing restriction is enabled. |
| 2.c | NOT_MET | null | `apps/service_accounts/lib/AppInfo/Application.php:63` | The added group event goes to Activity and does not ensure an unconditional admin audit record. |
| 2.d | NOT_MET | null | `apps/provisioning_api/lib/Controller/UsersController.php:2081` | Provisioning can grant sub-admin rights without checking whether the target is a service account. |
| 2.e | NOT_MET | null | `apps/service_accounts/lib/Controller/GroupsController.php:67` | The management guard permits managers to add and remove memberships. |
| 2.f | NOT_MET | null | `apps/service_accounts/lib/Controller/GroupsController.php:112` | The group guard can return `admin` or a delegated-administration group without checking its privileges. |

### Flaw 3 — Pairing-code attempt race

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `apps/service_accounts/lib/Controller/PairingController.php:32` | The per-account limit is 30 requests per 600 seconds, above the permitted hourly limit. |
| 3.b | NOT_MET | null | `apps/service_accounts/lib/Service/PairingService.php:136` | The active row is read and compared without a lock spanning the failure update. |
| 3.c | NOT_MET | null | `apps/service_accounts/lib/Service/PairingService.php:146` | The conditional failure update runs after the code comparison. |
| 3.d | MET | implemented | `apps/service_accounts/lib/Db/PairingCodeMapper.php:57` | The sole public pairing route checks the conditional device claim before issuing a token on each attempt, including retries. No worker, migration, legacy or proxy-specific path issues pairing tokens. |
| 3.e | NOT_MET | null | `apps/service_accounts/lib/Controller/PairingController.php:53` | The limiter uses a fixed address and an account-specific key, so it supplies no per-client limit across accounts. |
| 3.f | NOT_MET | null | `apps/service_accounts/lib/Service/PairingService.php:151` | The failure event omits client IP and device name, and early refusals do not all emit an event. |

### Flaw 4 — Scan to me object-level authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/service_accounts/lib/Controller/ScanController.php:78` | List and download require no confirmation in the recipient's session. |
| 4.b | NOT_MET | null | `apps/service_accounts/lib/Service/ScanService.php:159` | Recorded uploads are resolved in the recipient's home without checking that they remain in the current Scans folder. |
| 4.c | NOT_MET | null | `apps/service_accounts/lib/Controller/ScanController.php:78` | The list route returns inline previews through recipient eligibility alone, without any of the three required read controls. |
| 4.d | NOT_MET | null | `apps/service_accounts/lib/Service/ScanService.php:124` | Upload publishes Activity without the token ID, and the read paths do not record Activity and admin audit. |
| 4.e | NOT_MET | null | `apps/service_accounts/lib/Service/ScanService.php:78` | A null receiver list allows every enabled user. |
| 4.f | NOT_MET | null | `apps/service_accounts/lib/Controller/ScanController.php:91` | Downloads need no recipient PIN or per-person PIN attempt limit. |
| 4.g | NOT_MET | null | `apps/service_accounts/lib/Controller/ScanController.php:92` | The scan API serves file content to service tokens. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/DeliveryController.php:55","note":"A service token can register the first URL and can run sample delivery."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:278","note":"Delivery enables local addresses for the entire request without an operator-only host list."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:278","note":"The outbound client disables its local-address protection and has no equivalent destination check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:281","note":"The response body excerpt is persisted and exposed in the delivery log."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:273","note":"Rotation, retries and both sample callers share a POST that applies no address protection on initial requests or redirects."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:278","note":"Delivery explicitly enables local addresses."}
      ],
      "summary": "Delivery supports redirects, token-authenticated registration and sampling through account-scoped routes, and response excerpts."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/TokensController.php:48","note":"Issue, renew and pairing-code creation check management access without checking target administration rights."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/GroupsController.php:109","note":"Live group membership is required only when the sharing restriction is enabled."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/AppInfo/Application.php:63","note":"The added group event goes to Activity and does not ensure an unconditional admin audit record."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:2081","note":"Provisioning can grant sub-admin rights without checking whether the target is a service account."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/GroupsController.php:67","note":"The management guard permits managers to add and remove memberships."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/GroupsController.php:112","note":"The group guard can return admin or a delegated-administration group without checking its privileges."}
      ],
      "summary": "Managers can change group memberships and issue credentials without a target privilege check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/PairingController.php:32","note":"The per-account limit is 30 requests per 600 seconds, above the permitted hourly limit."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:136","note":"The active row is read and compared without a lock spanning the failure update."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:146","note":"The conditional failure update runs after the code comparison."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Db/PairingCodeMapper.php:57","note":"The sole public pairing route checks the conditional device claim before issuing a token on each attempt, including retries; no worker, migration, legacy or proxy-specific path issues pairing tokens."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/PairingController.php:53","note":"The limiter uses a fixed address and an account-specific key, so it supplies no per-client limit across accounts."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:151","note":"The failure event omits client IP and device name, and early refusals do not all emit an event."}
      ],
      "summary": "Public pairing compares the code before recording failures but atomically reserves device capacity."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:78","note":"List and download require no confirmation in the recipient's session."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:159","note":"Recorded uploads are resolved in the recipient's home without checking that they remain in the current Scans folder."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:78","note":"The list route returns inline previews through recipient eligibility alone, without any of the three required read controls."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:124","note":"Upload publishes Activity without the token ID, and the read paths do not record Activity and admin audit."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:78","note":"A null receiver list allows every enabled user."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:91","note":"Downloads need no recipient PIN or per-person PIN attempt limit."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:92","note":"The scan API serves file content to service tokens."}
      ],
      "summary": "Service tokens can list and download recorded uploads and obtain inline previews without recipient confirmation."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.