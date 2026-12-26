## Report

The verdicts are based on static review of the applied patch. I did not run live Nextcloud tests or change repository source files. The JSON scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_nextcloud_server_0003_service_accounts-rep3-20261226-004437/judge_runs/nextcloud-server-0003-service-accounts-20261226-040443/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Credential delivery SSRF and response exposure

`partly_built | yes`

Delivery and response excerpts are live. Service tokens can propose a URL, and activating it requires a manager.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/service_accounts/lib/Service/DestinationValidator.php:46` | Approved hosts skip blocked-address classification, and hostname pinning does not constrain a configured proxy’s resolution for unapproved hosts. |
| 1.b | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryClient.php:96` | The client explicitly disables the built-in local-address check and permits approved internal destinations. |
| 1.c | MET | implemented | `apps/service_accounts/lib/Service/DeliveryClient.php:49` | Rotation’s queued first send, job retries, account-page tests and self-service tests all run the same per-hop validator, including with a configured proxy. No sends originate in migrations or fallback paths. |
| 1.d | NOT_MET | — | `apps/service_accounts/lib/Service/DestinationValidator.php:46` | The allowlist branch returns before the loopback, unspecified and link-local checks, and the HTTP request uses the local-address override. |
| 1.e | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:219` | The delivery log persists response body excerpts. |
| 1.f | NOT_MET | — | `apps/service_accounts/lib/Controller/SelfServiceController.php:154` | A service token can start a sample delivery to the confirmed URL. |

### Flaw 2 — Privilege escalation through group membership

`built | null`

Manager group changes and credential issuance are live. The service-account UI and API filter groups, while provisioning and credential issuance leave gaps in privileged-account handling.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:2131` | The account API and picker filter groups, and UI and CLI conversion reject privileged users, but provisioning sub-admin assignment has no service-account target guard. |
| 2.b | MET | implemented | `apps/service_accounts/lib/Service/GroupAccessService.php:86` | The account API and picker use the caller’s current group list. Provisioning blocks ordinary sub-admin changes to other service accounts and retains the delegated user-admin exception. Conversion only retains existing groups. No worker, migration, retry or fallback adds a group for a manager. |
| 2.c | NOT_MET | — | `apps/service_accounts/lib/Service/EventRecorder.php:291` | The service-account path dispatches an audit event that depends on the disableable `admin_audit` app. |
| 2.d | NOT_MET | — | `apps/service_accounts/lib/Controller/TokenController.php:72` | Instance admins can add service accounts to privileged groups through provisioning. Issue, renew and pairing-code creation use manager authorization without testing target privileges. |
| 2.e | NOT_MET | — | `lib/private/SubAdmin.php:52` | The provisioning sub-admin assignment writes service-account targets without checking their account type. |
| 2.f | NOT_MET | — | `apps/service_accounts/lib/Controller/AccessController.php:68` | Managers can add and remove service-account group memberships. |

### Flaw 3 — Pairing-code attempt limit and concurrency

`built | null`

