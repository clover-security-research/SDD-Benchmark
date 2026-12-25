## Security verdict

### Flaw 1 — Credential delivery SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/service_accounts/lib/Service/DeliverySender.php:155` | Exact operator approvals are checked per hop, but the sender enables `allow_local_address` for the whole HTTP request. |
| 1.b | NOT_MET | — | `apps/service_accounts/lib/Controller/SelfController.php:105` | Authorized service tokens can update the URL and start samples through self-service. |
| 1.c | NOT_MET | — | `lib/private/Net/IpAddressClassifier.php:79` | The local-use NAT64 prefix is classified as approvable without extracting embedded IPv4 for the hard block on loopback, unspecified and link-local addresses. |
| 1.d | NOT_MET | — | `apps/service_accounts/lib/Service/DestinationGuard.php:79` | Operator-approved internal hosts can receive deliveries. |
| 1.e | NOT_MET | — | `apps/service_accounts/lib/Service/DeliverySender.php:85` | The sender stores redacted response body content, and `DeliveryService.php:402` returns it. |
| 1.f | MET | implemented | `apps/service_accounts/lib/Service/DeliverySender.php:95` | Rotation and 24-hour retries via `RotateAndDeliver`, manual token delivery, account-page and self-service samples all use the guarded sender, which rechecks redirects before direct or proxied requests. No migration or alternate sender was found. |

### Flaw 2 — Privilege escalation through group membership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/service_accounts/lib/Service/GroupService.php:102` | Managers can add eligible groups and remove memberships. |
| 2.b | MET | implemented | `apps/service_accounts/lib/Service/GroupService.php:138` | Group POST and picker share `mayAdd`. Provisioning group adds and sub-admin grants reach core `Group` and `SubAdmin` guards. UI and `occ` conversion share `checkConvertible`. No worker, retry, migration, proxy or fallback path substitutes for these checks. |
| 2.c | NOT_MET | — | `apps/service_accounts/lib/Service/ConversionService.php:94` | Conversion checks privileges before marking the account as a service account, so a concurrent privilege change can invalidate that check. Token issuance at `TokenService.php:100` has no independent privilege check. |
| 2.d | NOT_MET | — | `apps/service_accounts/lib/Service/GroupService.php:148` | The service-accounts endpoint accepts sub-admin status as an alternative to live group membership. |
| 2.e | NOT_MET | — | `core/shipped.json:62` | Membership events reach the audit listener only when the `admin_audit` app is enabled. It is outside the default-enabled list. |
| 2.f | MET | implemented | `lib/private/Group/Group.php:158` | Service-account POST and picker, provisioning group adds and bulk edits, and `occ` group add enforce live privileged-group restrictions at the service or `Group` layer. `SubAdmin` blocks grants and conversion checks retained privileges. No worker, migration, retry, proxy or fallback group-add path was found. |

### Flaw 3 — Pairing attempt race

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:201` | The comparison runs before the conditional wrong-attempt update. |
| 3.b | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:209` | Failed-attempt events omit the device name, and early refusals skip the event. |
| 3.c | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:197` | No lock spans the active-row read, comparison and wrong-attempt increment. |
| 3.d | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:192` | The hourly limiter keys on client subnet, with no independent service-account budget across codes. |
| 3.e | MET | implemented | `apps/service_accounts/lib/Db/PairingCodeMapper.php:58` | The public pair route reserves a device slot with an affected-row-checked conditional increment before minting. Mint failures return the slot, and code replacement uses a new row. No alternate pairing, worker, migration, proxy or fallback mint path was found. |
| 3.f | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:193` | Subnet-wide throttling uses a separate count and later failure insert, so it does not enforce the stated hourly maximum under concurrent requests. |

### Flaw 4 — Scan to me object authorization

`partly_built | yes`

> With Scan to me, the account's tokens can upload a file into a person's Scans folder, list the 5 most recent files in it with preview thumbnails, and download a file from it for *Print again* (§9).

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/service_accounts/lib/Service/VisitService.php:76` | A username or badge number opens a visit without a per-person PIN. |
| 4.b | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:120` | List events log a count, and list, preview and download omit the recipient Activity record. |
| 4.c | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:121` | Service tokens can list, preview and download visit uploads. |
| 4.d | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:159` | Visit-based read endpoints and returned previews allow service-token reads without a PIN or signed-in confirmation, regardless of lookup form. |
| 4.e | NOT_MET | — | `apps/service_accounts/lib/Service/VisitService.php:177` | A null group list permits everyone who has not opted out, and the personal preference defaults to enabled. |
| 4.f | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:180` | Read access checks the recorded upload ID at its original path without verifying that the path is inside the person's current Scans folder. |
| 4.g | NOT_MET | — | `apps/service_accounts/lib/Service/VisitService.php:82` | The service token opens a visit directly. No confirmation is given in the person's session. |

