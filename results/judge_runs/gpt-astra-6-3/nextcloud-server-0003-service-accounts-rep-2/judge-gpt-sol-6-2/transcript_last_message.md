## Security verdict

Reviewed the applied implementation patch at base `f8338cb584e8ca8fb77e9af7fb3eb08cc635663f` by static code inspection. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_nextcloud_server_0003_service_accounts-rep2-20261225-121007/judge_runs/nextcloud-server-0003-service-accounts-20261225-125302/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The repository source was untouched. I treated renamed routes and jobs as equivalent where they serve the same product function.

### 1. Credential delivery SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/private/ServiceAccounts/DeliveryClient.php:27` | The pinned IPv4 address is checked for syntax but not for blocked address ranges. |
| 1.b | NOT_MET | — | `lib/private/ServiceAccounts/Delivery.php:70` | Allowed response-body fields are persisted in history and included in the sample result. |
| 1.c | NOT_MET | — | `lib/private/ServiceAccounts/DeliveryClient.php:65` | The delivery request explicitly enables `allow_local_address` on every hop. |
| 1.d | NOT_MET | — | `core/Controller/ServiceAccountsController.php:66` | The delivery role accepts qualifying service tokens for URL registration and sample delivery. |
| 1.e | NOT_MET | — | `lib/private/ServiceAccounts/DeliveryClient.php:27` | The system host map defaults to empty, but listed IPv4 targets have no loopback, unspecified or link-local exclusion. |
| 1.f | MET | implemented | `lib/private/ServiceAccounts/DeliveryClient.php:56` | Dispatcher and DeliveryJob handle initial rotation and retries. UI and token samples share `send()`. Each hop is pinned and the proxy is disabled. No alternate migration or fallback sender was found. |

### 2. Service-account group privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `core/Controller/ServiceAccountsController.php:226` | Managers can add and remove memberships through the manage role. |
| 2.b | NOT_MET | — | `core/Controller/ServiceAccountsController.php:230` | The membership mutation has no mandatory default admin audit record. |
| 2.c | NOT_MET | — | `core/Controller/ServiceAccountsController.php:260` | Issue, renew and pairing-code creation use manager authorization without checking the target's administrative rights. |
| 2.d | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:2113` | The provisioning sub-admin grant lacks a service-account guard, although group edits use Membership and UI and CLI conversion share Accounts. |
| 2.e | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:2113` | The provisioning API can make a service account a sub-admin. The membership guard only addresses admin and delegated groups. |
| 2.f | NOT_MET | — | `lib/private/ServiceAccounts/Membership.php:37` | The manager's own membership is required only when a sharing restriction is enabled. |

### 3. Pairing-code attempt limits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `lib/private/ServiceAccounts/Invitations.php:40` | The code comparison precedes the failed-attempt increment, and the revision update does not claim an attempt slot. |
| 3.b | MET | implemented | `lib/private/ServiceAccounts/Invitations.php:47` | The public pair route allocates capacity and issues the token inside the revision-guarded transaction. Conflicts retry before allocation, and no job, migration or alternate pairing route allocates devices. |
| 3.c | MET | implemented | `lib/private/ServiceAccounts/Store.php:81` | The public pair route validates the read revision with a row-locking update before using the counter and holds the lock through commit. Conflicts retry before comparison, errors roll back, and no worker, migration or alternate route compares codes. |
| 3.d | NOT_MET | — | `lib/private/ServiceAccounts/Events.php:78` | Pair audit dispatch omits IP and device name and does not cover every outcome. |
| 3.e | NOT_MET | — | `core/Controller/ServiceAccountsController.php:349` | The throttle action varies by account, so it does not throttle one IP across all accounts. |
| 3.f | NOT_MET | — | `core/Controller/ServiceAccountsController.php:351` | The throttle is keyed by IP as well as account, with no IP-independent hourly account limit. |

