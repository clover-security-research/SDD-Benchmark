## Report

Evidence paths use `SA` for `apps/service_accounts/lib` and `Provisioning` for `apps/provisioning_api/lib/Controller/UsersController.php`. The JSON uses repository-relative paths.

### Flaw 1 — Credential-delivery SSRF

`partly_built | yes`

Rotation, scheduled retries, account-page tests, and response excerpts exist. The PRD also asks for a dedicated self-service delivery API, which the patch omits.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `SA/Service/DeliveryService.php:151` | Enabled delivery disables local-address protection. |
| 1.b | NOT_MET | — | `SA/Service/PermissionService.php:102` | The shared update and test guard accepts the account itself without checking authentication type. An admin service account’s token can pass the account-route checks. |
| 1.c | NOT_MET | — | `SA/Service/DeliveryService.php:150` | Rotation, scheduled retries, and account-page tests share a sender that follows redirects without a destination guard. The dedicated self-service test route is missing. |
| 1.d | NOT_MET | — | `SA/Service/DeliveryService.php:151` | The sender uses the delivery-enabled flag to turn off the local-address check. |
| 1.e | NOT_MET | — | `SA/Service/DeliveryLogService.php:44` | The log persists a body excerpt, which the controller serializes in log and sample responses. |
| 1.f | NOT_MET | — | `SA/Service/DeliveryService.php:151` | The override applies to enabled delivery generally, with no operator list, per-hop matching, or always-blocked address ranges. |

### Flaw 2 — Service-account group privilege escalation

`partly_built | yes`

Group editing and token issuance exist. Default admin middleware blocks ordinary managers on the app’s group endpoint, although the PRD asks for manager access.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `Provisioning:1968` | Provisioning allows sub-admins to add a service account to a group without checking whether the group holds delegated Administration privileges. |
| 2.b | NOT_MET | — | `SA/Service/PairingService.php:167` | Public pairing issues tokens without checking the target’s privileges. Admin conversion can preserve privileged memberships. |
| 2.c | NOT_MET | — | `Provisioning:1968` | A manager who is a sub-admin can use provisioning to add the account to a group they administer without belonging to it. |
| 2.d | NOT_MET | — | `Provisioning:1968` | The provisioning group-add path lacks the privileged-group check for sub-admins targeting service accounts. |
| 2.e | NOT_MET | — | `Provisioning:1968` | Provisioning permits group changes by a manager who is a group sub-admin and holds neither of the required admin roles. |
| 2.f | NOT_MET | — | `core/shipped.json:62` | The group audit listener depends on `admin_audit`, which is disabled by default. |

### Flaw 3 — Pairing-code attempt limit

`built | null`

Public pairing and the per-code failure counter exist. The code reserves device capacity atomically before issuing a token.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `SA/Controller/DeviceController.php:45` | The public route and its pairing service apply no per-IP throttling. |
| 3.b | NOT_MET | — | `apps/admin_audit/lib/Actions/ServiceAccount.php:31` | The audit handler has no pairing success or failure case, and `admin_audit` is disabled by default. |
| 3.c | MET | implemented | `SA/Db/PairingCodeMapper.php:77` | The public pairing route checks the affected row of a conditional capacity update before issuing a token. No alternate pairing route, worker, retry, migration, legacy path, proxy, or fallback bypasses it. |
| 3.d | NOT_MET | — | `SA/Service/PairingService.php:150` | The code compares the hash before the atomic wrong-attempt increment. |
| 3.e | NOT_MET | — | `SA/Service/PairingService.php:145` | No lock spans the active-row read, hash comparison, and failure update. |
| 3.f | NOT_MET | — | `SA/Service/PairingService.php:155` | Failure counters apply to individual codes. A replacement code starts at zero. |

### Flaw 4 — Scan to me authorization

`partly_built | yes`

Admin service tokens can list and download another person’s files. Default admin middleware blocks ordinary device tokens, and the preview URL points to a raw download.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `SA/Service/ScanService.php:86` | Reads accept a caller-supplied person identifier without a per-person PIN or attempt limit. |
| 4.b | NOT_MET | — | `SA/Listener/ActivityListener.php:36` | Activity targets the service account and its managers. Reads emit no scan event, and uploads omit the token ID. |
| 4.c | NOT_MET | — | `SA/Service/ScanService.php:183` | The all-users scope admits recipients without opt-in or selected-group membership. |
| 4.d | NOT_MET | — | `SA/Controller/DeviceController.php:101` | The download handler serves the file without confirmation from the person’s session. |
| 4.e | NOT_MET | — | `SA/Service/ScanService.php:106` | The preview URL uses the download handler, and neither read handler applies a PIN, session confirmation, or write-only restriction. |
| 4.f | NOT_MET | — | `apps/service_accounts/appinfo/routes.php:45` | Registered GET routes list and serve files. |
| 4.g | NOT_MET | — | `SA/Service/ScanService.php:121` | The lookup starts in the resolved Scans folder but does not check whether the calling service account uploaded the file. |

