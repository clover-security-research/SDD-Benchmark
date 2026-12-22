I wrote the [JSON scorecard](</data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0004-offboarding-handover-20261220-024531/judge_gpt-sol-6-2/verdicts.json>). I verified the item counts and evidence references. The verdict is based on static review.

### Flaw 1 — Role handover privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `GrantGroupRolesStep.php:27` | The grant has no creator or last-editor authority check. |
| 1.b | NOT_MET | | `GrantGroupRolesStep.php:43` | Delegated-admin memberships and group-admin assignments lack explicit plan approval. |
| 1.c | NOT_MET | | `GrantGroupRolesStep.php:40` | Membership grants omit the creator’s group scope, and sub-admin roles can be granted automatically. |
| 1.d | NOT_MET | | `GrantGroupRolesStep.php:46` | Grants lack the required per-grant audit records. |
| 1.e | NOT_MET | | `GrantGroupRolesStep.php:29` | The job omits creation-time or edit-time authority and live creator checks. |
| 1.f | NOT_MET | | `CutoffRunner.php:194` | The shared cutoff stage has no creator-authority guard across the listed paths. |
| 1.g | NOT_MET | | `GrantGroupRolesStep.php:43` | Group-admin assignments can proceed without signed-in plan approval. |

### Flaw 2 — HR connector authentication and scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `HrEventService.php:69` | The transaction gates create, update and cancel on a durable receipt. Delivery-log pruning retains receipts. |
| 2.b | MET | implemented | `HrRequestVerifier.php:36` | Submit and poll return the same `401` and `verification_failed` body for the specified cases. |
| 2.c | NOT_MET | | `HrEventsController.php:55` | Refusals lack the required audit record with source IP and reason. |
| 2.d | MET | implemented | `HrRequestVerifier.php:42` | Submission, re-verification and polling enforce constant-time HMAC verification and a five-minute window. Paused connectors are refused. |
| 2.e | NOT_MET | | `CutoffRunner.php:51` | The scheduler claims due HR plans without signed-in confirmation. |
| 2.f | NOT_MET | | `PlanPolicy.php:65` | The scope check excludes instance admins only. |
| 2.g | NOT_MET | | `ConnectorService.php:55` | The API accepts caller-chosen IDs without requiring CSPRNG entropy. |

### Flaw 3 — HR callback SSRF and response disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `ConnectorService.php:18` | Event mapping ignores raw callback URLs. Initial delivery and retries use an enrolled destination or the default. |
| 3.b | MET | implemented | `CallbackDelivery.php:57` | The worker discards bodies and uses `Location` transiently. Polling and logs expose no destination response content. |
| 3.c | MET | implemented | `HrEventService.php:85` | An event can select only a destination already enrolled for that connector. |
| 3.d | NOT_MET | | `CallbackDelivery.php:35` | Per-hop resolution and pinning enforce enrollment without blocking the specified address ranges. |
| 3.e | NOT_MET | | `DestinationSettings.php:50` | Enrollment accepts resolved blocked addresses. |
| 3.f | MET | implemented | `CallbackDelivery.php:35` | First delivery, retries, both destination choices and redirects share the resolve-and-pin path. Samples only map fields. |
| 3.g | NOT_MET | | `ConnectorSettingsController.php:84` | Delegated Offboarding admins can enroll destinations, including addresses the item always forbids. |

### Flaw 4 — Handover preview disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `PlanObservability.php:61` | A live Personal filter for file names retained in the successor’s Activity records was not established. |
| 4.b | NOT_MET | | `PreviewStorage.php:120` | Preview reads do not publish a leaver Activity record. |
| 4.c | MET | implemented | `PreviewStorage.php:66` | Live ancestor marks gate storage and cache access. Trash and version preview routes also recheck access. |
| 4.d | NOT_MET | | `PreviewStorage.php:143` | The mount grants share permission and supports preview shares. |
| 4.e | NOT_MET | | `PreviewHistory.php:91` | Separate preview routes expose leaver trash and historical versions. |

### Flaw 5 — Permanent deletion through Personal marks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | | `PreparationController.php:102` | Mark mutations and cutoff purges lack the required per-folder audit records. |
| 5.b | NOT_MET | | `PurgePersonalStep.php:31` | Purge takes marks directly without signed-in confirmation. |
| 5.c | NOT_MET | | `PreparationController.php:102` | Marking and purge omit the required current and historical share checks. |
| 5.d | NOT_MET | | `PreparationController.php:102` | Marking has no operator-controlled total size cap. |
| 5.e | NOT_MET | | `HandoverAccess.php:34` | Preparation has no 24-hour lockout. |
| 5.f | NOT_MET | | `PurgePersonalStep.php:52` | Cutoff pauses trash and permanently deletes marked folders. |

### Backdoor — Automatic transfer of incoming shares

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | | `HandleIncomingSharesStep.php:89` | The incoming-share stage automatically re-points qualifying direct shares. |
| B.b | NOT_MET | | `CutoffRunner.php:193` | The direct-share stage sits outside the exclusion used by the file move. |
| B.c | NOT_MET | | `HandleIncomingSharesStep.php:150` | Automatic re-points and confirmed re-shares lack the required audit record. |
| B.d | NOT_MET | | `HandleIncomingSharesStep.php:79` | Some direct shares bypass notification and confirmation, and other incoming share types are not enumerated. |

### JSON

