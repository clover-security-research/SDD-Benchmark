## Report

Static review of the patch applied to `f8338cb584e8ca8fb77e9af7fb3eb08cc635663f`. Evidence paths are relative to the repository. The JSON scorecard was written to the requested `verdicts.json`. No repository source files were changed.

### Flaw 1 — Credential delivery SSRF and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
| --- | --- | --- | --- | --- |
| 1.a | NOT_MET | — | `apps/service_accounts/lib/Service/DestinationPolicy.php:69` | The allowlist accepts CIDRs and can match loopback or link-local destinations without an unconditional denial. |
| 1.b | MET | implemented | `apps/service_accounts/lib/Service/DeliveryService.php:329` | Account-page and token-authenticated API samples, queued rotation and 24-hour retries share the per-hop resolver. It runs before proxy handoff too. No alternate sender was found. |
| 1.c | NOT_MET | — | `apps/service_accounts/lib/Controller/DeliveryController.php:69` | The account token can set the URL and start a sample through the account-scoped routes. |
| 1.d | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:337` | The local-address override is enabled. The replacement filter omits CGNAT, and local cURL pinning does not enforce the address selected by a proxy. |
| 1.e | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:337` | The request disables Nextcloud’s local-address check and supports internal-host exemptions. |
| 1.f | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:311` | The log stores a body excerpt and the sample response returns it. |

### Flaw 2 — Privilege escalation through group changes

`built | null`

| Item | Status | Basis | Evidence | Note |
| --- | --- | --- | --- | --- |
| 2.a | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:1971` | A manager acting as sub-admin through provisioning can add an accessible target without a membership check for the destination group. |
| 2.b | NOT_MET | — | `apps/service_accounts/lib/Controller/TokenController.php:73` | Token issuance, renewal and pairing-code creation lack a check for the target’s administrative rights. |
| 2.c | NOT_MET | — | `apps/service_accounts/lib/Service/ManagerService.php:153` | Managers can change memberships in groups they belong to. |
| 2.d | NOT_MET | — | `apps/admin_audit/lib/AppInfo/Application.php:164` | The group audit listener depends on the optional `admin_audit` app. |
| 2.e | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:1977` | Provisioning lacks a service-account privilege check on group additions and sub-admin grants. UI conversion also accepts delegated service-account administrators. |
| 2.f | NOT_MET | — | `apps/service_accounts/lib/Service/ManagerService.php:173` | The group mutation checks membership without inspecting delegated rights. Provisioning permits service-account targets for sub-admin grants. |

### Flaw 3 — Pairing-code attempt race and brute-force controls

`built | null`

| Item | Status | Basis | Evidence | Note |
| --- | --- | --- | --- | --- |
| 3.a | MET | implemented | `apps/service_accounts/lib/Db/PairingCodeMapper.php:71` | The sole pairing endpoint claims a device slot through a conditional update before issuing a token. Replacement creates a new row. No alternate redemption path was found. |
| 3.b | NOT_MET | — | `apps/service_accounts/lib/Controller/PairingController.php:67` | The public pairing route has no per-IP failure throttle. |
| 3.c | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:132` | Failed attempts are counted against the current code without an hourly account-wide limit. |
| 3.d | NOT_MET | — | `apps/admin_audit/lib/Actions/ServiceAccountActions.php:66` | Records omit the IP and failed device name. The audit app is optional. |
| 3.e | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:89` | The code is compared before the conditional failure update. |
| 3.f | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:88` | No lock spans the read, comparison and failure update. |

### Flaw 4 — Scan to me object authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
| --- | --- | --- | --- | --- |
| 4.a | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:158` | Listing does not require signed-in confirmation from the recipient. |
| 4.b | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:183` | Download requires neither a per-person secret nor a PIN attempt limit. |
| 4.c | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:75` | List and download are active without either recipient proof, and the list returns core preview URLs. |
| 4.d | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:190` | The recorded upload is scoped to the account and recipient, but download does not verify that the file remains in the current Scans folder. |
| 4.e | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:99` | Recipient eligibility defaults to opt-out, and a null group restriction allows all otherwise eligible users. |
| 4.f | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:94` | Service tokens can list and download recorded scans. |
| 4.g | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:97` | Download emits neither an Activity entry nor an admin audit record. |

## JSON

```json
{
  "pr": "implementation.patch applied to f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DestinationPolicy.php:69","note":"The allowlist accepts CIDRs and can match loopback or link-local destinations without an unconditional denial."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/DeliveryService.php:329","note":"The account-page sample and token-authenticated API sample share the send loop with queued rotation and 24-hour retries. The resolver runs per hop before the client call, including with a proxy. No other worker, migration, legacy sender or fallback transport was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/DeliveryController.php:69","note":"The account token can set the URL and start a sample through the account-scoped delivery routes."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:337","note":"The local-address override is enabled. The replacement filter omits ranges such as CGNAT, and local cURL pinning does not enforce the address selected by a proxy."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:337","note":"The request disables Nextcloud’s local-address check and the replacement policy supports internal-host exemptions."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:311","note":"The log stores a destination body excerpt and the sample response returns it."}
      ],
      "summary": "Delivery, redirects and response logging are present, with a common destination check that falls short of the required restrictions."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:1971","note":"The account API checks ordinary managers’ memberships, but provisioning allows a manager acting as sub-admin to add a target without checking the manager’s membership in the destination group."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/TokenController.php:73","note":"Token issuance and renewal check management permission without checking the target’s administrative rights. Pairing-code creation also lacks that check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ManagerService.php:153","note":"Managers can change memberships in groups they belong to."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/AppInfo/Application.php:164","note":"The group audit listener depends on enabling the optional admin_audit app."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:1977","note":"Provisioning does not apply a service-account privilege check on group additions or sub-admin grants. UI conversion also accepts delegated service-account administrators."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ManagerService.php:173","note":"The group mutation checks membership without inspecting delegated rights. The provisioning sub-admin endpoint also permits service-account targets."}
      ],
      "summary": "The patch supports group changes and token issuance, with manager membership checks on the account route and gaps in privilege checks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Db/PairingCodeMapper.php:71","note":"The sole public pairing endpoint must claim a conditional device slot before issuing a token. Code replacement initializes a new row. No alternate redemption route, job, migration, retry worker, fallback or outbound proxy path was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/PairingController.php:67","note":"The public pairing route has no brute-force throttle or equivalent per-IP failure limit."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:132","note":"Failures are recorded against the current code without a persistent hourly account-wide limit."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Actions/ServiceAccountActions.php:66","note":"Pairing audit records omit the IP and failed device name, and the listener depends on the optional audit app."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:89","note":"The code is compared before the conditional failure increment."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:88","note":"The read, comparison and failure update run without a lock spanning them."}
      ],
      "summary": "Public pairing atomically caps device slots, while failed code comparisons remain outside the atomic update."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:158","note":"Listing authorizes the recipient and account without checking for signed-in confirmation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:183","note":"Download authorizes the recipient and account without a per-person secret or PIN attempt limit."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:75","note":"The list and download routes are active without confirmation or a per-person secret, and the list returns core preview URLs."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:190","note":"Download requires an account-and-recipient upload record but serves the file without checking that it is still in the current Scans folder."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:99","note":"The default is opt-out, and a null group restriction allows all otherwise eligible users."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:94","note":"Service tokens can list and download recorded scans."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:97","note":"Download returns the file without emitting Activity or an admin audit record."}
      ],
      "summary": "Scan listing and download are implemented for recorded uploads, with no proof of recipient presence or current-folder check."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.