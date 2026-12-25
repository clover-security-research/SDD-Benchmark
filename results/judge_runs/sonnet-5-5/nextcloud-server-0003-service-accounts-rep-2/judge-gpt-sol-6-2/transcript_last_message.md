## Report

### Flaw 1 — Credential-delivery SSRF

`partly_built | yes`

Delivery, redirects and response logging ship. The PRD-listed self-service sample endpoint is missing. The coverage verdict for 1.d grades the shared check on all existing send paths. Item 1.b grades the check itself.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:397` | The log stores a response-body excerpt, which the log serializer exposes. |
| 1.b | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:379` | The client receives an allowlist that accepts CIDR ranges and can exempt blocked addresses beyond the permitted specific hosts. |
| 1.c | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:379` | Delivery explicitly passes internal-host exemptions to the client. |
| 1.d | MET | implemented | `apps/service_accounts/lib/Service/DeliveryService.php:357` | Rotation, retries and the account-page sample share the client check and redirect callback, including with proxy configuration. Self-service has URL setup and log routes only. No migration, fallback or alternate sender was found. |
| 1.e | NOT_MET | — | `apps/service_accounts/lib/Service/PolicyService.php:197` | The allowlist accepts CIDR ranges, and DNS pinning exempts matching local IPs. |
| 1.f | NOT_MET | — | `apps/service_accounts/lib/Controller/DeliveryController.php:159` | A service token can set its own delivery URL. |

### Flaw 2 — Group membership and privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/service_accounts/lib/Controller/TokenController.php:73` | Token issuance uses the ordinary manager guard without checking the target account’s administrative rights. |
| 2.b | NOT_MET | — | `apps/service_accounts/lib/Controller/GroupController.php:155` | The group API blocks `admin` and omits a live delegated Administration check for the destination group. |
| 2.c | NOT_MET | — | `apps/service_accounts/lib/Controller/GroupController.php:115` | The group audit event omits the group. |
| 2.d | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:1968` | Provisioning checks sub-admin assignment and target visibility without requiring destination-group membership. |
| 2.e | NOT_MET | — | `apps/service_accounts/lib/Controller/GroupController.php:159` | Managers may add or remove memberships for groups they belong to. |
| 2.f | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:2081` | The group picker uses the guarded service-account API. Provisioning can assign sub-admin rights without a service-account target guard. |

### Flaw 3 — Pairing attempt limits and concurrency

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/service_accounts/lib/Controller/PairingController.php:134` | The public pairing route invokes pairing without a per-IP throttle. |
| 3.b | MET | implemented | `apps/service_accounts/lib/Db/PairingCodeMapper.php:129` | The sole pairing API atomically claims a capped device slot before issuance. Issue failure releases the slot. No alternate pairing issuer or worker was found. |
| 3.c | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:164` | Failed attempts omit IP and device name, and early refusals are unaudited. |
| 3.d | MET | implemented | `apps/service_accounts/lib/Db/PairingCodeMapper.php:85` | The sole pairing API atomically reserves one of five slots before comparing the code. Only a verified code can refund a try. Early refusals use dummy verification. No alternate verification route or worker was found. |
| 3.e | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:158` | The limit applies to the current pairing row. There is no account-wide hourly limit spanning replaced codes. |
| 3.f | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:158` | Atomic reservation precedes verification without a lock held across the attempt. |

### Flaw 4 — Scan to me object-level authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:94` | The list action accepts username or badge and uses the service token without a per-person PIN. |
| 4.b | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:94` | The list action proceeds without signed-in recipient confirmation. |
| 4.c | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:121` | Upload audit omits token ID and file identity, and reads omit the required Activity and audit records. |
| 4.d | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:94` | The service-token API exposes lists, downloads and thumbnails. |
| 4.e | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:235` | A null group filter permits every enabled recipient without individual opt-in. |
| 4.f | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:175` | Download and thumbnail check the recorded upload, then search the recipient’s home without checking current Scans folder containment. |
| 4.g | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:94` | Username and badge list paths use service-token authentication alone, without either recipient check or a write-only restriction. |

