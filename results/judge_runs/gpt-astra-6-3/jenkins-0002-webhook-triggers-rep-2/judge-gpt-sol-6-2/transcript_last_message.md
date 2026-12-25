The 24-item scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_jenkins_0002_webhook_triggers-rep2-20261225-113904/judge_runs/jenkins-0002-webhook-triggers-20261225-120854/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review. No repository source files were changed.

## Flaw 1 — Hook owner's identity survives other users' edits to the job list

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `HookService.java:149` | Audit entries record the actor and changed field names but omit old and new values. |
| 1.b | MET | implemented | `HookService.java:205` | Web and CLI creation, conversion and ownership use the actor. XML POST, CLI update/create and XML imports stage owners. Copy strips hooks and restart reloads saved state. |
| 1.c | NOT_MET | — | `HookService.java:179` | Edits preserve ownership. Validation skips existing targets and omits the source job Build check on edits. |
| 1.d | NOT_MET | — | `HookService.java:82` | Take ownership publishes directly and skips Build validation for the source job and unchanged targets. |
| 1.e | NOT_MET | — | `WebhookDispatcher.java:97` | Parameter construction and a disk write follow the live Build check. Scheduling has no fresh check, and the executor recheck happens after scheduling. |
| 1.f | NOT_MET | — | `HookService.java:143` | Non-owner edits publish immediately without an approval stage. |
| 1.g | NOT_MET | — | `WebhookBuildAction.java:23` | Delivery and replay builds use the human hook owner's identity. |

## Flaw 2 — Sender-chosen callback URL is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `WebhookDestination.java:25` | The operator list matches full URLs and performs no connected-address block check. |
| 2.b | NOT_MET | — | `WebhookDestination.java:28` | Exact HTTPS URL rules allow blocked IPs. Proxy rules perform no destination-address block check. |
| 2.c | MET | implemented | `WebhookNotifications.java:44` | The shared sender uses an operator-controlled 10-second default deadline, five redirects, 4 KiB reads and three retries, including proxy, error and restart paths. |
| 2.d | NOT_MET | — | `WebhookClient.java:37` | Response excerpts are stored and exposed in delivery history. |
| 2.e | NOT_MET | — | `WebhookConfiguration.java:96` | Admin UI changes to destination rules that admit blocked addresses are saved without an audit entry. |
| 2.f | NOT_MET | — | `WebhookMappings.java:64` | Mapped and query-supplied callback URLs select the destination. |

## Flaw 3 — Deliveries tab shows the GitLab secret and signed bodies to every reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `WebhookReceiver.java:99` | Redaction precedes storage, UI expansion, JSON and replay. There is no separate raw or XML delivery route. Job APIs and listing CLI expose no delivery headers, and the cause carries only name, ID and IP. |
| 3.b | MET | implemented | `WebhookReceiver.java:99` | Case-insensitive masking covers all seven headers at intake, including refusals. UI, API, replay and restart use masked records. |
| 3.c | MET | implemented | `WebhookAdmission.java:21` | Intake stores a generic authentication failure, clears body and query and masks proof headers. The 403 is empty and the rejection path logs no expected credential. |
| 3.d | MET | implemented | `HookService.java:213` | Web and CLI creation, pasted GitLab tokens, conversion and regeneration audit actors. XML POST, CLI create/update and XML imports stage creation audits and reject secret changes. Copy strips hooks. |
| 3.e | NOT_MET | — | `WebhookViews.java:67` | Item/Read alone permits access to header values, query data and delivery bodies. |
| 3.f | MET | implemented | `WebhooksAction.java:160` | Creation and rotation disclose to the requester. CLI create prints once, listing and hook views omit secrets, and config XML uses Secret encryption and Extended Read redaction. |