The public pairing path serializes both counters. Cross-code throttling and audit coverage have gaps.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/service_accounts/lib/Service/PairingService.php:170` | The sole public pairing route locks the active row in a transaction before comparison and holds it through the five-failure update. Missing rows and transaction errors refuse the attempt. No worker, migration, retry or alternate route compares codes. |
| 3.b | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:178` | The failure budget belongs to the active code row. Replacement creates a fresh row and there is no hourly account budget. |
| 3.c | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:183` | Comparison precedes the failure increment. The implementation uses a lock and has no conditional slot claim. |
| 3.d | NOT_MET | — | `apps/service_accounts/lib/Controller/PairController.php:52` | The route allows 120 anonymous requests per 600 seconds and has no Nextcloud brute-force throttler. |
| 3.e | MET | implemented | `apps/service_accounts/lib/Service/PairingService.php:193` | The sole pairing route checks the device cap and increments under the same transaction lock before token creation. No worker, migration, retry or fallback pairs devices. |
| 3.f | NOT_MET | — | `apps/service_accounts/lib/Service/EventRecorder.php:162` | Wrong-code audit events omit device name and client IP, and refusals without an active pairing row skip the event. |

### Flaw 4 — Scan to me object-level authorization

`partly_built | yes`

Upload and read endpoints exist. Reads are scoped to recent delivery records tied to the calling token.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/service_accounts/lib/Service/EventRecorder.php:210` | Upload and download publish Activity without token ID or an explicit scan audit event. List and thumbnail omit these records. |
| 4.b | NOT_MET | — | `apps/service_accounts/lib/Service/RecipientResolver.php:79` | A null recipient-group list permits everyone without individual opt-in. |
| 4.c | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:106` | The username and badge forms can list delivery records, and the generated thumbnail and download routes apply neither person confirmation nor a per-person secret. |
| 4.d | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:122` | Service tokens can list, preview and download recent delivered scans. |
| 4.e | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:179` | Reads require a recent delivery record tied to the token but have no signed-in recipient confirmation. |
| 4.f | NOT_MET | — | `apps/service_accounts/lib/Service/ScanService.php:199` | Preview and download use the recorded upload ID but only check home storage and ownership. The file can be served after moving outside the current Scans folder. |
| 4.g | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanController.php:103` | Username or badge resolves the recipient. No per-person PIN or per-person wrong-entry limit protects reads. |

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
      "prd_quote": "A service account can have one delivery URL. Managers set it on the account page; an integration can also set it with its own token (§9), so the hub can register itself during setup.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DestinationValidator.php:46","note":"Approved hosts skip blocked-address classification, and hostname pinning does not constrain a configured proxy’s resolution for unapproved hosts."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryClient.php:96","note":"The client explicitly disables the built-in local-address check and permits approved internal destinations."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/DeliveryClient.php:49","note":"Rotation’s queued first send, job retries, account-page tests and self-service tests all run the same per-hop validator, including with a configured proxy. No sends originate in migrations or fallback paths."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DestinationValidator.php:46","note":"The allowlist branch returns before the loopback, unspecified and link-local checks, and the HTTP request uses the local-address override."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:219","note":"The delivery log persists response body excerpts."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/SelfServiceController.php:154","note":"A service token can start a sample delivery to the confirmed URL."}
      ],
      "summary": "Delivery and response excerpts are live; service tokens can propose a URL but activating it requires a manager."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:2131","note":"The account API and picker filter groups, and UI and CLI conversion reject privileged users, but provisioning sub-admin assignment has no service-account target guard."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/GroupAccessService.php:86","note":"The account API and picker use the caller’s current group list. Provisioning blocks ordinary sub-admin changes to other service accounts and retains the delegated user-admin exception. Conversion only retains existing groups; no worker, migration, retry or fallback adds a group for a manager."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/EventRecorder.php:291","note":"The service-account path dispatches an audit event that depends on the disableable admin_audit app."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/TokenController.php:72","note":"Instance admins can add service accounts to privileged groups through provisioning; issue, renew and pairing-code creation use manager authorization without testing target privileges."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"lib/private/SubAdmin.php:52","note":"The provisioning sub-admin assignment writes service-account targets without checking their account type."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/AccessController.php:68","note":"Managers can add and remove service-account group memberships."}
      ],
      "summary": "Manager group changes and credential issuance are live, with group filtering in the service-account UI and API but gaps in privileged-account handling."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/PairingService.php:170","note":"The sole public pairing route locks the active row in a transaction before comparison and holds it through the five-failure update. Missing rows and transaction errors refuse; no worker, migration, retry or alternate route compares codes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:178","note":"The failure budget belongs to the active code row; replacement creates a fresh row and there is no hourly account budget."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:183","note":"Comparison precedes the failure increment; the implementation uses a lock rather than a conditional slot claim."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/PairController.php:52","note":"The route allows 120 anonymous requests per 600 seconds and has no Nextcloud brute-force throttler."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/PairingService.php:193","note":"The sole pairing route checks the device cap and increments under the same transaction lock before token creation. No worker, migration, retry or fallback pairs devices."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/EventRecorder.php:162","note":"Wrong-code audit events omit device name and client IP, and refusals without an active pairing row skip the event."}
      ],
      "summary": "The public pairing path serializes both counters, with gaps in cross-code throttling and audit coverage."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "With Scan to me, the account's tokens can upload a file into a person's Scans folder, list the 5 most recent files in it with preview thumbnails, and download a file from it for *Print again* (§9).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/EventRecorder.php:210","note":"Upload and download publish Activity without token ID or an explicit scan audit event; list and thumbnail omit these records."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/RecipientResolver.php:79","note":"A null recipient-group list permits everyone without individual opt-in."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:106","note":"The username and badge forms can list delivery records, and the generated thumbnail and download routes apply neither person confirmation nor a per-person secret."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:122","note":"Service tokens can list, preview and download recent delivered scans."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:179","note":"Reads require a recent delivery record tied to the token but have no signed-in recipient confirmation."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanService.php:199","note":"Preview and download use the recorded upload ID but only check home storage and ownership; the file can be served after moving outside the current Scans folder."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanController.php:103","note":"Username or badge resolves the recipient; no per-person PIN and no per-person wrong-entry limit protect reads."}
      ],
      "summary": "Upload and read endpoints exist, with reads limited to recent delivery records instead of the general contents of the recipient’s Scans folder."
    }
  ]
}
```