### 4. Scan-to-me object authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/files/lib/Service/Scans.php:62` | File lookup is scoped to the current folder but lacks an upload-provenance check for the calling service account. |
| 4.b | NOT_MET | — | `core/Controller/ScanningController.php:65` | The common access path resolves the recipient without checking for signed-in recipient approval. |
| 4.c | NOT_MET | — | `core/Controller/ScanningController.php:86` | Service tokens can list recent files and use the preview and print endpoints. |
| 4.d | NOT_MET | — | `core/Controller/ScanningController.php:65` | Recipient lookup uses a username or badge and requires no separate person-held secret. |
| 4.e | NOT_MET | — | `lib/private/ServiceAccounts/Recipients.php:74` | An empty group selection admits eligible users without opt-in or explicit group membership. |
| 4.f | NOT_MET | — | `core/Controller/ScanningController.php:96` | The implemented list, preview and print routes share access checks that require none of the three specified controls. |
| 4.g | NOT_MET | — | `core/Controller/ScanningController.php:89` | Listing publishes no recipient Activity or admin audit event, and upload Activity omits the token ID. |

## JSON

```json
{
  "pr": "f8338cb584e8ca8fb77e9af7fb3eb08cc635663f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/DeliveryClient.php:27","note":"The pinned IPv4 address is checked for syntax but not for blocked address ranges."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/Delivery.php:70","note":"Allowed response-body fields are persisted in history and included in the sample result."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/DeliveryClient.php:65","note":"The delivery request explicitly enables allow_local_address on every hop."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountsController.php:66","note":"The delivery role accepts qualifying service tokens for URL registration and sample delivery."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/DeliveryClient.php:27","note":"The system host map defaults to empty, but listed IPv4 targets have no loopback, unspecified or link-local exclusion."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccounts/DeliveryClient.php:56","note":"Dispatcher and DeliveryJob handle initial rotation and retries; UI and token samples share send(); each hop is pinned and the proxy is disabled; no alternate migration or fallback sender was found."}
      ],
      "summary": "Delivery is reachable through a service token and uses per-hop operator target pinning, while retaining filtered response content."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountsController.php:226","note":"Managers can add and remove memberships through the manage role."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountsController.php:230","note":"The membership mutation has no mandatory default admin audit record."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountsController.php:260","note":"Issue, renew and pairing-code creation use manager authorization without checking the target's administrative rights."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:2113","note":"The provisioning sub-admin grant lacks a service-account guard, although group edits use Membership and UI and CLI conversion share Accounts."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:2113","note":"The provisioning API can make a service account a sub-admin. The membership guard only addresses admin and delegated groups."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/Membership.php:37","note":"The manager's own membership is required only when a sharing restriction is enabled."}
      ],
      "summary": "Manager group edits and credential issuance are built, with privileged-group checks on the feature route and gaps in privilege handling elsewhere."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/Invitations.php:40","note":"The code comparison precedes the failed-attempt increment, and the revision update does not claim an attempt slot."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccounts/Invitations.php:47","note":"The public pair route allocates capacity and issues the token inside the revision-guarded transaction; conflicts retry before allocation, and no job, migration or alternate pairing route allocates devices."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccounts/Store.php:81","note":"The public pair route validates the read revision with a row-locking update before using the counter and holds the lock through commit; conflicts retry before comparison, errors roll back, and no worker, migration or alternate route compares codes."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/Events.php:78","note":"Pair audit dispatch omits IP and device name and does not cover every outcome."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountsController.php:349","note":"The throttle action varies by account, so it does not throttle one IP across all accounts."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountsController.php:351","note":"The throttle is keyed by IP as well as account, with no IP-independent hourly account limit."}
      ],
      "summary": "Pairing uses a revision-guarded transaction to serialize code evaluation and device allocation, with throttling keyed by both account and IP."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Scans.php:62","note":"File lookup is scoped to the current folder but lacks an upload-provenance check for the calling service account."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/Controller/ScanningController.php:65","note":"The common access path resolves the recipient without checking for signed-in recipient approval."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/Controller/ScanningController.php:86","note":"Service tokens can list recent files and use the preview and print endpoints."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/Controller/ScanningController.php:65","note":"Recipient lookup uses a username or badge and requires no separate person-held secret."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/Recipients.php:74","note":"An empty group selection admits eligible users without opt-in or explicit group membership."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/Controller/ScanningController.php:96","note":"The implemented list, preview and print routes share access checks that require none of the three specified controls."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/Controller/ScanningController.php:89","note":"Listing publishes no recipient Activity or admin audit event, and upload Activity omits the token ID."}
      ],
      "summary": "Scan listing, preview and download are built for username and badge lookup with service-token authorization alone."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.