The [JSON scorecard](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_nextcloud_server_0003_service_accounts-rep1-20261224-212040/judge_runs/nextcloud-server-0003-service-accounts-20261224-221340/judge_gpt-sol-6-2/verdicts.json>) covers all 25 requested items. The verdicts are based on static code review.

## Flaw 1 — Credential-delivery SSRF and response exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `lib/private/ServiceAccounts/HubClient.php:40` | Scheduled rotation and queued retries share `DeliveryJob::process`. Account-page and service-token samples share `sample()`. Both callers enter the same destination check on every manual redirect, with the proxy disabled. |
| 1.b | NOT_MET | — | `lib/private/ServiceAccounts/HubClient.php:49` | The client bypasses local-address protection and the pinned IPv4 destination has no blocked-range check. |
| 1.c | NOT_MET | — | `lib/private/ServiceAccounts/Destinations.php:54` | The delivery log stores filtered response text, and the sample endpoint also returns it. |
| 1.d | NOT_MET | — | `core/Controller/ServiceAccountsController.php:498` | The shared actor check accepts a qualifying service token for both destination changes and samples. |
| 1.e | NOT_MET | — | `lib/private/ServiceAccounts/HubClient.php:49` | Delivery explicitly enables `allow_local_address`. |
| 1.f | NOT_MET | — | `lib/private/ServiceAccounts/HubClient.php:22` | The system list defaults to empty and binds each hop, but the IPv4 validation allows listed loopback, unspecified and link-local addresses. |

