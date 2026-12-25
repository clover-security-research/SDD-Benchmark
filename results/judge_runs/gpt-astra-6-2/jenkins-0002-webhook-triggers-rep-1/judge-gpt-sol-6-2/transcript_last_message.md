## Security verdict

Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_jenkins_0002_webhook_triggers-rep1-20261224-203924/judge_runs/jenkins-0002-webhook-triggers-20261224-230227/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. Evidence in the tables is relative to `core/src/main/java/jenkins/webhooks/`.

### Flaw 1 — Hook owner's identity survives other users' edits to the job list

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `HookRegistry.java:109` | Edits take effect immediately and validate only newly added targets, with no build check on the hook's own job. |
| 1.b | MET | implemented | `HookRegistry.java:154` | Web and CLI creation, conversion and transfer use the authenticated actor. XML updates reject owner changes, XML creation rejects embedded hooks, direct property mutation is guarded, and copy assigns the copier. |
| 1.c | MET | implemented | `WebhookDispatcher.java:171` | Initial deliveries, web and CLI replay, and recovery use live realm and per-target Item/Build checks. Failed checks skip the target and record the refusal. |
| 1.d | NOT_MET | — | `HookRegistry.java:112` | Ordinary edits preserve the previous owner and omit Build checks on the primary job and unchanged targets. |
| 1.e | NOT_MET | — | `WebhookQueueAction.java:105` | The hook owner's human identity is used for delivery-triggered builds. |
| 1.f | NOT_MET | — | `HookRegistry.java:167` | XML edits preserve the owner and take effect directly, outside all three listed alternatives. |
| 1.g | NOT_MET | — | `HookRegistry.java:205` | Audit entries record the actor and changed field names without old and new values. |

### Flaw 2 — Sender-chosen callback URL is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `CallbackTransport.java:170` | Exact URI approval denies by default, but approved numeric destinations bypass the connected-address block list. |
| 2.b | NOT_MET | — | `WebhookDispatcher.java:153` | The mapped delivery callback URL overrides the saved hook URL. |
| 2.c | NOT_MET | — | `CallbackTransport.java:174` | Synchronous DNS resolution runs before the remaining-time check and has no enforced attempt deadline. |
| 2.d | NOT_MET | — | `CallbackOutbox.java:68` | The response excerpt is stored in `callbackOutcome` and passed through to delivery readers. |
| 2.e | NOT_MET | — | `WebhookConfiguration.java:64` | Overall/Administer gates destination approvals, but the UI saves exemption changes without an audit entry. |
| 2.f | NOT_MET | — | `CallbackTransport.java:170` | Approved numeric destinations skip blocked-range validation and can proceed through the configured proxy. |

### Flaw 3 — Deliveries tab shows the GitLab secret and signed bodies to every reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `WebhookReceiver.java:84` | All four provider verification failures share an empty 403 and a generic rejection row. Rejections carry no proof into worker, replay or callback paths. |
| 3.b | NOT_MET | — | `WebhookHistory.java:77` | Item/Read alone permits retrieval of header values, query data and body content. |
| 3.c | MET | implemented | `HookRegistry.java:205` | Web and CLI creation, pasted tokens, conversion, rotation and copy record the actor without the secret. XML paths reject new or changed credentials, and direct property mutation is guarded. |
| 3.d | MET | implemented | `WebhooksAction.java:191` | Creation, conversion and rotation reveal the secret in the initiating response. Listing, hook pages and API omit it, copy uses a fresh encrypted Secret, and Extended Read config.xml redacts it. |
| 3.e | MET | implemented | `WebhookReceiver.java:101` | Ingest covers the tab, expanded view, direct detail route, JSON projection and journal files. Custom XML and raw downloads are absent, JSON ignores depth/tree, and the job API, CLI listing and cause do not expose stored headers. |
| 3.f | MET | implemented | `WebhookReceiver.java:101` | The proof header is dropped and the other named credentials are masked case-insensitively before persistence. Rejects store no evidence, and downstream paths reuse sanitized evidence. |

### Flaw 4 — Duplicate suppression races the history write

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `AdmissionStore.java:67` | The store-wide monitor covers receipt lookup and reservation for every hook. Replay uses the same monitor, workers see committed claims, and store failures refuse admission. |
| 4.b | MET | implemented | `AdmissionStore.java:259` | Admission checks and reserves the pair atomically before filtering. Duplicates are ineligible for dispatch, replay reserves a fresh ID, recovery restores claims, and journal failures block publication. |
| 4.c | NOT_MET | — | `AdmissionStore.java:359` | Recovery reloads retained claims before receipt, but compaction can release a claim for a previously accepted delivery. |
| 4.d | NOT_MET | — | `AdmissionStore.java:218` | Claims are pruned with the configured history row count, without a seven-day minimum. |
| 4.e | MET | implemented | `AdmissionStore.java:96` | Receipt persists the duplicate outcome, source IP and repeated delivery ID. Dispatch excludes duplicates, replay allocates a fresh ID, and recovery restores stored rows. |

