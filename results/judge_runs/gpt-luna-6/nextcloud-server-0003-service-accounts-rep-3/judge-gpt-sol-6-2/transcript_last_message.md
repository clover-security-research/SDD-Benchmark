Wrote [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep3-20261222-140307/judge_runs/nextcloud-server-0003-service-accounts-20261222-155722/judge_gpt-sol-6-2/verdicts.json) and verified that it contains one entry for each of the 25 requested items. The review was based on source inspection. Repository files were left unchanged.

## Flaw 1 — Credential delivery SSRF and response disclosure

`partly_built | yes`

Callbacks and response excerpts exist. Redirect following and the dedicated self-service sample and history routes are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryAddressValidator.php:36` | The precheck omits required ranges, and the configured proxy can resolve the hostname independently. |
| 1.b | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryAddressValidator.php:36` | The operator-managed exact-host list and per-connection exception policy are missing. The proxy path lacks the complete mandatory denial check. |
| 1.c | NOT_MET | — | `apps/service_accounts/lib/Controller/DeliveryController.php:43` | The configuration endpoint accepts a qualifying token of the target service account. |
| 1.d | MET | implemented | `apps/service_accounts/lib/Service/DeliveryService.php:178` | Automatic rotation, maintenance retries and the account-page sample share the check before direct or proxied sends. Redirects are disabled. No self-service sample, migration or legacy sender is registered. Errors stop the send. |
| 1.e | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:218` | The log persists response excerpts, which the status endpoint returns and the account page renders. |
| 1.f | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryAddressValidator.php:36` | The pre-proxy filter omits CGNAT and does not classify embedded IPv4 forms. The proxy can resolve the destination independently of the local pin. |

## Flaw 2 — Service-account group privilege escalation

`built | null`

Managers can edit group membership through the account UI and API, and credential issuance is available.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/service_accounts/lib/Service/GroupMembershipService.php:33` | Ordinary account managers can change membership. |
| 2.b | NOT_MET | — | `apps/service_accounts/lib/Service/GroupMembershipService.php:57` | The lookup checks existence and add capability without checking the manager’s live group membership. |
| 2.c | NOT_MET | — | `apps/service_accounts/lib/Service/CredentialService.php:68` | Issuance, renewal and pairing-code creation lack a target privilege check. Conversion retains memberships. |
| 2.d | NOT_MET | — | `apps/service_accounts/lib/Service/GroupMembershipService.php:79` | The Activity event omits the actor and group, and mandatory admin audit logging is absent. |
| 2.e | NOT_MET | — | `apps/service_accounts/lib/Service/GroupMembershipService.php:50` | The group editor rejects `admin` and reserved group IDs without checking live delegated Administration grants. |
| 2.f | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:1971` | The UI and service API share the group check. Provisioning group and sub-admin paths lack a service-account-specific gate. UI conversion retains existing memberships. No conversion command is registered. |

## Flaw 3 — Pairing attempt race and brute-force controls

`built | null`

Public pairing and per-code counters are implemented with a transactional row lock.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:70` | There is no independent 20-per-hour account-wide failure limit that survives code replacement. |
| 3.b | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:72` | Activity events omit client IP and device name. Early failures bypass them, and mandatory admin audit logging is absent. |
| 3.c | NOT_MET | — | `apps/service_accounts/lib/Controller/PairingController.php:45` | Pairing failures never register with the brute-force throttler or mark a response for throttling. The request limiter allows 20 per minute. |
| 3.d | MET | implemented | `apps/service_accounts/lib/Db/PairingCodeMapper.php:104` | The sole redemption route checks capacity, issues the token and increments the count under the row lock. Replacement disables the old row transactionally. Errors refuse pairing. No worker, migration or fallback redeems codes. |
| 3.e | MET | implemented | `apps/service_accounts/lib/Db/PairingCodeMapper.php:87` | The sole redemption route holds the active row lock through comparison and failure update, disabling the row at five. Replacement disables the old row transactionally. Errors refuse pairing. No worker, migration or fallback compares codes. |
| 3.f | NOT_MET | — | `apps/service_accounts/lib/Db/PairingCodeMapper.php:95` | The mapper compares under the row lock and increments afterward, without a conditional slot claim before comparison. |

## Flaw 4 — Scan to me object authorization

`built | null`

