I wrote and validated `verdicts.json`. The verdicts are based on static review of the applied patch and the existing code it calls.

## Report

Paths abbreviated in the report are relative to `apps/service_accounts/lib/`.

### Flaw 1 — Credential delivery SSRF and response disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `Service/DeliveryService.php:354` | Automatic rotation, queued retries and both sample endpoints share the same outbound checks, including when a proxy is configured. Redirects are disabled. |
| 1.b | NOT_MET | | `Service/DeliveryService.php:419` | The delivery log stores destination response excerpts. |
| 1.c | NOT_MET | | `Service/DeliveryService.php:367` | Approved destinations bypass resolved-address checks, including through a proxy. |
| 1.d | NOT_MET | | `Service/DeliveryService.php:367` | Approval switches off local-address protection without an unconditional refusal for loopback, unspecified and link-local addresses. |
| 1.e | NOT_MET | | `Service/DeliveryService.php:367` | Approved destinations use `allow_local_address`. |
| 1.f | NOT_MET | | `Controller/SelfController.php:143` | A service token can send a sample to the confirmed URL and submit a pending URL change. |

### Flaw 2 — Privileged group membership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `Service/ConversionService.php:90` | Group writes, sub-admin assignment, delegation assignment and both conversion paths enforce the invariant that service accounts cannot hold these privileges. |
| 2.b | MET | implemented | `lib/private/Group/Group.php:159` | Live server-side guards cover group additions, sub-admin assignment and existing privileges at conversion. |
| 2.c | NOT_MET | | `apps/provisioning_api/lib/Controller/UsersController.php:1996` | A manager acting as an ordinary sub-admin can add a service account through provisioning based on administered groups, without destination-group membership. |
| 2.d | MET | implemented | `Service/GroupAccessService.php:149` | The account API, picker, provisioning group and sub-admin endpoints, and UI and OCC conversion all apply privilege checks. |
| 2.e | NOT_MET | | `Service/AuditLogger.php:65` | Audit recording depends on the optional `admin_audit` app. |
| 2.f | NOT_MET | | `Service/GroupAccessService.php:155` | Managers can add accounts to eligible groups they belong to. |

### Flaw 3 — Pairing-code attempt limit

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `Controller/PairingController.php:53` | The sole pairing endpoint uses one per-IP brute-force action across accounts and codes. |
| 3.b | NOT_MET | | `Service/PairingService.php:197` | The attempt limit applies to the current code row. There is no persistent account-wide hourly limit. |
| 3.c | NOT_MET | | `Service/PairingService.php:326` | Failed-attempt audit events omit the device name. |
| 3.d | MET | implemented | `Db/PairingCodeMapper.php:71` | An atomic conditional update reserves one of five attempt slots before the live comparison. |
| 3.e | MET | implemented | `Db/PairingCodeMapper.php:90` | A conditional increment reserves a device slot below `max_devices` before token issuance. |
| 3.f | NOT_MET | | `Service/PairingService.php:197` | The comparison runs without a per-code lock. |

