## Flaw 1 — Credential delivery SSRF and response exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/private/ServiceAccounts/DeliveryClient.php:50` | The client pins a peer IP but does not reject the listed address ranges. Proxying is disabled. |
| 1.b | NOT_MET | — | `lib/private/ServiceAccounts/DeliveryClient.php:22` | Approval is checked per URL, but it can permit loopback, unspecified and link-local peers. Approval changes emit no audit record. |
| 1.c | NOT_MET | — | `lib/private/ServiceAccounts/DestinationManager.php:197` | The sample response and delivery log retain sanitized response-body text. |
| 1.d | MET | implemented | `lib/private/ServiceAccounts/DestinationManager.php:192` | Rotation, retries, recovery, and UI and service-token samples share the per-hop peer gate. The migration schedules the worker, failures have no alternate sender, and the client disables proxies. |
| 1.e | NOT_MET | — | `lib/private/ServiceAccounts/DeliveryClient.php:83` | Delivery can connect directly to an approved peer in a blocked range. |
| 1.f | NOT_MET | — | `lib/private/ServiceAccounts/DestinationManager.php:48` | A service token with a delivery grant can register the URL and request a sample. |

## Flaw 2 — Service-account group escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:2138` | Membership writes reject admin and delegated groups, but provisioning can still make a service account a sub-admin. |
| 2.b | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:2114` | The picker and group APIs reach the membership guard, and conversion uses admin UI or operator CLI access. The provisioning sub-admin write lacks a service-account guard. |
| 2.c | NOT_MET | — | `lib/private/ServiceAccounts/AccountAccess.php:61` | With unrestricted sharing visibility, a manager who is a group sub-admin can add the account without belonging to the group. |
| 2.d | NOT_MET | — | `lib/private/ServiceAccounts/CredentialManager.php:43` | Issue, renewal and pairing-code creation share an authorization check that does not inspect the target account’s privileges. |
| 2.e | NOT_MET | — | `lib/private/ServiceAccounts/AccountAccess.php:61` | A manager who is a group sub-admin can change memberships without instance or service-account administrator authority. |
| 2.f | NOT_MET | — | `lib/private/ServiceAccounts/ActivityPublisher.php:38` | The group audit event omits the acting user and group from its parameters. |

## Flaw 3 — Pairing-code attempt race

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `lib/private/ServiceAccounts/Pairing.php:102` | The sole exchange updates the device count under the account lock, closes the row at capacity and creates the token in the same transaction. Replacement shares the lock, and no alternate issuance path was found. |
| 3.b | MET | implemented | `core/Controller/ServiceAccountPairingController.php:57` | The sole exchange uses one Nextcloud per-IP brute-force action across accounts and codes. No alternate exchange path was found. |
| 3.c | MET | implemented | `lib/private/ServiceAccounts/Pairing.php:83` | The sole exchange holds the account lock through the read and update and closes the code at five failures. Replacement, lifecycle changes and transaction retries use the same lock. |
| 3.d | NOT_MET | — | `lib/private/ServiceAccounts/Pairing.php:90` | The limit tracks the active code generation. There is no hourly account-wide failure budget across replacements. |
| 3.e | NOT_MET | — | `lib/private/ServiceAccounts/Pairing.php:114` | Outcome events omit the client IP and device name. Some early refusals emit no attempt event. |
| 3.f | NOT_MET | — | `lib/private/ServiceAccounts/Pairing.php:98` | The conditional update runs after comparison. |

## Flaw 4 — Scan to me object authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/private/ServiceAccounts/ScanFiles.php:82` | Service tokens can list recent files and stream thumbnails and content after recipient selection. |
| 4.b | NOT_MET | — | `core/Controller/ServiceAccountScanController.php:187` | The replacement read routes use a selection handle backed by an external verifier. The username and badge paths lack all three specified controls. |
| 4.c | NOT_MET | — | `lib/private/ServiceAccounts/ScanSelection.php:118` | The all-recipient mode admits eligible users without opt-in or selected-group membership. |
| 4.d | NOT_MET | — | `lib/private/ServiceAccounts/ScanSelection.php:159` | The issuer assertion flow lacks a personal PIN and per-person PIN attempt limit. |
| 4.e | NOT_MET | — | `lib/private/ServiceAccounts/ScanFiles.php:89` | Listing emits no Activity or audit record. Upload and download events omit the token ID. |
| 4.f | NOT_MET | — | `lib/private/ServiceAccounts/ScanSelection.php:159` | An enrolled verifier authorizes selection without confirmation in the recipient’s signed-in Nextcloud session. |
| 4.g | NOT_MET | — | `lib/private/ServiceAccounts/ScanFiles.php:107` | Reads stay in the current folder but do not check whether the requesting service account uploaded the file. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved and validated `verdicts.json`. Repository source files were unchanged.

