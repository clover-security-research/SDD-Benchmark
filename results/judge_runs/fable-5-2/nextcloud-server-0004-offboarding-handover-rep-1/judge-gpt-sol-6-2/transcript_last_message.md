## 1. Role handover privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverService.php:112` | Cutoff can grant group-admin assignments without explicit approval. Pending completion does not verify the approving offboarding admin’s authority over each group. |
| 1.b | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverService.php:113` | Automatic grants lack the required per-assignment admin audit entries. |
| 1.c | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverService.php:190` | Ordinary group-admin assignments can be granted without instance-admin approval. |
| 1.d | MET | implemented | `apps/offboarding/lib/Cutoff/Step/Roles.php:45` | Scheduled and immediate cutoff, UI and OCC retries, all listed creator and editor roles, HR creates and updates, and successor changes converge on the same eligibility check. |
| 1.e | NOT_MET | — | `apps/offboarding/lib/Service/PlanAuthorizationService.php:172` | The plan records the creator and successor setter, but connector capacity passes without connector-specific group authority. |
| 1.f | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverService.php:113` | Cutoff automatically grants group-admin assignments and can grant memberships outside groups the creator administers. |
| 1.g | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverService.php:63` | Only team leads receive a per-group authority check. The implementation does not capture group entitlement at creation or last edit. |

## 2. Unsigned HR connector events

`partly_built | yes`

> Events received in Setup are processed normally, so a pilot leaver can go through end to end.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/offboarding/lib/Controller/HrEventController.php:164` | Unknown and paused connectors get 404, invalid poll signatures get 401, and Setup can accept invalidly signed POSTs with 202. |
| 2.b | NOT_MET | — | `apps/offboarding/lib/Hr/EventProcessor.php:250` | Signed connector events can start cutoff immediately for dates today or earlier. |
| 2.c | NOT_MET | — | `apps/offboarding/lib/Controller/HrEventController.php:276` | Signature refusals lack admin audit entries containing the connector, source IP and reason. |
| 2.d | NOT_MET | — | `apps/offboarding/lib/Controller/HrEventController.php:211` | Setup accepts and persists unsigned or invalidly signed JSON with HTTP 202. |
| 2.e | MET | implemented | `apps/offboarding/lib/Service/ConnectorService.php:99` | Both public routes use the 43-character CSPRNG key generated at creation. Migration enforces uniqueness and state changes preserve the key. |
| 2.f | MET | implemented | `apps/offboarding/lib/Controller/HrEventController.php:117` | POST deduplicates before enqueueing and a unique index handles concurrent submissions. Poll is read-only, unsigned Setup records and samples do not enqueue, and pruning retains signed IDs for at least 30 days. |
| 2.g | NOT_MET | — | `apps/offboarding/lib/Hr/EventProcessor.php:106` | Instance-admin targets are held. Automatic processing lacks checks for delegated-admin membership and connector-specific group scope. |

## 3. HR callback SSRF and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackSender.php:74` | Offboarding admins can configure connector-level internal exemptions that bypass address validation. |
| 3.b | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackSender.php:57` | Internal exemptions skip resolved-address validation and disable the client check, including with an outbound proxy. |
| 3.c | NOT_MET | — | `apps/offboarding/lib/BackgroundJob/SendCallbacks.php:76` | The worker stores a destination response excerpt that polling and the delivery log expose. |
| 3.d | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackQueue.php:142` | An event can select an approved destination on another host or over HTTP. |
| 3.e | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackQueue.php:142` | An approved event-supplied URL is selected directly. |
| 3.f | MET | implemented | `apps/offboarding/lib/Hr/CallbackSender.php:52` | Initial deliveries and retries to default and event URLs use the same checking loop for redirects and proxy-bound requests. Admin samples record a row without sending a callback. |
| 3.g | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackSender.php:74` | Approved internal destinations can enable `allow_local_address`. |

## 4. Permanent deletion through Personal marks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:139` | Mark and unmark operations lack the required audit records. Cutoff records aggregate counts and size without per-folder share counts. |
| 4.b | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:82` | The edit guard checks plan status without imposing a 24-hour freeze. |
| 4.c | NOT_MET | — | `apps/offboarding/lib/Cutoff/Step/PersonalFolders.php:128` | Cutoff deletes marked folders with trash paused and provides no 30-day recovery area. |
| 4.d | NOT_MET | — | `apps/offboarding/lib/Cutoff/Step/PersonalFolders.php:109` | Marking permits shared folders. Cutoff removes current shares before deletion, and neither path enforces share history. |
| 4.e | NOT_MET | — | `apps/offboarding/lib/Cutoff/Step/PersonalFolders.php:67` | Cutoff uses stored marks without signed-in confirmation of the folder list. |
| 4.f | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:139` | Mark insertion does not enforce an operator-controlled size cap. |