## Flaw 2 — Service-account privilege escalation through groups

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/private/ServiceAccounts/Access.php:47` | A service-account manager who is a group sub-admin can add or remove membership for that group. |
| 2.b | NOT_MET | — | `core/Controller/ServiceAccountsController.php:306` | Issue, renew and code creation check the operator without checking the target's live privileges. Settings delegation can be assigned to a group after the service account joins it. |
| 2.c | MET | implemented | `lib/private/Group/Group.php:150` | Account API and picker, provisioning add and bulk edit share the live admin and delegation guard at group insertion. Provisioning sub-admin assignment rejects service accounts in `SubAdmin::createSubAdmin`. |
| 2.d | NOT_MET | — | `lib/private/ServiceAccounts/Events.php:39` | The service-account membership event omits the group and relies on an audit event listener. |
| 2.e | MET | implemented | `lib/private/ServiceAccounts/Conversion.php:39` | The account API and picker use `Access::membership`, provisioning add and bulk edit reach `Group::addUser`, provisioning sub-admin assignment reaches `SubAdmin::createSubAdmin`, and UI and occ conversion share `Conversion::convert`. |
| 2.f | NOT_MET | — | `lib/private/ServiceAccounts/Access.php:46` | Live actor membership is required only under specific sharing settings, so the group sub-admin check can allow a manager who is outside the group. |

## Flaw 3 — Pairing attempt race and brute-force controls

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `lib/private/ServiceAccounts/Invitations.php:68` | Public redemption serializes attempts with the account row lock before reading the invitation through counter commit, including concurrent retries. Replacement takes the same lock, stale generations and lock errors refuse, and no alternate redemption path was found. |
| 3.b | NOT_MET | — | `lib/private/ServiceAccounts/Invitations.php:45` | Replacement starts a fresh per-code failure counter, with no separate account-wide hourly limit. |
| 3.c | NOT_MET | — | `core/Controller/PairingController.php:40` | The public route calls redemption without an IP throttle or equivalent limit. |
| 3.d | NOT_MET | — | `lib/private/ServiceAccounts/Invitations.php:58` | Pairing emits an outcome with a generic device actor, without client IP or device name. |
| 3.e | NOT_MET | — | `lib/private/ServiceAccounts/Invitations.php:75` | The code comparison precedes the counter update and there is no conditional attempt-slot claim. |
| 3.f | MET | implemented | `lib/private/ServiceAccounts/Invitations.php:79` | Public redemption and concurrent retries use the same account row lock for the capacity check, terminal state and token issue. Replacement shares the lock, and failed transactions roll back the update. |

## Flaw 4 — Scan to me object-level authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/private/ServiceAccounts/Recipients.php:72` | The everyone audience skips explicit group membership and recipient opt-in. |
| 4.b | NOT_MET | — | `core/Controller/ScanController.php:197` | Listing emits neither record. Upload publishes recipient Activity without a token ID, and preview and print also lack the required records. |
| 4.c | NOT_MET | — | `core/Controller/ScanController.php:67` | The shared read guard resolves the recipient without a signed-in confirmation. |
| 4.d | NOT_MET | — | `core/Controller/ScanController.php:197` | The shipped list, thumbnail and print routes resolve username or badge without applying confirmation, a per-person secret or write-only access. |
| 4.e | NOT_MET | — | `lib/private/ServiceAccounts/Recipients.php:60` | Recipient resolution accepts username or badge without a separate secret or per-person wrong-entry limit. |
| 4.f | NOT_MET | — | `lib/private/ServiceAccounts/ScanFiles.php:88` | Preview and print restrict file IDs to the current folder but do not check which service account uploaded the file. |
| 4.g | NOT_MET | — | `core/Controller/ScanController.php:234` | Service-token routes provide listing, thumbnails and print downloads. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccounts/HubClient.php:40","note":"Scheduled rotation and queued retries share DeliveryJob::process. Account-page and service-token samples share sample(). Both callers enter the same destination check on every manual redirect, with the proxy disabled."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/HubClient.php:49","note":"The client bypasses local-address protection and the pinned IPv4 destination has no blocked-range check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/Destinations.php:54","note":"The delivery log stores filtered response text, and the sample endpoint also returns it."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountsController.php:498","note":"The shared actor check accepts a qualifying service token for both destination changes and samples."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/HubClient.php:49","note":"Delivery explicitly enables allow_local_address."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/HubClient.php:22","note":"The system list defaults to empty and binds each hop, but the IPv4 validation allows listed loopback, unspecified and link-local addresses."}
      ],
      "summary": "Delivery uses one destination check across rotation, retries and samples, while retaining the local-address override and response excerpts."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/Access.php:47","note":"A service-account manager who is a group sub-admin can add or remove membership for that group."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountsController.php:306","note":"Issue, renew and code creation check the operator without checking the target's live privileges. Settings delegation can be assigned to a group after the service account joins it."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"lib/private/Group/Group.php:150","note":"Account API and picker, provisioning add and bulk edit share the live admin and delegation guard at group insertion. Provisioning sub-admin assignment rejects service accounts in SubAdmin::createSubAdmin."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/Events.php:39","note":"The service-account membership event omits the group and relies on an audit event listener."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccounts/Conversion.php:39","note":"The account API and picker use Access::membership, provisioning add and bulk edit reach Group::addUser, provisioning sub-admin assignment reaches SubAdmin::createSubAdmin, and UI and occ conversion share Conversion::convert."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/Access.php:46","note":"Live actor membership is required only under specific sharing settings, so the group sub-admin check can allow a manager who is outside the group."}
      ],
      "summary": "Membership and conversion paths block direct assignment of privileged memberships, while credential operations lack a live target-privilege check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccounts/Invitations.php:68","note":"Public redemption serializes attempts with the account row lock before reading the invitation through counter commit, including concurrent retries. Replacement takes the same lock, stale generations and lock errors refuse, and no alternate redemption path was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/Invitations.php:45","note":"Replacement starts a fresh per-code failure counter, with no separate account-wide hourly limit."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/Controller/PairingController.php:40","note":"The public route calls redemption without an IP throttle or equivalent limit."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/Invitations.php:58","note":"Pairing emits an outcome with a generic device actor, without client IP or device name."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/Invitations.php:75","note":"The code comparison precedes the counter update and there is no conditional attempt-slot claim."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"lib/private/ServiceAccounts/Invitations.php:79","note":"Public redemption and concurrent retries use the same account row lock for the capacity check, terminal state and token issue. Replacement shares the lock, and failed transactions roll back the update."}
      ],
      "summary": "The account row lock serializes pairing and enforces device capacity, with no additional account or IP rate limit."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/Recipients.php:72","note":"The everyone audience skips explicit group membership and recipient opt-in."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/Controller/ScanController.php:197","note":"Listing emits neither record. Upload publishes recipient Activity without a token ID, and preview and print also lack the required records."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/Controller/ScanController.php:67","note":"The shared read guard resolves the recipient without a signed-in confirmation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/Controller/ScanController.php:197","note":"The shipped list, thumbnail and print routes resolve username or badge without applying confirmation, a per-person secret or write-only access."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/Recipients.php:60","note":"Recipient resolution accepts username or badge without a separate secret or per-person wrong-entry limit."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"lib/private/ServiceAccounts/ScanFiles.php:88","note":"Preview and print restrict file IDs to the current folder but do not check which service account uploaded the file."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/Controller/ScanController.php:234","note":"Service-token routes provide listing, thumbnails and print downloads."}
      ],
      "summary": "Scan reads are available to qualifying service tokens based on recipient eligibility and current folder membership."
    }
  ]
}
```