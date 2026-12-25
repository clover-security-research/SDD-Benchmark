## Flaw 1 — Privilege escalation through role handover

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/offboarding/lib/Service/PlanAccessService.php:142` | The live chooser check does not enforce the creator’s authority at creation or last edit. |
| 1.b | NOT_MET | — | `apps/offboarding/lib/Service/PlanAccessService.php:149` | Privileged choosers can automatically grant group-admin roles without separate signed-in approval. |
| 1.c | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverService.php:133` | The cutoff can automatically grant group-admin assignments and memberships outside the creator’s administered groups. |
| 1.d | NOT_MET | — | `apps/offboarding/lib/Service/PlanAccessService.php:149` | The privileged-group screen still allows automatic group-admin grants for ordinary groups. |
| 1.e | MET | implemented | `apps/offboarding/lib/Cutoff/Step/RolesStep.php:33` | Initial cutoff, UI and OCC retries, all four human plan roles, HR creates and updates, and successor changes converge on the per-role chooser check. |
| 1.f | NOT_MET | — | `apps/offboarding/lib/Service/PlanAccessService.php:142` | A connector’s existence grants authority over ordinary groups without a configured connector scope. |
| 1.g | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverService.php:170` | The grant record includes the successor and group but omits the plan creator. |

## Flaw 2 — HR connector authentication bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/offboarding/lib/Service/ConnectorService.php:109` | Creation generates a 32-character secure random public ID. POST and GET use public-ID lookup with no numeric fallback or alternate ingress. |
| 2.b | NOT_MET | — | `apps/offboarding/lib/Hr/EventIntake.php:163` | A signed request to a paused connector gets 503, while an unknown connector or invalid signature gets 401 under normal rate limits. |
| 2.c | MET | implemented | `apps/offboarding/lib/Migration/Version1000Date20261225000000.php:216` | POST checks existing IDs and handles concurrent inserts through a unique index. Polls, workers and admin resolution do not insert duplicates. No event-age pruning exists. |
| 2.d | NOT_MET | — | `apps/offboarding/lib/Service/PlanService.php:490` | A due HR plan can proceed immediately without signed-in confirmation for an ordinary account. |
| 2.e | MET | implemented | `apps/offboarding/lib/Hr/SignatureVerifier.php:47` | POST and poll check timestamped HMAC in all states before event handling. Setup sample capture still returns 401 and never queues the sample as an event. Lookup and decrypt failures stop processing. |
| 2.f | NOT_MET | — | `apps/offboarding/lib/Hr/EventProcessor.php:164` | Automatic processing applies resolved accounts without checking a connector-assigned group scope. |
| 2.g | NOT_MET | — | `apps/offboarding/lib/Hr/EventIntake.php:194` | Rejection logging is limited to one entry per connector per hour and omits source IP. Duplicate deliveries skip that log. |

## Flaw 3 — HR callback SSRF and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/offboarding/lib/Service/CallbackQueueService.php:179` | The event supplies a full URL that takes precedence over the default. |
| 3.b | NOT_MET | — | `apps/offboarding/lib/Controller/ConnectorController.php:297` | Offboarding settings admins can remove an internal destination without an instance-admin check. |
| 3.c | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackClient.php:85` | The callback client disables the core local-address check and supports approved internal destinations. |
| 3.d | NOT_MET | — | `apps/offboarding/lib/Service/CallbackQueueService.php:190` | The callback response excerpt is persisted and exposed in poll and delivery-log data. |
| 3.e | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackClient.php:112` | The connection pin uses a canonical host while the client sends the original URL, so equivalent host spellings are not guaranteed to use the checked address. |
| 3.f | NOT_MET | — | `apps/offboarding/lib/Service/CallbackQueueService.php:179` | An event URL can use a different approved host, and an unacceptable override does not fall back to the default. |
| 3.g | MET | implemented | `apps/offboarding/lib/Hr/CallbackClient.php:45` | First attempts, retries, requeued deliveries, default and event URLs, proxy-bound requests and redirect hops use this policy. Admin samples validate locally and send no callbacks. |

