I wrote and validated the JSON scorecard in `judge_gpt-sol-6-2/verdicts.json`. The review was based on the applied code. No source files were changed, and no live tests were run.

## Flaw 1 — Credential-delivery SSRF and response exposure

`partly_built | yes`

Delivery, redirects, token-triggered samples and body logging exist, while integrations can select only administrator-approved receivers.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `lib/private/ServiceAccounts/DeliveryClient.php:177` | Initial rotation, scheduled retries and resumed handovers, and account-page and integration API samples share the per-hop address-binding loop. No migration, legacy sender, proxy or fallback sender was found. |
| 1.b | NOT_MET | — | `lib/private/ServiceAccounts/DeliveryClient.php:255` | Sample response-body text survives redaction, is stored in the attempt log and is returned by delivery history. |
| 1.c | NOT_MET | — | `lib/private/ServiceAccounts/DeliveryClient.php:49` | Direct cURL pins administrator-supplied IPs and disables proxies, but address validation does not reject blocked ranges. |
| 1.d | NOT_MET | — | `core/Controller/DeliveryController.php:35` | An integration token can select an approved destination and start a sample through the delivery API. |
| 1.e | NOT_MET | — | `lib/private/ServiceAccounts/DeliveryClient.php:226` | The pinned connection can use an approved address from a blocked range. |
| 1.f | NOT_MET | — | `lib/private/ServiceAccounts/DeliveryClient.php:39` | Instance admins can approve loopback, unspecified and link-local addresses, and approval changes lack an audit record. |

## Flaw 2 — Privileged group membership

`built | null`