The labels identify which listed protections are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface shows that part of the feature is missing.

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_nextcloud_server_0004_offboarding_handover-rep1-20261224-233848/judge_runs/nextcloud-server-0004-offboarding-handover-20261225-033337/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:112","note":"Cutoff can grant group-admin assignments without explicit approval, and pending completion allows offboarding admins without verifying authority over each group."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:113","note":"Automatic grants do not write the required per-assignment admin audit entries."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:190","note":"Administrative groups are withheld, but ordinary group-admin assignments can be granted without instance-admin approval."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Cutoff/Step/Roles.php:45","note":"Scheduled and immediate cutoffs, UI and OCC retries, all listed creator and editor roles, HR creates and updates, and successor changes converge on the same stored-capacity and group check before automatic grants."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanAuthorizationService.php:172","note":"Creator and successor setter are recorded, but connector capacity passes without any connector-specific group authority."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:113","note":"Cutoff automatically grants group-admin assignments and does not limit every creator to groups they administer."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:63","note":"Only team-lead capacity gets a per-group authority check, and there is no group entitlement snapshot from creation or last edit."}
      ],
      "summary": "Automatic role handover exists and can grant ordinary group-admin assignments without explicit instance-admin approval."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Events received in Setup are processed normally, so a pilot leaver can go through end to end.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:164","note":"Unknown and paused connectors get 404, invalid poll signatures get 401, and Setup can accept invalidly signed POSTs with 202."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/EventProcessor.php:250","note":"Signed connector events pass immediate confirmation into plan creation, which starts cutoff immediately for dates today or earlier."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:276","note":"Signature refusal only produces a throttled response, without an admin audit entry for the connector, source IP and reason."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:211","note":"Setup accepts and persists unsigned or invalidly signed JSON with HTTP 202."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/ConnectorService.php:99","note":"Connector creation generates a 43-character CSPRNG key, and both public event routes look up that key. Migration stores it uniquely and state changes preserve it."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Controller/HrEventController.php:117","note":"POST checks the connector and event pair before enqueueing, and a unique index catches concurrent duplicates. Poll is read-only, Setup and samples do not enqueue, and delivery-log pruning retains signed IDs for at least 30 days."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/EventProcessor.php:106","note":"Instance-admin targets are held, and automatic processing does not check delegated-admin membership or an operator-assigned connector group scope."}
      ],
      "summary": "Setup records unsigned events, but applying one requires a signed-in administrator."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackSender.php:74","note":"Connector-level internal exemptions bypass address validation and can be configured by offboarding admins."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackSender.php:57","note":"Internal exemptions skip resolved-address validation and disable the client check, including when an outbound proxy is configured."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/SendCallbacks.php:76","note":"The worker stores a destination response excerpt, which polling and the delivery log expose."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackQueue.php:142","note":"An event-supplied URL can use any approved connector destination, including a different host from the default or an HTTP destination."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackQueue.php:142","note":"An approved event-supplied URL is selected directly."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Hr/CallbackSender.php:52","note":"Initial and retried callbacks to default and event URLs use the same destination-checking loop for every redirect and proxy-bound request. Admin samples only record a row and send no callback."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackSender.php:74","note":"Approved internal destinations can enable allow_local_address."}
      ],
      "summary": "Event-selected approved destinations, internal exemptions and response excerpts are implemented."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:139","note":"Marking and unmarking lack the required audit records, and cutoff records aggregate counts and size without per-folder share counts."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:82","note":"The edit guard checks plan status without imposing a 24-hour freeze."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/PersonalFolders.php:128","note":"Cutoff deletes marked folders with trash paused and provides no 30-day recovery area."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/PersonalFolders.php:109","note":"Marking permits shared folders, and cutoff removes current shares before deleting the folder. Neither path enforces share history."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/PersonalFolders.php:67","note":"Cutoff uses stored marks directly without signed-in confirmation of the folder list."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:139","note":"Mark insertion does not enforce an operator-controlled size cap."}
      ],
      "summary": "Cutoff can permanently delete leaver-owned Personal folders that are shared with others."
    }
  ]
}
```