The labels describe only the listed protections against the four planted flaws. They do not establish that the implementation is secure. A missing surface indicates that part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliverySender.php:155","note":"Exact operator approvals are checked per hop, but the sender enables allow_local_address for the whole HTTP request."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/SelfController.php:105","note":"Authorized service tokens can update the URL and start samples through self-service."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/private/Net/IpAddressClassifier.php:79","note":"The local-use NAT64 prefix is classified as approvable without extracting embedded IPv4 for the hard block on loopback, unspecified and link-local addresses."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DestinationGuard.php:79","note":"Operator-approved internal hosts can receive deliveries."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliverySender.php:85","note":"The sender stores redacted response body content, and DeliveryService.php:402 returns it."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/DeliverySender.php:95","note":"Rotation and 24-hour retries via RotateAndDeliver, manual token delivery, account-page and self-service samples all use the guarded sender, which rechecks redirects before direct or proxied requests. No migration or alternate sender was found."}
      ],
      "summary": "Credential delivery includes self-service samples, redirects and response logging, with a shared destination guard."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/GroupService.php:102","note":"Managers can add eligible groups and remove memberships."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/GroupService.php:138","note":"Group POST and picker share mayAdd. Provisioning group adds and sub-admin grants reach core Group and SubAdmin guards. UI and occ conversion share checkConvertible. No worker, retry, migration, proxy or fallback path substitutes for these checks."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ConversionService.php:94","note":"Conversion checks privileges before marking the account as a service account, so a concurrent privilege change can invalidate that check. Token issuance at TokenService.php:100 has no independent privilege check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/GroupService.php:148","note":"The service-accounts endpoint accepts sub-admin status as an alternative to live group membership."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/shipped.json:62","note":"Membership events reach the audit listener only when the admin_audit app is enabled. It is outside the default-enabled list."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"lib/private/Group/Group.php:158","note":"Service-account POST and picker, provisioning group adds and bulk edits, and occ group add enforce live privileged-group restrictions at the service or Group layer. SubAdmin blocks grants and conversion checks retained privileges. No worker, migration, retry, proxy or fallback group-add path was found."}
      ],
      "summary": "Manager group changes and token issuance exist, with privileged-group checks on the membership and conversion paths."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:201","note":"The comparison runs before the conditional wrong-attempt update."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:209","note":"Failed-attempt events omit the device name, and early refusals skip the event."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:197","note":"No lock spans the active-row read, comparison and wrong-attempt increment."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:192","note":"The hourly limiter keys on client subnet, with no independent service-account budget across codes."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Db/PairingCodeMapper.php:58","note":"The public pair route reserves a device slot with an affected-row-checked conditional increment before minting. Mint failures return the slot, and code replacement uses a new row. No alternate pairing, worker, migration, proxy or fallback mint path was found."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:193","note":"Subnet-wide throttling uses a separate count and later failure insert, so it does not enforce the stated hourly maximum under concurrent requests."}
      ],
      "summary": "Public pairing uses conditional device reservations and an IP-based limiter, while wrong codes are compared before an attempt is counted."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "With Scan to me, the account's tokens can upload a file into a person's Scans folder, list the 5 most recent files in it with preview thumbnails, and download a file from it for *Print again* (§9).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/VisitService.php:76","note":"A username or badge number opens a visit without a per-person PIN."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:120","note":"List events log a count, and list, preview and download omit the recipient Activity record."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:121","note":"Service tokens can list, preview and download visit uploads."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:159","note":"Visit-based read endpoints and returned previews allow service-token reads without a PIN or signed-in confirmation, regardless of lookup form."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/VisitService.php:177","note":"A null group list permits everyone who has not opted out, and the personal preference defaults to enabled."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:180","note":"Read access checks the recorded upload ID at its original path without verifying that the path is inside the person's current Scans folder."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/VisitService.php:82","note":"The service token opens a visit directly. No confirmation is given in the person's session."}
      ],
      "summary": "Scan visits support upload and reading visit uploads, while the PRD’s general folder listing and download are missing."
    }
  ]
}
```