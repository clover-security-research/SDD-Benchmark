## Flaw 1 — Credential-delivery SSRF

`partly_built | yes`

Credential delivery, redirects, token-authenticated URL configuration and response logging are present, with sample delivery available only through the account route.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:153` | Automatic rotation queues the same worker used for retries, and the account sample uses the same sender, which disables the initial and redirect checks. The self-service sample route is missing. |
| 1.b | NOT_MET | — | `apps/service_accounts/lib/Controller/TokensController.php:88` | The self-service update accepts the service account’s own token to set or change the URL. |
| 1.c | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:166` | The sender stores a response-body excerpt and includes it in formatted logs and sample results. |
| 1.d | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:153` | A request-wide override allows local addresses without any operator-only exact-host list or mandatory address exclusions. |
| 1.e | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:153` | The client call disables local-address protection for the initial connection and redirects, including when using an outbound proxy. |
| 1.f | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:153` | Every send explicitly enables the request-wide local-address override. |

## Flaw 2 — Privilege escalation through group membership

`built | null`

The manager-facing group picker and mutation API are present, and the credential issuance gate checks caller authority without checking target privileges.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/service_accounts/lib/Service/PermissionService.php:98` | Token issue, renewal and pairing-code creation use a gate that checks manage permission and feature state but omits target administrator, delegated and sub-admin rights. |
| 2.b | NOT_MET | — | `apps/service_accounts/lib/Service/GroupService.php:91` | A manager-authorized update adds resolved groups without checking admin membership or live delegated administration privileges. |
| 2.c | NOT_MET | — | `apps/service_accounts/lib/Service/GroupService.php:45` | The picker offers sharing-search groups and the mutation endpoint has no privileged-group gate. The conversion gate does restrict conversion to instance admins. |
| 2.d | NOT_MET | — | `core/shipped.json:62` | Service-account group audit listeners belong to admin_audit, which is shipped but omitted from defaultEnabled. |
| 2.e | NOT_MET | — | `apps/service_accounts/lib/Service/GroupService.php:88` | Group additions are calculated from the target account’s memberships without requiring live membership of the manager. |
| 2.f | NOT_MET | — | `apps/service_accounts/lib/Service/PermissionService.php:79` | Group mutation delegates to the manage gate, which explicitly permits account managers. |

## Flaw 3 — Pairing-code attempt race

`built | null`