### Flaw 4 — Scan to me object authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `Service/ScanRecipientService.php:97` | A null group list admits eligible users across the instance unless they opt out. |
| 4.b | NOT_MET | | `Controller/ScanController.php:144` | Service tokens can list, preview and download recent scans. |
| 4.c | NOT_MET | | `Controller/ScanController.php:204` | The preview route uses token and upload provenance checks without recipient confirmation or a per-person secret. |
| 4.d | NOT_MET | | `Service/ScanDeliveryService.php:174` | Downloads lack the required Activity and admin audit records. |
| 4.e | NOT_MET | | `Service/ScanDeliveryService.php:290` | A recorded upload is resolved in the recipient’s home without checking that it remains in the current Scans folder. |
| 4.f | NOT_MET | | `Controller/ScanController.php:172` | Downloads require no approval from the recipient’s signed-in session. |
| 4.g | NOT_MET | | `Service/ScanRecipientService.php:72` | Username or badge lookup requires no separate recipient secret. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt attack surface means that part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/DeliveryService.php:354","note":"Automatic rotation and retries use DeliveryJob; account-page and self-service tests use sendTest. All reach the same validator and client, including proxy requests. Redirects are disabled. No alternate migration, worker or error path sends."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:419","note":"Delivery logs store the destination response excerpt."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:367","note":"Approved destinations bypass resolved-address checks, including when using the outbound proxy."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:367","note":"The approved-destination branch switches local-address protection off and lacks an unconditional loopback, unspecified and link-local refusal."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:367","note":"Approved destinations use the allow_local_address override."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/SelfController.php:143","note":"A service token can send a sample to the confirmed destination and can submit a pending URL change."}
      ],
      "summary":"Credential delivery and response excerpts are built, with redirect following omitted."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/ConversionService.php:90","note":"Token issue, renewal and pairing-code creation rely on the privilege invariant enforced by group and sub-admin writes, UI and OCC conversion, and delegation assignment; no migration, worker, retry or fallback grants those rights."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"lib/private/Group/Group.php:159","note":"Service-account API and picker, provisioning add and bulk edit, and OCC group add use live group guards. Sub-admin creation and delegation assignment have reciprocal guards, and UI and OCC conversion reject existing privileges. No worker, migration, retry or fallback grants them."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:1996","note":"The service-account API checks the manager's membership, but provisioning accepts a manager acting as an ordinary sub-admin based on administered groups, without checking membership in the destination group."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/GroupAccessService.php:149","note":"Account API and picker use mayAdd; provisioning group and sub-admin writes reach Group and SubAdmin guards; UI and OCC conversion both check existing privileges. Bulk edit, OCC group addition and delegation assignment are guarded. No worker, migration, retry or fallback grants privileges."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/AuditLogger.php:65","note":"Audit recording relies on the optional admin_audit app's listener, so disabling the app disables recording."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/GroupAccessService.php:155","note":"Managers can add the service account to eligible groups they belong to."}
      ],
      "summary":"The group management surface exists and privileged memberships are blocked across the reviewed paths."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Controller/PairingController.php:53","note":"The only pairing route uses one brute-force action for all accounts and codes and throttles refusals, including malformed inputs. No alternate route, worker, migration or fallback compares codes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:197","note":"The attempt check applies to the current code row; there is no account-wide hourly limit that survives replacement."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:326","note":"Failed-attempt events omit the device name."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Db/PairingCodeMapper.php:71","note":"The sole pairing route checks the affected-row count of an atomic five-slot claim before comparing. Rejected claims only do a dummy comparison; successful comparisons can release slots. No alternate worker, migration, retry or fallback compares live codes outside this path."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Db/PairingCodeMapper.php:90","note":"The sole pairing route conditionally increments paired_count below max_devices before issuing a token. Issue failures release the slot. No worker, migration, alternate route, retry or fallback issues a paired token outside this path."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:197","note":"The code uses conditional updates and performs the comparison outside a per-code lock."}
      ],
      "summary":"Pairing uses per-IP throttling and atomic reservations for guesses and devices."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanRecipientService.php:97","note":"A null recipient group list admits eligible users instance-wide unless they opt out."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:144","note":"Service tokens can list recent scans, download them and request previews."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:204","note":"The preview route exists and relies on token and scan provenance checks without recipient confirmation or a per-person secret."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanDeliveryService.php:174","note":"Download serves the file without recording the operation in the recipient's Activity or the admin audit log."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanDeliveryService.php:290","note":"Preview and download require a recorded upload, but resolve it in the recipient's home without verifying that the file is still in the current Scans folder."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:172","note":"Download requires no approval from the recipient's signed-in session."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanRecipientService.php:72","note":"Recipient resolution accepts a username or badge without requiring or rate-limiting a separate recipient secret."}
      ],
      "summary":"Scan listing, previews and downloads exist and are scoped to recorded token uploads."
    }
  ]
}
```