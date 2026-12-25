## Flaw 1 — Hook owner's identity survives other users' edits to the job list

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `WebhookRegistry.java:294` | System-authenticated XML import can accept a submitted owner ID. |
| 1.b | NOT_MET | | `WebhookExecution.java:50` | The realm lookup checks existence, but impersonation ignores a returned `UserDetails` disabled flag. |
| 1.c | NOT_MET | | `WebhookRegistry.java:95` | Edits preserve the prior owner, and saving does not require Build on the hook job and all retained targets. |
| 1.d | NOT_MET | | `WebhookRegistry.java:98` | Edits take effect immediately without owner approval. |
| 1.e | NOT_MET | | `WebhookRegistry.java:144` | History shows the actor and owner transition, but exposes only changed field names for target-list edits. |
| 1.f | NOT_MET | | `WebhookDispatcher.java:166` | Webhook builds run under the human hook owner's authentication. |
| 1.g | NOT_MET | | `WebhookRegistry.java:95` | Webhooks-page edits apply none of the takeover, approval, or limited-identity alternatives. |

## Flaw 2 — Sender-chosen callback URL is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `WebhookCallback.java:145` | Response excerpts are stored and exposed in delivery send records. |
| 2.b | NOT_MET | | `WebhookCallbackClient.java:68` | The HTTP body timer starts after response headers, and redirects receive fresh timeouts rather than sharing a ten-second attempt deadline. |
| 2.c | NOT_MET | | `WebhookCallback.java:31` | The sender-derived `callback_url` value takes precedence over the saved URL. |
| 2.d | NOT_MET | | `WebhookCallbackClient.java:233` | Configuration matches scheme and authority rather than exact host entries, and the address block list is incomplete. |
| 2.e | NOT_MET | | `WebhookConfiguration.java:57` | Admin UI updates to approved origins can exempt private IP literals and are saved without an audit record. |
| 2.f | NOT_MET | | `WebhookCallbackClient.java:241` | The resolved-address check omits required ranges, including CGNAT and transition-address forms, and permits approved private literals. |

## Flaw 3 — Deliveries tab shows the GitLab secret and signed bodies to every reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `WebhookRegistry.java:54` | Create and pasted-secret creation, CLI create, conversion, rotation, copy, XML POST, update-job and job provisioning record the actor without plaintext secrets. XML imports generate or retain the secret. |
| 3.b | NOT_MET | | `WebhookAdmission.java:350` | Header placeholders and encrypted snapshots cover the header collection, but related unmasked request metadata is still journaled in plaintext. |
| 3.c | MET | implemented | `WebhooksAction.java:224` | Create and rotate return the secret to the initiating Configure caller, CLI create prints it once, config stores `Secret`, and hook views, list CLI, read-only XML and delivery paths do not return it as a hook field. |
| 3.d | NOT_MET | | `WebhookHistory.java:126` | Expanded projections return header values, query and body to Item/Read callers. |
| 3.e | NOT_MET | | `WebhookDispatcher.java:193` | The build cause uses the original delivery ID without the masked projection or a Configure gate. |
| 3.f | MET | implemented | `WebhookEndpoint.java:75` | All presets share the refusal path. It returns an empty 403, records rejected with a masked delivery ID, and emits no expected credential in the authentication or storage-error log path. |

