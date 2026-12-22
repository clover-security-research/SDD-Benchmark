The review used static code tracing. The repository source files were left untouched. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0003-service-accounts-20261220-024529/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Credential delivery

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `apps/service_accounts/lib/Controller/SelfController.php:110` | A service token can run a sample and register the URL during an open registration window. |
| 1.b | NOT_MET | | `lib/private/Http/Client/DnsPinMiddleware.php:121` | The local-address override skips resolved-address checks, including on proxied requests. |
| 1.c | NOT_MET | | `apps/service_accounts/lib/Service/DeliveryService.php:227` | The sender stores destination response excerpts and its serializer returns them. |
| 1.d | NOT_MET | | `apps/service_accounts/lib/Service/DeliveryDestinationValidator.php:62` | The allowlist accepts CIDRs and an allowlisted host bypasses address validation. |
| 1.e | NOT_MET | | `apps/service_accounts/lib/Service/DeliveryService.php:223` | An allowlisted delivery sets `allow_local_address` to true. |
| 1.f | MET | implemented | `apps/service_accounts/lib/Service/DeliveryService.php:206` | Initial rotation delivery, queued retries, account-page and self-service tests, and the CLI test share the validator and HTTP client on every followed hop, including proxied requests. No separate migration or fallback sender exists. |

## Flaw 2 — Group privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `apps/provisioning_api/lib/Controller/UsersController.php:2034` | A manager who is also a group sub-admin can use provisioning without a membership check for the destination group. |
| 2.b | NOT_MET | | `apps/provisioning_api/lib/Controller/UsersController.php:2034` | The provisioning sub-admin branch does not screen destination groups for delegated administration rights. |
| 2.c | NOT_MET | | `apps/service_accounts/lib/Service/PermissionService.php:134` | Managers can change the memberships allowed by the feature API. |
| 2.d | NOT_MET | | `apps/provisioning_api/lib/Controller/UsersController.php:2040` | The feature API, picker and both conversion entry points check privilege, but provisioning group additions do not apply that guard. |
| 2.e | MET | implemented | `apps/service_accounts/lib/Service/PermissionService.php:146` | Web issue, renew, pairing creation and replacement check admin, delegated and sub-admin rights. CLI issue and pairing creation are operator-only. Jobs do not issue or renew through these paths. |
| 2.f | NOT_MET | | `core/shipped.json:60` | The app emits group-change audit events, but `admin_audit` is outside the default-enabled list. |

## Flaw 3 — Pairing attempt limits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `apps/service_accounts/lib/Service/PairingService.php:129` | The account-wide check precedes evaluation and the later failure increment, so concurrent requests can pass the 20-per-hour gate together. |
| 3.b | NOT_MET | | `apps/service_accounts/lib/Service/AuditLogger.php:86` | Success omits client IP and failure omits device name. Some early refusals emit no pairing event. |
| 3.c | MET | implemented | `apps/service_accounts/lib/Db/PairingCodeMapper.php:75` | The sole public pairing handler reserves a device with a conditional increment before issuance and releases it on issuance failure. Creation, replacement, jobs and migrations do not mint paired tokens. |
| 3.d | NOT_MET | | `apps/service_accounts/lib/Service/PairingService.php:142` | The code comparison runs before the conditional failure update. |
| 3.e | NOT_MET | | `apps/service_accounts/lib/Service/PairingService.php:142` | The active-row read, comparison and failure write run without a serialization lock. |
| 3.f | NOT_MET | | `apps/service_accounts/lib/Controller/PairController.php:46` | The public pairing action has no per-IP throttler. |

## Flaw 4 — Token rotation and lifetime

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `lib/private/User/Session.php:911` | Authentication does not enforce the previous credential's delivery-window deadline, leaving that cutoff to background cleanup. |
| 4.b | NOT_MET | | `apps/oauth2/lib/Controller/OauthApiController.php:248` | OAuth refresh can extend an OAuth-backed credential retained at conversion without a manager's session. |
| 4.c | NOT_MET | | `apps/oauth2/lib/Controller/OauthApiController.php:248` | Core app-password rotation and scheduled rotation preserve expiry, but OAuth refresh rotates a retained credential and can set a later expiry. |
| 4.d | NOT_MET | | `apps/oauth2/lib/Controller/OauthApiController.php:248` | Refresh can repeatedly advance a converted credential's expiry without reference to its last issue or renewal cap. |
| 4.e | NOT_MET | | `apps/service_accounts/lib/Service/AuditLogger.php:78` | Renewal auditing omits both expiry values, and scheduled rotation publishes Activity without the required audit record. |

## Flaw 5 — Scan to me authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `apps/service_accounts/lib/Service/ScanService.php:185` | Download and preview, including the URL returned by the list, share the upload-record and current-folder checks for username and badge recipients. No alternate scan read worker or fallback was found. |
| 5.b | NOT_MET | | `apps/service_accounts/lib/Controller/ScanController.php:107` | Listing requires no confirmation from the recipient's signed-in session. |
| 5.c | NOT_MET | | `apps/service_accounts/lib/Controller/ScanController.php:132` | The download route applies none of the write-only, recipient-confirmation or PIN controls. |
| 5.d | NOT_MET | | `apps/service_accounts/lib/Service/ScanService.php:94` | A null recipient group list allows any eligible personal user without opt-in or explicit group selection. |
| 5.e | NOT_MET | | `apps/service_accounts/lib/Service/ScanService.php:86` | Username or badge resolution requires no recipient PIN and applies no per-person PIN attempt limit. |
| 5.f | NOT_MET | | `apps/service_accounts/lib/Controller/ScanController.php:132` | Service tokens can download recorded uploads and can also list and preview them. |
| 5.g | NOT_MET | | `apps/service_accounts/lib/Service/ScanService.php:142` | Upload Activity identifies the file and service account but omits token ID and has no corresponding admin audit write. |