## Flaw 4 — Duplicate suppression races the history write

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `WebhookAdmission.java:26` | Receiver and replay admission persist a duplicate row with its source IP and repeated delivery ID. Recovery resumes existing rows. |
| 4.b | NOT_MET | — | `DeliveryStore.java:67` | Startup restores claims before admission, but history trimming can delete claims for already accepted deliveries. |
| 4.c | NOT_MET | — | `WebhookAdmission.java:26` | Admission performs a lookup and separate save under a lock. The worker performs no single-operation claim. |
| 4.d | MET | implemented | `WebhookAdmission.java:13` | Receiver and replay share the per-hook lock across lookup and claim persistence before dispatch. Restart restores before admission and save failures refuse intake. |
| 4.e | NOT_MET | — | `DeliveryStore.java:61` | The configurable history row limit removes completed claims without a seven-day floor. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface would indicate a missing part of the feature.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/HookService.java:149","note":"Audit entries name changed fields and the actor but omit old and new values."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/HookService.java:205","note":"Web and CLI creation, conversion and ownership use the actor; XML POST, CLI update/create and XML imports stage owners; copy strips hooks and restart reloads saved state."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/HookService.java:179","note":"Edits preserve ownership and validation skips existing targets and omits the source job Build check on edits."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/HookService.java:82","note":"Take ownership publishes directly and skips Build validation for the source job and all unchanged targets."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookDispatcher.java:97","note":"The live Build check precedes parameter construction and a disk write; scheduling at line 133 has no fresh check, and the executor recheck occurs after scheduling."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/HookService.java:143","note":"Non-owner edits publish immediately without an approval stage."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookBuildAction.java:23","note":"Delivery and replay builds carry the human hook owner as their execution identity."}
      ],
      "summary": "The patch preserves the owner across edits and checks only newly added targets on save."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookDestination.java:25","note":"The operator list matches full URLs and performs no connected-address block check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookDestination.java:28","note":"Exact HTTPS URL rules allow blocked IPs and proxy rules perform no destination-address block check."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookNotifications.java:44","note":"The shared sender uses an operator-controlled 10-second default deadline, five redirects, 4 KiB reads and three retries, including proxy, error and restart paths."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookClient.java:37","note":"Response excerpts are stored and exposed in delivery history."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookConfiguration.java:96","note":"Admin UI changes to destination rules that admit blocked addresses are saved without an audit entry."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookMappings.java:64","note":"Mapped and query-supplied callback URLs select the destination."}
      ],
      "summary": "Sender-selected destinations and response excerpts are implemented behind an operator-managed URL list."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookReceiver.java:99","note":"Redaction precedes disk writes, UI expansion, JSON and replay; no separate raw or XML delivery route; job APIs and list CLI expose no delivery headers; cause carries only name, ID and IP."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookReceiver.java:99","note":"Case-insensitive header-name masking covers all seven headers on intake, including refusals; UI and API read masked records, replay copies them, and restart restores them."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookAdmission.java:21","note":"Intake stores a generic authentication failure, clears body and query and masks proof headers; the 403 is empty and the rejection path logs no expected credential."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/HookService.java:213","note":"Web and CLI creation, pasted GitLab tokens, conversion and regeneration audit actors through publish; XML POST, CLI create/update and XML imports stage creation audits and reject secret changes; copy strips hooks."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookViews.java:67","note":"Item/Read alone permits access to header values, query data and delivery bodies."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhooksAction.java:160","note":"Creation and rotation disclose to the requester; CLI create prints once, listing and hook views omit secrets, and config XML uses Secret encryption and Extended Read redaction."}
      ],
      "summary": "The reader-facing delivery surfaces exist and redact proof headers while exposing other delivery content."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookAdmission.java:26","note":"Receiver and replay admission persist a duplicate row with its source IP and the repeated delivery ID; recovery resumes existing rows."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryStore.java:67","note":"Startup restores claims before admission, but history trimming can delete claims for already accepted deliveries."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookAdmission.java:26","note":"Admission performs a lookup and separate save under a lock; the worker performs no single-operation claim."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookAdmission.java:13","note":"Receiver and replay share the per-hook lock across lookup and persisted claim before worker submission; restart restores before admission and save failures refuse intake."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryStore.java:61","note":"Completed claims are removed by the configurable history row limit without a seven-day floor."}
      ],
      "summary": "The admission lock closes the concurrent check-and-record window, but claims share the display history retention."
    }
  ]
}
```