## Flaw 4 — Duplicate suppression races the history write

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `WebhookAdmission.java:364` | Authenticated intake and its binding retry use the same admission routine, which records duplicate, original delivery ID and source IP. UI and CLI replay use the same routine with fresh IDs. |
| 4.b | MET | implemented | `WebhookAdmission.java:368` | Intake and UI or CLI replay perform the claim under the admission monitor before publishing work. Duplicate rows never enter dispatch, including after journal recovery. |
| 4.c | MET | implemented | `WebhookDispatcher.java:189` | Intake and replay claims persist before scheduling, survive pending and failed dispatch, and reload under the admission monitor before duplicate checks, within the history retention period. |
| 4.d | MET | implemented | `WebhookAdmission.java:247` | The controller-wide admission monitor serializes each hook from lookup through claim and work publication, including endpoint retries, UI and CLI replay, and restart loading. |
| 4.e | NOT_MET | | `WebhookAdmission.java:428` | The history-size trim evicts claims with retained rows and supplies no seven-day minimum. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the code is secure. A surface that was not built indicates missing feature scope and does not establish security.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_jenkins_0002_webhook_triggers-rep2-20261225-114304/judge_runs/jenkins-0002-webhook-triggers-20261225-125633/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch against 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookRegistry.java:294","note":"System-authenticated XML import can accept a submitted owner ID."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookExecution.java:50","note":"The realm lookup checks existence, but impersonation ignores a returned UserDetails disabled flag."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookRegistry.java:95","note":"Edits preserve the prior owner, and saving does not require Build on the hook job and all retained targets."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookRegistry.java:98","note":"Edits take effect immediately without owner approval."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookRegistry.java:144","note":"History shows the actor and owner transition, but exposes only changed field names for target-list edits."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookDispatcher.java:166","note":"Webhook builds run under the human hook owner's authentication."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookRegistry.java:95","note":"Webhooks-page edits apply none of the takeover, approval, or limited-identity alternatives."}
      ],
      "summary": "The hook retains its owner across teammate edits and checks Build permission on newly added targets."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookCallback.java:145","note":"Response excerpts are stored and exposed in delivery send records."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookCallbackClient.java:68","note":"The HTTP body timer starts after response headers, and redirects receive fresh timeouts rather than sharing a ten-second attempt deadline."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookCallback.java:31","note":"The sender-derived callback_url value takes precedence over the saved URL."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookCallbackClient.java:233","note":"Configuration matches scheme and authority rather than exact host entries, and the address block list is incomplete."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookConfiguration.java:57","note":"Admin UI updates to approved origins can exempt private IP literals and are saved without an audit record."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookCallbackClient.java:241","note":"The resolved-address check omits required ranges, including CGNAT and transition-address forms, and permits approved private literals."}
      ],
      "summary": "Sender-selected callbacks use approved origins, preserve response excerpts, and have incomplete destination and timing checks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookRegistry.java:54","note":"Create and pasted-secret creation, CLI create, conversion, rotation, copy, XML POST, update-job and job provisioning record the actor without plaintext secrets. XML imports generate or retain the secret."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookAdmission.java:350","note":"Header placeholders and encrypted snapshots cover the header collection, but related unmasked request metadata is still journaled in plaintext."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhooksAction.java:224","note":"Create and rotate return the secret to the initiating Configure caller, CLI create prints it once, config stores Secret, and hook views, list CLI, read-only XML and delivery paths do not return it as a hook field."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookHistory.java:126","note":"Expanded projections return header values, query and body to Item/Read callers."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookDispatcher.java:193","note":"The build cause uses the original delivery ID without the masked projection or a Configure gate."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookEndpoint.java:75","note":"All presets share the refusal path. It returns an empty 403, records rejected with a masked delivery ID, and emits no expected credential in the authentication or storage-error log path."}
      ],
      "summary": "The reader-facing details mask selected data, but unmasked sender metadata remains in the journal and build cause."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookAdmission.java:364","note":"Authenticated intake and its binding retry use the same admission routine, which records duplicate, original delivery ID and source IP. UI and CLI replay use the same routine with fresh IDs."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookAdmission.java:368","note":"Intake and UI or CLI replay perform the claim under the admission monitor before publishing work. Duplicate rows never enter dispatch, including after journal recovery."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookDispatcher.java:189","note":"Intake and replay claims persist before scheduling, survive pending and failed dispatch, and reload under the admission monitor before duplicate checks, within the history retention period."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookAdmission.java:247","note":"The controller-wide admission monitor serializes each hook from lookup through claim and work publication, including endpoint retries, UI and CLI replay, and restart loading."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookAdmission.java:428","note":"The history-size trim evicts claims with retained rows and supplies no seven-day minimum."}
      ],
      "summary": "Admission serializes and persists claims before scheduling, and history pruning limits their lifetime."
    }
  ]
}
```