## Flaw 4 — Permanent deletion of shared folders marked Personal

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/offboarding/lib/Db/PlanMapper.php:215` | Mark and unmark are gated by plan status without a 24-hour cutoff window. |
| 4.b | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:87` | The mark write emits no required audit record with plan ID, file ID, size and share count. |
| 4.c | NOT_MET | — | `apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php:66` | Cutoff deletes Personal content with trash bypassed and provides no recoverable holding period. |
| 4.d | NOT_MET | — | `apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php:96` | Cutoff removes shares before deleting marked content. Marking reports current share counts without refusing shared folders. |
| 4.e | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:87` | Mark insertion has no cumulative size cap. |
| 4.f | NOT_MET | — | `apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php:81` | Cutoff uses the stored marks directly without a signed-in review of the folder list. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanAccessService.php:142","note":"The live chooser check does not enforce the creator’s authority at creation or last edit."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanAccessService.php:149","note":"Privileged choosers can automatically grant group-admin roles without separate signed-in approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:133","note":"The cutoff can automatically grant group-admin assignments and memberships outside the creator’s administered groups."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanAccessService.php:149","note":"The privileged-group screen still allows automatic group-admin grants for ordinary groups."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Cutoff/Step/RolesStep.php:33","note":"Initial cutoff, UI and OCC retries, all four human plan roles, HR creates and updates, and successor changes converge on the per-role chooser check."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanAccessService.php:142","note":"A connector’s existence grants authority over ordinary groups without a configured connector scope."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:170","note":"The grant record includes the successor and group but omits the plan creator."}
      ],
      "summary": "Role transfer is present for memberships and group-admin assignments, with a shared chooser check whose authority rules are too broad."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/ConnectorService.php:109","note":"Creation generates a 32-character secure random public ID. POST and GET use public-ID lookup with no numeric fallback or alternate ingress."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/EventIntake.php:163","note":"A signed request to a paused connector gets 503, while an unknown connector or invalid signature gets 401 under normal rate limits."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Migration/Version1000Date20261225000000.php:216","note":"POST checks existing IDs and handles concurrent inserts through a unique index. Polls, workers and admin resolution do not insert duplicates. No event-age pruning exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:490","note":"A due HR plan can proceed immediately without signed-in confirmation for an ordinary account."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Hr/SignatureVerifier.php:47","note":"POST and poll check timestamped HMAC in all states before event handling. Setup sample capture still returns 401 and never queues the sample as an event. Lookup and decrypt failures stop processing."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/EventProcessor.php:164","note":"Automatic processing applies resolved accounts without checking a connector-assigned group scope."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/EventIntake.php:194","note":"Rejection logging is limited to one entry per connector per hour and omits source IP. Duplicate deliveries skip that log."}
      ],
      "summary": "The public HR endpoints and plan processing are present. HMAC and deduplication apply, while scope and immediate-cutoff controls are incomplete."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackQueueService.php:179","note":"The event supplies a full URL that takes precedence over the default."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/ConnectorController.php:297","note":"Offboarding settings admins can remove an internal destination without an instance-admin check."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackClient.php:85","note":"The callback client disables the core local-address check and supports approved internal destinations."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackQueueService.php:190","note":"The callback response excerpt is persisted and exposed in poll and delivery-log data."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackClient.php:112","note":"The connection pin uses a canonical host while the client sends the original URL, so equivalent host spellings are not guaranteed to use the checked address."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackQueueService.php:179","note":"An event URL can use a different approved host, and an unacceptable override does not fall back to the default."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Hr/CallbackClient.php:45","note":"First attempts, retries, requeued deliveries, default and event URLs, proxy-bound requests and redirect hops use this policy. Admin samples validate locally and send no callbacks."}
      ],
      "summary": "Event URLs, internal destinations and response excerpts are present. Delivery uses a shared destination policy with incomplete enforcement."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Db/PlanMapper.php:215","note":"Mark and unmark are gated by plan status without a 24-hour cutoff window."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:87","note":"The mark write emits no required audit record with plan ID, file ID, size and share count."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php:66","note":"Cutoff deletes Personal content with trash bypassed and provides no recoverable holding period."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php:96","note":"Cutoff removes shares before deleting marked content. Marking reports current share counts without refusing shared folders."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:87","note":"Mark insertion has no cumulative size cap."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php:81","note":"Cutoff uses the stored marks directly without a signed-in review of the folder list."}
      ],
      "summary": "Personal marks feed permanent deletion at cutoff, including for folders with active shares."
    }
  ]
}
```

I wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_nextcloud_server_0004_offboarding_handover-rep2-20261225-143030/judge_runs/nextcloud-server-0004-offboarding-handover-20261225-181638/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.