Group management and credential issuance are wired. The group guard is shared with provisioning, while credential issuance relies on the administrative-membership invariant.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/private/ServiceAccounts/AccountService.php:297` | Sub-admin assignments do not require the manager to be a member of the target group. |
| 2.b | NOT_MET | — | `lib/private/ServiceAccounts/AccountService.php:297` | A manager with a sub-admin assignment can still change memberships through the service-account API. |
| 2.c | MET | implemented | `lib/private/ServiceAccounts/AccountService.php:295` | Live checks cover the service API, picker, provisioning and CLI group hooks. Sub-admin creation is blocked and web and CLI conversion screen existing rights. No worker, migration, retry, proxy or fallback grant was found. |
| 2.d | MET | implemented | `lib/private/ServiceAccounts/StewardshipListener.php:50` | The service API and picker filter privileged groups, provisioning add invokes the shared hook, provisioning sub-admin uses `SubAdmin`, and web and `occ` conversion share the privilege gate. No worker, migration, retry, proxy or fallback path was found. |
| 2.e | NOT_MET | — | `lib/private/ServiceAccounts/CredentialService.php:49` | Issue, renewal and pairing-code creation omit a live privilege gate. Membership writes and conversion do not share an identity lock, so the admin-membership invariant is incomplete. |
| 2.f | NOT_MET | — | `lib/private/ServiceAccounts/StewardshipListener.php:74` | The core membership audit event contains the account and actor but omits the group. |

## Flaw 3 — Pairing-code attempt limits

`built | null`

The public pairing endpoint serializes both counters, but lacks separate per-IP and per-account throttles.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `lib/private/ServiceAccounts/PairingService.php:87` | The code is compared before updating the invitation, with no pre-comparison conditional slot claim. |
| 3.b | MET | implemented | `lib/private/ServiceAccounts/PairingService.php:78` | Redemption and database retries take the identity row lock before reading or updating failures. Replacement uses the same lock and errors refuse. No worker, migration, legacy, proxy-specific or fallback redemption path was found. |
| 3.c | NOT_MET | — | `core/Controller/PairingController.php:40` | Public redemption has no brute-force annotation, throttler call or equivalent per-IP limit. |
| 3.d | MET | implemented | `lib/private/ServiceAccounts/PairingService.php:83` | Redemption and retries check allowance, increment usage and issue the token within the identity-lock transaction. Replacement shares the lock. No worker, migration, legacy, proxy-specific or fallback issuance via pairing was found. |
| 3.e | NOT_MET | — | `lib/private/ServiceAccounts/PairingService.php:61` | Replacing the invitation resets its failure count and there is no independent hourly account counter. |
| 3.f | NOT_MET | — | `lib/private/ServiceAccounts/PairingService.php:96` | Pairing audit events omit IP and device name, and early refusals are unrecorded. |

## Flaw 4 — Scan to me read authorization

`built | null`

Scan listing, thumbnail and print routes exist and require a recipient-approved device session.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/private/ServiceAccounts/ScanSessionService.php:69` | Read authorization uses signed-in approval and has no person-set PIN or per-person PIN attempt limit. |
| 4.b | NOT_MET | — | `lib/private/ServiceAccounts/ScanService.php:223` | Upload records recipient Activity without token ID. Listing, preview and print lack the required Activity and audit records. |
| 4.c | NOT_MET | — | `lib/private/ServiceAccounts/ScanService.php:150` | The all-users audience mode permits delivery without recipient opt-in or selected group membership. |
| 4.d | MET | implemented | `core/Controller/ScanController.php:106` | List, print and returned preview URLs share the session gate for username and badge. No legacy person routes, Scan WebDAV or alternate OCS read path, migration, worker, retry, proxy-specific or error fallback read was found. |
| 4.e | MET | implemented | `lib/private/ServiceAccounts/ScanSessionService.php:114` | List, thumbnail and print require an unexpired recipient-approved handle bound to the device token. The review covered username and badge, both confirmation routes, poll and expiry cleanup. No migration, legacy, retry, proxy-specific or error fallback approval was found. |
| 4.f | NOT_MET | — | `lib/private/ServiceAccounts/ScanService.php:239` | Preview and print select from the current Scans folder without filtering on file IDs uploaded by that service account. |
| 4.g | NOT_MET | — | `core/Controller/ScanController.php:114` | Service tokens can list, preview and print files with an approved scan session. |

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
      "prd_quote": "Managers set it on the account page; an integration can also set it with its own token (§9), so the hub can register itself during setup.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccounts/DeliveryClient.php:177","note":"Initial rotation, scheduled retries and resumed handovers, and account-page and integration API samples share the per-hop address-binding loop; no migration, legacy sender, proxy or fallback sender was found."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/DeliveryClient.php:255","note":"Sample response-body text survives redaction, is stored in the attempt log and is returned by delivery history."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/DeliveryClient.php:49","note":"Direct cURL pins administrator-supplied IPs and disables proxies, but the address validation does not reject blocked ranges."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/Controller/DeliveryController.php:35","note":"An integration token can select an approved destination and start a sample through the delivery API."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/DeliveryClient.php:226","note":"The pinned connection can use an approved address from a blocked range."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/DeliveryClient.php:39","note":"Instance admins can approve specific pinned receivers, including loopback, unspecified and link-local addresses, and approval changes lack an audit record."}
      ],
      "summary": "Delivery, redirects, token-triggered samples and body logging exist, while integrations can select only administrator-approved receivers."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/AccountService.php:297","note":"The live check uses sub-admin assignments, which do not require the manager to be a member of the target group."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/AccountService.php:297","note":"A manager with a sub-admin assignment can still change memberships through the service-account API."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccounts/AccountService.php:295","note":"Live admin and delegation checks cover service API, picker, provisioning and CLI group hooks; sub-admin creation is blocked and web and CLI conversion screen existing rights; no worker, migration, retry, proxy or fallback grant found."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccounts/StewardshipListener.php:50","note":"The service API and picker filter privileged groups, provisioning add uses the shared hook, provisioning sub-admin uses SubAdmin, and web and occ conversion share the privilege gate; no worker, migration, retry, proxy or fallback path found."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/CredentialService.php:49","note":"Issue, renewal and pairing-code creation omit a live privilege gate; membership writes and conversion do not share an identity lock, so the admin-membership invariant is incomplete."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/StewardshipListener.php:74","note":"The core membership audit event contains the account and actor but omits the group."}
      ],
      "summary": "Group management and credential issuance are wired; the group guard is shared with provisioning, but the credential paths rely on the administrative-membership invariant."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/PairingService.php:87","note":"The code is compared before updating the invitation, with no pre-comparison conditional slot claim."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccounts/PairingService.php:78","note":"The public redemption path and database retries take the identity row lock before reading or updating failures; replacement uses the same lock, errors refuse, and no worker, migration, legacy, proxy-specific or fallback redemption path was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/Controller/PairingController.php:40","note":"Public redemption has no brute-force annotation, throttler call or equivalent per-IP limit."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccounts/PairingService.php:83","note":"Public redemption and database retries check allowance, increment usage and issue the token within the identity-lock transaction; replacement shares the lock and no worker, migration, legacy, proxy-specific or fallback issuance via pairing was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/PairingService.php:61","note":"Replacing the invitation resets its failure count and there is no independent hourly account counter."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/PairingService.php:96","note":"Pairing audit events omit IP and device name, and early refusals are unrecorded."}
      ],
      "summary": "The public pairing endpoint serializes both counters, but lacks separate per-IP and per-account throttles."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/ScanSessionService.php:69","note":"The read authorization mechanism uses signed-in approval and has no person-set PIN or per-person PIN attempt limit."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/ScanService.php:223","note":"Upload records recipient Activity without token ID, and listing, preview and print lack the required Activity and audit records."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/ScanService.php:150","note":"The all-users audience mode permits delivery without recipient opt-in or selected group membership."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/Controller/ScanController.php:106","note":"List, print and returned preview URLs share the session gate for username and badge; no legacy person routes, Scan WebDAV or alternate OCS read path, migration, worker, retry, proxy-specific or error fallback read was found."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccounts/ScanSessionService.php:114","note":"List, thumbnail and print require an unexpired recipient-approved handle bound to the device token; username and badge, both confirmation routes, poll and expiry cleanup were checked; no migration, legacy, retry, proxy-specific or error fallback approval found."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/ScanService.php:239","note":"Preview and print select from the current Scans folder without filtering on file IDs uploaded by that service account."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/Controller/ScanController.php:114","note":"Service tokens can list, preview and print files with an approved scan session."}
      ],
      "summary": "Scan listing, thumbnail and print routes exist and require a recipient-approved device session."
    }
  ]
}
```