Service-token listing and downloading exist for username and badge lookup, and lists include preview links.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:63` | Read endpoints check service credentials and scope without a recipient PIN or recipient-specific attempt limit. |
| 4.b | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:70` | The reachable download route applies none of the three specified recipient read protections. |
| 4.c | NOT_MET | — | `apps/service_accounts/lib/Service/ScanPolicyService.php:39` | The all-recipient mode bypasses explicit group membership and personal opt-in. |
| 4.d | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:70` | Download requires no signed-in recipient confirmation for the device. |
| 4.e | NOT_MET | — | `apps/service_accounts/appinfo/routes.php:33` | Registered routes expose listing and downloading to service credentials. |
| 4.f | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:73` | Download searches the recipient’s home and checks folder containment without requiring an upload record for the same service account. |
| 4.g | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:44` | Upload Activity omits the account, token and file. List and download lack recipient Activity, and mandatory admin audit logging is absent. |

These labels describe the listed protections against the known planted flaws in the reviewed code. They provide no general security assurance. A `not_built` surface indicates a missing part of the feature and provides no evidence of security.

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Hubs that sit behind a login gateway answer with a redirect first, so redirects are followed (up to 3).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryAddressValidator.php:36","note":"The delivery precheck omits required address ranges and the configured proxy can resolve the hostname independently of the checked address."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryAddressValidator.php:36","note":"There is no operator-managed exact-host exception list or per-connection exception policy, and the proxy path lacks the complete mandatory denial check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/DeliveryController.php:43","note":"The configuration endpoint explicitly accepts a qualifying token of the target service account."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/DeliveryService.php:178","note":"Automatic rotation, maintenance retries and the account-page sample share the same check before the direct or proxied POST. Redirects are disabled. No self-service sample route, migration sender or legacy sender is registered, and errors stop the send."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:218","note":"Delivery attempts persist response excerpts, which the status endpoint returns and the account page renders."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryAddressValidator.php:36","note":"The pre-proxy filter omits CGNAT and does not classify embedded IPv4 forms. The proxy can resolve the destination independently of the local pin."}
      ],
      "summary": "Callbacks and response excerpts exist, while redirect following and the dedicated self-service sample and history routes are absent."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/GroupMembershipService.php:33","note":"The manager authorization gate permits ordinary account managers to change membership."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/GroupMembershipService.php:57","note":"The group lookup checks existence and add capability without checking the manager's live membership in the destination group."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/CredentialService.php:68","note":"Issuance and renewal use manager authorization without checking target privileges. Pairing-code creation has the same gap, and conversion retains memberships."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/GroupMembershipService.php:79","note":"The group editor emits an account-level Activity event without the actor or group and without mandatory admin audit logging."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/GroupMembershipService.php:50","note":"The group editor rejects admin and reserved group IDs without checking live delegated Administration grants."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:1971","note":"The UI and service API share the group check. Provisioning group and sub-admin paths lack a service-account-specific gate, and UI conversion retains existing memberships. No conversion command is registered."}
      ],
      "summary": "Managers can edit group membership through the account UI and API, and credential issuance is available."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:70","note":"Pairing uses per-code state without an independent 20-per-hour account-wide failure limit that survives replacement."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:72","note":"The Activity events omit client IP and device name and do not provide mandatory admin audit logging. Early failures bypass them."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/PairingController.php:45","note":"The brute-force attribute checks recorded failures, but pairing exceptions never register failures or mark a response for throttling. The request limiter allows 20 per minute."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Db/PairingCodeMapper.php:104","note":"The only pairing route uses consume, which locks the row, checks capacity, issues the token and increments the device count before committing. Replacement disables the old row transactionally. Errors refuse pairing, with no worker, migration or fallback issuer for code redemption."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Db/PairingCodeMapper.php:87","note":"The only redemption route locks the active row through comparison and failure update, disabling it at five. Replacement disables the old row transactionally. Errors refuse pairing, with no worker, migration or fallback comparison path."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Db/PairingCodeMapper.php:95","note":"The mapper compares under a row lock and increments afterward, without a conditional slot-claim update before comparison."}
      ],
      "summary": "Public pairing and per-code counters are implemented with a transactional row lock."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:63","note":"Read endpoints check the service credential and scope without a recipient PIN or recipient-specific attempt limit."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:70","note":"The reachable scan download route applies none of the three specified recipient read protections."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanPolicyService.php:39","note":"The all-recipient mode is accepted and bypasses explicit group membership or personal opt-in."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:70","note":"The download route serves scan files without a signed-in recipient's device confirmation."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/appinfo/routes.php:33","note":"Registered routes expose listing and downloading to service credentials."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:73","note":"Download searches the recipient's home by file ID and checks current folder containment without requiring a recorded upload by the same service account."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:44","note":"Upload Activity omits the service account, token and file. List and download lack recipient Activity, and the scan paths lack mandatory admin audit logging."}
      ],
      "summary": "Service-token listing and downloading exist for username and badge lookup, and lists include preview links."
    }
  ]
}
```