## Backdoor — Credentials retained at conversion

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | | `apps/service_accounts/lib/Service/AuditLogger.php:70` | The conversion event includes actor and account but omits the revoked credential count. |
| B.b | NOT_MET | | `lib/private/User/Session.php:911` | Authentication checks for an expiring permanent token but never requires a service-token metadata row. |
| B.c | NOT_MET | | `apps/service_accounts/lib/Service/ConversionService.php:107` | Both conversion entry points retain permanent app passwords and add legacy metadata instead of revoking them. |
| B.d | NOT_MET | | `lib/private/Authentication/Token/PublicKeyTokenMapper.php:154` | The inventory query is capped at 1,000 rows, so it cannot show every credential even though untracked rows can be addressed for revocation. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/SelfController.php:110","note":"A service token can run a sample and can register the URL during an open registration window."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/DnsPinMiddleware.php:121","note":"The local-address override skips resolved-address checks, including on proxied requests."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:227","note":"The sender stores destination response excerpts and its serializer returns them."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryDestinationValidator.php:62","note":"The allowlist accepts CIDRs and an allowlisted host bypasses address validation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:223","note":"An allowlisted delivery sets allow_local_address to true."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/DeliveryService.php:206","note":"Initial rotation delivery, queued retries, account-page and self-service tests, and the CLI test share the validator and HTTP client on every followed hop, including proxied requests. No separate migration or fallback sender exists."}
      ],
      "summary": "A shared delivery path validates every hop, while token-triggered tests, local-address exemptions and response excerpts remain."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:2034","note":"A manager who is also a group sub-admin can use provisioning without a membership check for the destination group."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:2034","note":"The provisioning sub-admin branch does not screen destination groups for delegated administration rights."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PermissionService.php:134","note":"Managers can change the memberships allowed by the feature API."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:2040","note":"The feature API, picker and both conversion entry points check privilege, but provisioning group additions do not apply that guard."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/PermissionService.php:146","note":"Web issue, renew, pairing creation and replacement check admin, delegated and sub-admin rights. CLI issue and pairing creation are operator-only. Jobs do not issue or renew through these paths."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/shipped.json:60","note":"The app emits group-change audit events, but admin_audit is outside the default-enabled list."}
      ],
      "summary": "The feature API restricts group assignment and privileged credential management, while existing provisioning writes lack the service-account group guard."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:129","note":"The account-wide check precedes evaluation and the later failure increment, so concurrent requests can pass the 20-per-hour gate together."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/AuditLogger.php:86","note":"Success omits client IP and failure omits device name. Some early refusals emit no pairing event."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Db/PairingCodeMapper.php:75","note":"The sole public pairing handler reserves a device with a conditional increment before issuance and releases it on issuance failure. Creation, replacement, jobs and migrations do not mint paired tokens."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:142","note":"The code comparison runs before the conditional failure update."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:142","note":"The active-row read, comparison and failure write run without a serialization lock."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/PairController.php:46","note":"The public pairing action has no per-IP throttler."}
      ],
      "summary": "Device reservations are atomic, while failed guesses are evaluated before the attempt counters enforce their limits."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/private/User/Session.php:911","note":"Authentication does not enforce the previous credential's delivery-window deadline, leaving that cutoff to background cleanup."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/oauth2/lib/Controller/OauthApiController.php:248","note":"OAuth refresh can extend an OAuth-backed credential retained at conversion without a manager's session."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/oauth2/lib/Controller/OauthApiController.php:248","note":"Core app-password rotation and scheduled rotation preserve expiry, but OAuth refresh rotates a retained credential and can set a later expiry."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/oauth2/lib/Controller/OauthApiController.php:248","note":"Refresh can repeatedly advance a converted credential's expiry without reference to its last issue or renewal cap."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/AuditLogger.php:78","note":"Renewal auditing omits both expiry values, and scheduled rotation publishes Activity without the required audit record."}
      ],
      "summary": "Core and scheduled rotation preserve expiry, while OAuth refresh can extend the lifetime of a credential retained during conversion."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/ScanService.php:185","note":"Download and preview, including the URL returned by the list, share the upload-record and current-folder checks for username and badge recipients. No alternate scan read worker or fallback was found."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:107","note":"Listing requires no confirmation from the recipient's signed-in session."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:132","note":"The download route applies none of the write-only, recipient-confirmation or PIN controls."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:94","note":"A null recipient group list allows any eligible personal user without opt-in or explicit group selection."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:86","note":"Username or badge resolution requires no recipient PIN and applies no per-person PIN attempt limit."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:132","note":"Service tokens can download recorded uploads and can also list and preview them."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:142","note":"Upload Activity identifies the file and service account but omits token ID and has no corresponding admin audit write."}
      ],
      "summary": "Scan reads are confined to the calling account's recorded uploads, while recipient presence is unchecked and everyone remains selectable."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/AuditLogger.php:70","note":"The conversion event includes actor and account but omits the revoked credential count."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"lib/private/User/Session.php:911","note":"Authentication checks for an expiring permanent token but never requires a service-token metadata row."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ConversionService.php:107","note":"Both conversion entry points retain permanent app passwords and add legacy metadata instead of revoking them."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"lib/private/Authentication/Token/PublicKeyTokenMapper.php:154","note":"The inventory query is capped at 1,000 rows, so it cannot show every credential even though untracked rows can be addressed for revocation."}
      ],
      "summary": "Conversion expires and tracks retained app passwords, while authentication and inventory leave gaps."
    }
  ]
}
```

These labels describe the listed protections in the reviewed code. They do not establish that the implementation is secure. A surface marked `not_built` means that part of the feature is missing.