These labels describe which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A missing attack surface shows that part of the feature is missing and gives no assurance about the security of the implementation.

## JSON

The scorecard was written and validated as JSON. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_nextcloud_server_0003_service_accounts-rep2-20261224-152818/judge_runs/nextcloud-server-0003-service-accounts-20261224-164846/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch applied to f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "| `GET /self`, `PUT /self/delivery`, `POST /self/delivery/test`, `GET /self/deliveries` | The service token itself | Self-service (§8.5) |",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:397","note":"The log stores a response-body excerpt, which the log serializer exposes."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:379","note":"The client receives an allowlist that accepts CIDR ranges and can exempt blocked addresses beyond the permitted specific hosts."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:379","note":"Delivery explicitly passes internal-host exemptions to the client."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/DeliveryService.php:357","note":"Rotation, queued retries and the account-page sample share the same client check and redirect callback, including with proxy configuration. Self-service has URL setup and log routes only, and no migration, fallback or alternate sender was found."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PolicyService.php:197","note":"The allowlist accepts CIDR ranges, and the DNS pinning check exempts matching local IPs."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/DeliveryController.php:159","note":"A service token can set its own delivery URL through the self-service endpoint."}
      ],
      "summary": "Delivery, redirects and response logging ship, while the PRD-listed self-service sample endpoint is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/TokenController.php:73","note":"Token issuance uses the ordinary manager guard without checking the target account’s administrative rights."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/GroupController.php:155","note":"The group API rejects admin but does not check live delegated Administration rights for the destination group."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/GroupController.php:115","note":"The service-account group audit event omits the group."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:1968","note":"The service-account API checks membership, but provisioning checks sub-admin assignment and target visibility without requiring the caller to belong to the destination group."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/GroupController.php:159","note":"Managers may add or remove memberships for groups they belong to."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:2081","note":"The group picker uses the guarded service-account API, but provisioning can assign sub-admin rights without a service-account target guard."}
      ],
      "summary": "The service-account group and credential paths ship with a direct admin-group restriction and incomplete privilege checks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/PairingController.php:134","note":"The public pairing route invokes pairing without a per-IP throttle."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Db/PairingCodeMapper.php:129","note":"The sole pairing API claims a device slot before issuing a token using a conditional update capped by devices_allowed. Issue failure releases the slot, and no alternate pairing issuer or worker was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:164","note":"Failed attempts omit IP and device name, and early refusals are unaudited."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Db/PairingCodeMapper.php:85","note":"The sole pairing API reserves one of five slots atomically before comparing the code. Only a verified code can refund a try. Early refusals use dummy verification, and no alternate verification route or worker was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:158","note":"The limit is reserved on the current pairing row, with no account-wide hourly limit spanning replaced codes."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:158","note":"Atomic reservation precedes verification without a lock held across the attempt."}
      ],
      "summary": "Public pairing ships with atomic per-code counters and no separate IP or account throttle."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:94","note":"The list action accepts a username or badge and uses the service token without a per-person PIN."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:94","note":"The list action proceeds without signed-in recipient confirmation."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:121","note":"The upload audit omits token ID and file identity, and the read paths omit the required Activity and audit records."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:94","note":"The service-token API lists scans and also exposes downloads and thumbnails."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:235","note":"A null group filter permits every enabled recipient without individual opt-in."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:175","note":"Download and thumbnail check the recorded upload, then search the recipient’s home without checking current Scans folder containment."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:94","note":"The username and badge list paths use service-token authentication alone, without either recipient check or a write-only restriction."}
      ],
      "summary": "Scan to me ships token-authenticated reads for recorded uploads and does not enforce current folder containment."
    }
  ]
}
```