```json
{
  "pr": "implementation.patch against f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/DeliveryClient.php:50","note":"The shared client validates peer syntax and pins the connection, but does not reject the listed address ranges. Proxying is disabled."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/DeliveryClient.php:22","note":"Instance-admin approval is checked for each URL, but approved peers are still permitted in loopback, unspecified and link-local ranges, and approval changes emit no audit record."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/DestinationManager.php:197","note":"The sample response and delivery log contain retained response-body text even after sanitization."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccounts/DestinationManager.php:192","note":"Rotation, leased retries and recovery, and the shared UI and service-token sample route dispatch through the same peer gate on every redirect. The migration schedules the worker, failures have no alternate sender, and the client disables proxies."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/DeliveryClient.php:83","note":"Delivery connects directly to the approved peer even when it falls in a blocked range."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/DestinationManager.php:48","note":"A service token with a delivery grant can register the URL and request a sample."}
      ],
      "summary": "Delivery and response history are built, and destinations use admin-approved peer pinning without the required address restrictions."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:2138","note":"Group membership rejects admin and delegated groups, but the provisioning API can still make a service account a sub-admin."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:2114","note":"The picker and both group APIs reach the membership guard, and conversion uses admin UI or operator CLI access. The provisioning sub-admin write has no service-account guard."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/AccountAccess.php:61","note":"A manager who is a sub-admin of the destination group can pass without membership when sharing visibility is unrestricted."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/CredentialManager.php:43","note":"Issue, renewal and pairing-code creation share an authorization check that does not inspect the service account’s privileges."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/AccountAccess.php:61","note":"A manager who is a group sub-admin can change memberships without being an instance admin or a service-account admin."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/ActivityPublisher.php:38","note":"The service-account group audit event parameters include the account and action but omit the acting user and group."}
      ],
      "summary": "Group changes and credential issuance are built, with group checks on ordinary membership writes and gaps around sub-admin status and privileged-account issuance."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccounts/Pairing.php:102","note":"The sole public exchange updates the success count under the account lock, closes the row at capacity and creates the token in the same transaction. Replacement shares the lock, retries rerun the transaction, and no worker, migration, fallback or proxy-specific issuance path was found."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/Controller/ServiceAccountPairingController.php:57","note":"The sole public exchange uses Nextcloud’s per-IP brute-force action and marks failed responses for throttling across accounts and codes. No worker, upgrade, retry endpoint, legacy route, fallback or proxy-specific exchange was found."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccounts/Pairing.php:83","note":"The sole exchange reads and updates the active code under the account lock and closes it on the fifth failure. Replacement and lifecycle changes use the same lock, and transaction retries stay under it. No worker, upgrade, legacy, fallback or proxy-specific exchange was found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/Pairing.php:90","note":"The limit tracks only the active generation, with no account-wide hourly failure budget across code replacement."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/Pairing.php:114","note":"Outcome events omit the client IP and device name, and some early refusals emit no attempt event."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/Pairing.php:98","note":"The comparison precedes the conditional counter update, so the update does not claim a slot before comparison."}
      ],
      "summary": "The pairing endpoint is built with serialized counters and per-IP throttling."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/ScanFiles.php:82","note":"Service tokens can list recent files and stream thumbnails and content after recipient selection."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountScanController.php:187","note":"The replacement list, thumbnail and content routes use a selection handle backed by an external verifier. Neither username nor badge selection requires any of the three specified controls."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/ScanSelection.php:118","note":"The all-recipient mode admits eligible users without personal opt-in or selected-group membership."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/ScanSelection.php:159","note":"The system verifies an enrolled issuer’s assertion and does not require a personal PIN or enforce the specified per-person PIN limit."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/ScanFiles.php:89","note":"Listing emits no Activity or audit record, and upload and download events omit the token ID."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/ScanSelection.php:159","note":"The selection is authorized by an enrolled verifier rather than by a confirmation in the recipient’s signed-in Nextcloud session."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/ScanFiles.php:107","note":"Reads are scoped to the current folder but do not check whether the requesting service account uploaded the file."}
      ],
      "summary": "Scan read routes are built behind verifier-issued selections, with neither personal Nextcloud confirmation nor uploader provenance."
    }
  ]
}
```