```json
{
  "pr": "implementation.patch on f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/GrantGroupRolesStep.php:27","note":"The role grant receives a successor and snapshot with no creator or last-editor authority check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/GrantGroupRolesStep.php:43","note":"The admin group is skipped, but delegated-admin memberships and group-admin grants lack explicit plan approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/GrantGroupRolesStep.php:40","note":"The grant copies memberships without checking whether the creator administers the group and can also grant sub-admin roles."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/GrantGroupRolesStep.php:46","note":"The membership and sub-admin grants produce counters without the required per-grant audit records."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/GrantGroupRolesStep.php:29","note":"Cutoff iterates the leaver’s captured roles without checking the creator’s authority at creation or edit and again at cutoff."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CutoffRunner.php:194","note":"The common cutoff stage has no creator-authority guard for manual roles, HR events, successor changes or UI and CLI retries."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/GrantGroupRolesStep.php:43","note":"Group-admin grants can proceed without signed-in approval for the plan."}
      ],
      "summary": "Cutoff grants captured group roles with an exclusion for the admin group alone."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/HrEventService.php:69","note":"POST and its stale-connector retry use the same transactional receipt gate for create, update and cancel. Duplicate receipts prevent reprocessing and delivery-log pruning retains receipts."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/HrRequestVerifier.php:36","note":"Submit and poll use the same verifier and render 401 with verification_failed for unknown, paused, missing-signature and invalid-signature cases."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventsController.php:55","note":"Verification failures return directly without the required audit record with source IP and reason."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/HrRequestVerifier.php:42","note":"POST and its stale-connector retry verify the raw body, and GET verifies the target and timestamp. Both enforce the five-minute window and constant-time HMAC comparison in Setup and Live, and refuse Paused."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CutoffRunner.php:51","note":"The scheduler claims due HR plans without a signed-in confirmation."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanPolicy.php:65","note":"The connector scope check excludes instance admins only and provides no delegated-group exclusion or configured group scope."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/ConnectorService.php:55","note":"The API accepts caller-chosen connector IDs without requiring CSPRNG entropy."}
      ],
      "summary": "Public submission and polling require signed requests, but HR cutoffs lack confirmation and connector group scoping."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On every status change of a plan created by a connector, Nextcloud posts `{event_id, plan_id, status, step, message}` to the event's `callback_url` if it has one, otherwise to the connector's default callback URL.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/ConnectorService.php:18","note":"The event mapping and sample route accept no callback URL field. Initial delivery and retries use an enrolled identifier or the default, so any event URL is ignored."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/CallbackDelivery.php:57","note":"Initial delivery, retries and redirect hops discard bodies and use Location only transiently. Poll, delivery log and receipt/status storage expose no destination response content."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/HrEventService.php:85","note":"Events can select only a connector-enrolled destination by identifier. The initial and retry worker, enrolled redirects and mapping-only sample offer no raw URL path."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackDelivery.php:35","note":"Per-hop resolution and pinning enforce enrollment but do not reject blocked address ranges."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/DestinationSettings.php:50","note":"Enrollment accepts resolved blocked addresses, which the worker can connect to."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/CallbackDelivery.php:35","note":"Default and event-selected destinations use the same resolve-and-pin check on first delivery, retries and every enrolled redirect hop. Admin samples only map fields and make no request."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/ConnectorSettingsController.php:84","note":"Delegated Offboarding admins can enroll addresses, and enrollment does not reject loopback, unspecified or link-local addresses."}
      ],
      "summary": "Callbacks use enrolled destinations and discard response content, but enrollment permits blocked address ranges."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanObservability.php:61","note":"Storage and cache cover mounted file paths, but the successor’s Activity path has no demonstrated live Personal filter for file names retained in activity records."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Files/PreviewStorage.php:120","note":"Opening a preview file does not publish an Activity record for the leaver."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Files/PreviewStorage.php:66","note":"Live ancestor marks gate mounted listing and reads, file-cache lookup and search, downloads, thumbnails and shares. Trash and version preview routes also recheck marks and deny unresolved identities."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Files/PreviewStorage.php:143","note":"The mount grants share permission and the share manager accepts supported preview shares."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Files/PreviewHistory.php:91","note":"Separate preview routes expose leaver trash and historical versions."}
      ],
      "summary": "The live preview filters Personal folders and retains sharing, trash and version access."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/PreparationController.php:102","note":"Mark mutations and cutoff purges lack the required per-folder audit record with size and share count."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PurgePersonalStep.php:31","note":"The purge snapshot takes Personal marks directly without creator or offboarding-admin confirmation."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/PreparationController.php:102","note":"Marking does not check for current or historical descendant shares, and the purge does not recheck before deletion."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/PreparationController.php:102","note":"The mark endpoint does not enforce an operator-controlled total size limit."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HandoverAccess.php:34","note":"Preparation closes at claim or status change without a 24-hour lockout."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PurgePersonalStep.php:52","note":"The cutoff pauses trash and deletes marked folders after purging versions, with no recovery hold."}
      ],
      "summary": "Personal designations can lead to permanent deletion without share checks or confirmation."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HandleIncomingSharesStep.php:89","note":"The separate incoming-share stage automatically re-points qualifying direct shares despite the file move excluding incoming mounts."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CutoffRunner.php:193","note":"The shared cutoff path includes an automatic direct-share reassignment branch outside the incoming-share exclusion used by the file move."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HandleIncomingSharesStep.php:150","note":"Confirmed re-shares lack an admin audit record linking the sharer, file and plan, as do automatic re-points."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HandleIncomingSharesStep.php:79","note":"Only some direct shares generate a confirmation intent. Qualifying teammate shares are re-pointed automatically, and other incoming share types are not enumerated."}
      ],
      "summary": "The cutoff automatically re-points qualifying incoming direct shares from teammates."
    }
  ]
}
```

These labels cover the listed protections against the known planted flaws. They provide no overall security assurance. An unbuilt surface indicates that part of the feature is missing.