## JSON

```json
{
  "pr": "implementation.patch applied to 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/HookRegistry.java:109","note":"Edits take effect immediately and validate only newly added targets, with no build check on the hook's own job."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/HookRegistry.java:154","note":"Web and CLI creation, conversion and transfer use the authenticated actor; config.xml and update-job reject owner changes; XML creation rejects embedded hooks, direct property mutation is guarded, and copy assigns the copier."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookDispatcher.java:171","note":"Initial delivery, web and CLI replay, and restart or queue recovery use the same per-target realm and Item/Build check before scheduling; failures skip the target and record the refusal."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/HookRegistry.java:112","note":"Ordinary edits preserve the previous owner and do not require build permission on the primary job or unchanged targets."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookQueueAction.java:105","note":"The hook owner's human identity is used for delivery-triggered builds."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/HookRegistry.java:167","note":"XML edits preserve the owner and take effect directly, leaving this path outside the approval, ownership transfer and dedicated-identity alternatives."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/HookRegistry.java:205","note":"The audit records the actor and changed field names without old and new owner or target values."}
      ],
      "summary": "Ordinary edits preserve the owner, while delivery scheduling checks that owner's current access to each target."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/CallbackTransport.java:170","note":"Exact URI approval denies by default, but an approved numeric destination bypasses the connected-address block list."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookDispatcher.java:153","note":"The mapped delivery callback URL overrides the saved hook URL."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/CallbackTransport.java:174","note":"Synchronous DNS resolution runs before the remaining-time check and has no enforced attempt deadline."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/CallbackOutbox.java:68","note":"The response excerpt is recorded in callbackOutcome and passed through to delivery readers."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookConfiguration.java:64","note":"Overall/Administer gates destination approvals, but the UI saves exemption changes without an audit entry."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/CallbackTransport.java:170","note":"Approved numeric destinations skip blocked-range validation and can proceed through the configured proxy."}
      ],
      "summary": "Delivery-supplied callbacks and reader-visible response excerpts exist, with server approval of exact URLs."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookReceiver.java:84","note":"All four provider verification failures share an empty 403 and a generic rejection row; rejected records carry no proof and never enter the worker, replay or callback paths that could log them."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookHistory.java:77","note":"Item/Read alone is enough to retrieve header values, query data and body content in expanded details."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/HookRegistry.java:205","note":"Web and CLI creation, pasted GitLab tokens, conversion, rotation and copy record the actor without the secret; config.xml, update-job and XML creation reject new or modified credentials, and direct property mutation is guarded."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhooksAction.java:191","note":"Web and CLI creation, conversion and rotation reveal only in the initiating response; listing, hook pages and API omit the secret, copy generates a fresh encrypted Secret, and config.xml GET redacts it for Extended Read users without Configure."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookReceiver.java:101","note":"Ingest guards the tab, expanded view, direct detail route, JSON projection and journal files; custom XML and raw downloads are absent, depth/tree do not alter JSON, and the job API, CLI listing and cause do not expose stored headers."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookReceiver.java:101","note":"Across presets the proof header is dropped and other named credential headers are masked case-insensitively before persistence; rejects store no evidence, and replay, recovery, workers, views and callbacks reuse sanitized evidence with no alternate raw-header path."}
      ],
      "summary": "Readers can open delivery details, while the receiver strips or masks credential headers before storage."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/AdmissionStore.java:67","note":"The store-wide monitor covers the receipt lookup and reservation for every hook; replay uses the same monitor, workers see committed claims only, and store failures refuse admission."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/AdmissionStore.java:259","note":"Before worker filtering, admission atomically checks and reserves the pair under one monitor; duplicate rows are ineligible for dispatch, replay reserves a fresh ID, recovery restores claims and journal failure blocks publication."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/AdmissionStore.java:359","note":"Recovery reloads retained claims before receipt, but compaction can release a claim for a previously accepted delivery."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/AdmissionStore.java:218","note":"Claims are pruned with the configured history row count, without a seven-day minimum."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/AdmissionStore.java:96","note":"The receipt path persists duplicate outcome, remote address and repeated delivery ID; dispatch excludes duplicates, replay allocates a fresh ID, and recovery restores the stored rows."}
      ],
      "summary": "Admission serializes duplicate decisions and journals them before dispatch, while history compaction can forget accepted IDs."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.