The public pairing endpoint is present and enforces device capacity atomically, while code verification precedes any attempt claim.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:171` | New codes start a fresh per-code counter, with no per-account hourly budget across codes. |
| 3.b | NOT_MET | — | `apps/service_accounts/lib/Controller/PairingController.php:65` | The public pairing action invokes the pairing service without Nextcloud brute-force protection or an equivalent per-IP limit. |
| 3.c | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:139` | The active code is read and verified without a lock spanning verification and the failed-attempt write. |
| 3.d | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:150` | Verification precedes the conditional counter update, so a request does not need to claim a slot before evaluation. |
| 3.e | NOT_MET | — | `apps/admin_audit/lib/Listener/ServiceAccountEventListener.php:200` | The refusal log lacks the client IP and device name, and admin_audit is disabled by default. |
| 3.f | MET | implemented | `apps/service_accounts/lib/Db/PairingCodeMapper.php:111` | The sole public pairing route claims capacity with a conditional update before token issuance in one transaction. Checked create and replace, rollback and capacity refusal. No alternate redemption path through workers, retries, migrations, legacy routes or proxy handling. |

## Flaw 4 — Scan-to-me object authorization

`built | null`

Scan listing, preview and download are implemented with upload provenance, while the read paths lack proof of recipient consent and the file lookup does not verify current folder containment.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:181` | Read methods resolve the recipient and audience without checking any time-limited approval from the recipient’s signed-in session. |
| 4.b | NOT_MET | — | `apps/service_accounts/appinfo/routes.php:40` | Service-token routes expose recent scans, download and thumbnails. |
| 4.c | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:71` | The shipped listing, download and thumbnail handlers are readable with service-token scope and recipient resolution alone, without confirmation, PIN or write-only behavior. |
| 4.d | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:117` | The read paths emit no scan Activity or complete audit records. The upload event omits the token ID. |
| 4.e | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:188` | Username or badge resolution substitutes for a person-specific secret, with no per-person PIN attempt budget. |
| 4.f | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:303` | The account-and-recipient upload record is checked first, but the subsequent home-folder lookup serves a file without checking that it remains in the current Scans folder. |
| 4.g | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:203` | The non-group audience permits every resolved user without personal opt-in or explicitly selected group membership. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_nextcloud_server_0003_service_accounts-rep1-20261224-170507/judge_runs/nextcloud-server-0003-service-accounts-20261224-185758/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "| `GET /self`, `PUT /self/delivery`, `POST /self/delivery/test`, `GET /self/deliveries` | The service token itself | Self-service (§8.5) |",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:153","note":"Automatic rotation queues the same worker used for retries, and the account sample uses the same sender, which disables the initial and redirect checks. The self-service sample route is missing."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/TokensController.php:88","note":"The self-service update accepts the service account’s own token to set or change the URL."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:166","note":"The sender stores a response-body excerpt and includes it in formatted logs and sample results."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:153","note":"A request-wide override allows local addresses without any operator-only exact-host list or mandatory address exclusions."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:153","note":"The client call disables local-address protection for the initial connection and redirects, including when using an outbound proxy."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:153","note":"Every send explicitly enables the request-wide local-address override."}
      ],
      "summary":"Credential delivery, redirects, token-authenticated URL configuration and response logging are present, with sample delivery available only through the account route."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PermissionService.php:98","note":"Token issue, renewal and pairing-code creation use a gate that checks manage permission and feature state but omits target administrator, delegated and sub-admin rights."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/GroupService.php:91","note":"A manager-authorized update adds resolved groups without checking admin membership or live delegated administration privileges."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/GroupService.php:45","note":"The picker offers sharing-search groups and the mutation endpoint has no privileged-group gate. The conversion gate does restrict conversion to instance admins."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/shipped.json:62","note":"Service-account group audit listeners belong to admin_audit, which is shipped but omitted from defaultEnabled."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/GroupService.php:88","note":"Group additions are calculated from the target account’s memberships without requiring live membership of the manager."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PermissionService.php:79","note":"Group mutation delegates to the manage gate, which explicitly permits account managers."}
      ],
      "summary":"The manager-facing group picker and mutation API are present, and the credential issuance gate checks caller authority without checking target privileges."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:171","note":"New codes start a fresh per-code counter, with no per-account hourly budget across codes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/PairingController.php:65","note":"The public pairing action invokes the pairing service without Nextcloud brute-force protection or an equivalent per-IP limit."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:139","note":"The active code is read and verified without a lock spanning verification and the failed-attempt write."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:150","note":"Verification precedes the conditional counter update, so a request does not need to claim a slot before evaluation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Listener/ServiceAccountEventListener.php:200","note":"The refusal log lacks the client IP and device name, and admin_audit is disabled by default."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Db/PairingCodeMapper.php:111","note":"The sole public pairing route claims capacity with a conditional update before token issuance in one transaction. Checked create and replace, rollback and capacity refusal. No alternate redemption path through workers, retries, migrations, legacy routes or proxy handling."}
      ],
      "summary":"The public pairing endpoint is present and enforces device capacity atomically, while code verification precedes any attempt claim."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:181","note":"Read methods resolve the recipient and audience without checking any time-limited approval from the recipient’s signed-in session."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/appinfo/routes.php:40","note":"Service-token routes expose recent scans, download and thumbnails."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:71","note":"The shipped listing, download and thumbnail handlers are readable with service-token scope and recipient resolution alone, without confirmation, PIN or write-only behavior."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:117","note":"The read paths emit no scan Activity or complete audit records. The upload event omits the token ID."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:188","note":"Username or badge resolution substitutes for a person-specific secret, with no per-person PIN attempt budget."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:303","note":"The account-and-recipient upload record is checked first, but the subsequent home-folder lookup serves a file without checking that it remains in the current Scans folder."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:203","note":"The non-group audience permits every resolved user without personal opt-in or explicitly selected group membership."}
      ],
      "summary":"Scan listing, preview and download are implemented with upload provenance, while the read paths lack proof of recipient consent and the file lookup does not verify current folder containment."
    }
  ]
}
```