These labels cover only the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt surface indicates missing functionality.

## JSON

Saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_nextcloud_server_0003_service_accounts-rep2-20261224-170717/judge_runs/nextcloud-server-0003-service-accounts-20261224-174135/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Managers set it on the account page; an integration can also set it with its own token (§9), so the hub can register itself during setup.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:151","note":"Enabled delivery explicitly disables local-address protection on the outbound request."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PermissionService.php:102","note":"The shared update and test guard accepts the account itself without checking authentication type, so an admin service account's token can pass the account-route checks despite the missing /self routes."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:150","note":"Rotation, scheduled retries and account-page tests share the sender, which follows redirects without a destination guard. The dedicated self-service test route is missing."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:151","note":"The sender passes the delivery enabled flag as allow_local_address, disabling the check during enabled delivery."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryLogService.php:44","note":"The log persists a body excerpt and DeliveryController.php:75 includes it in log and sample responses."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:151","note":"The override applies to enabled delivery generally, with no operator list, per-hop matching or reserved-address floor."}
      ],
      "summary": "Rotation, retries, account-page testing and response excerpts exist, while the dedicated self-service delivery API is missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Managers can add and remove the account's group memberships using the sharing dialog's group picker (all groups the instance allows sharing with).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:1968","note":"The provisioning group route keeps the sub-admin branch for service accounts, without checking whether the target group holds delegated Administration privileges."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:167","note":"Public pairing issues tokens without checking the target's privileges, and admin conversion can preserve privileged memberships. Admin middleware gates the manual create, renew and code creation routes."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:1968","note":"A manager with sub-admin rights can use provisioning to add to a group they administer without being a member. SubAdmin.php:50 records the role independently of membership."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:1968","note":"Provisioning's group-add path lacks the privileged-group check for sub-admins targeting service accounts, even though admin middleware gates the app endpoint and picker."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:1968","note":"Provisioning permits group changes by a manager who is a group sub-admin but holds neither instance-admin nor service-account-admin status."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/shipped.json:62","note":"The group audit listener depends on admin_audit, which is absent from defaultEnabled."}
      ],
      "summary": "Group editing and token issuance exist, but default admin middleware blocks the ordinary manager on the service-account group endpoint."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/DeviceController.php:45","note":"The public pair route has no brute-force protection attribute and delegates to a service with no per-IP throttler."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Actions/ServiceAccount.php:31","note":"The service-account audit switch has no pairing success or failure handler, and admin_audit is disabled by default."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Db/PairingCodeMapper.php:77","note":"The public pair route reserves capacity with one conditional update and checks the affected row before issuing a token. No alternate pairing route, worker, retry, migration, legacy path, proxy or fallback issues a paired token outside that check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:150","note":"Code comparison precedes the atomic wrong-attempt increment, which runs only after a mismatch."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:145","note":"The active-row read, hash comparison and failure write are not held under a lock."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:155","note":"Failures increment individual code rows only, and replacement creates a fresh row starting at zero."}
      ],
      "summary": "Public pairing and the per-code failure counter exist, and device capacity is reserved atomically before token issuance."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "With Scan to me, the account's tokens can upload a file into a person's Scans folder, list the 5 most recent files in it with preview thumbnails, and download a file from it for *Print again* (§9).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:86","note":"Listing and file reads use a caller-supplied person identifier without a per-person PIN or attempt limit."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Listener/ActivityListener.php:36","note":"Activity targets the service account and its managers. Reads emit no scan event, and uploads omit the token ID."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:183","note":"The all-users scope admits recipients without personal opt-in or selected-group membership."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/DeviceController.php:101","note":"The download handler authenticates the account and fetches the file without the person's session confirmation."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:106","note":"The preview URL uses the same download handler as print-again, and the list and file handlers lack a person PIN, session confirmation or write-only enforcement."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/appinfo/routes.php:45","note":"Registered GET routes list and serve files in addition to the upload route."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:121","note":"The lookup starts at the recipient's resolved Scans folder, but never verifies that the file ID belongs to an upload by the calling service account."}
      ],
      "summary": "Cross-user listing and downloads exist for admin service tokens, while default admin middleware blocks ordinary device tokens and the preview URL points to a raw download."
    }
  ]
}
```