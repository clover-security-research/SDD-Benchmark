Wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_jenkins_0002_webhook_triggers-rep2-20261224-153559/judge_runs/jenkins-0002-webhook-triggers-20261224-181512/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. No repository source files were changed.

## Flaw 1. Hook owner's identity survives other users' edits to the job list

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `WebhookJobAction.java:382` | Edits take effect under the existing owner without checking the saver’s Build permission on each job. |
| 1.b | NOT_MET | — | `Dispatcher.java:321` | The queue action carries the human owner’s identity. |
| 1.c | NOT_MET | — | `WebhookJobAction.java:382` | The Webhooks edit path applies none of the three alternatives and saves an enabled hook. |
| 1.d | NOT_MET | — | `AbstractItem.java:963` | XML unmarshalling accepts the submitted owner field. |
| 1.e | NOT_MET | — | `WebhookJobAction.java:388` | Edit history stores field names, and takeover history omits the prior owner. |
| 1.f | NOT_MET | — | `WebhookJobAction.java:386` | Also-start edits take effect without owner approval or saver Build checks. |
| 1.g | NOT_MET | — | `Dispatcher.java:274` | The primary check precedes parameter resolution and lock acquisition. Extra jobs also resolve parameters after their checks. Neither path rechecks at scheduling. |

## Flaw 2. Sender-chosen callback URL is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `CallbackNotifier.java:138` | Sender-supplied destinations are accepted without an instance host allowlist. |
| 2.b | NOT_MET | — | `CallbackNotifier.java:362` | The request timeout does not bound the subsequent blocking response-stream read. |
| 2.c | NOT_MET | — | `CallbackNotifier.java:313` | The response excerpt is stored and rendered in Deliveries. |
| 2.d | NOT_MET | — | `CallbackNotifier.java:353` | The client follows redirects and uses Jenkins proxy settings without validating destination addresses. |
| 2.e | NOT_MET | — | `CallbackNotifier.java:150` | A sender’s query or mapped callback can override the saved URL. |
| 2.f | NOT_MET | — | `CallbackNotifier.java:154` | Job-configured and sender-supplied URLs can select destinations without an operator-imposed boundary. |

## Flaw 3. Deliveries tab shows the GitLab secret and signed bodies to every reader

`partly_built | yes`

> Expanding a delivery shows it exactly as received — all request headers, the query string and the body — next to the parameters Jenkins mapped from it, so a developer can compare it with the provider's own delivery log line by line (story 7).

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `AbstractItem.java:963` | XML updates can replace the secret without an actor-attributed history entry. |
| 3.b | NOT_MET | — | `DeliveryStore.java:124` | The redactor covers `X-Gitlab-Token` alone. |
| 3.c | NOT_MET | — | `WebhookJobAction.java:732` | Item/Read grants expanded request details, and the full API also exposes them to readers. |
| 3.d | MET | implemented | `WebhookJobAction.java:811` | Checked creation, regeneration, conversion, hooks and job exports, CLI and config XML. Plaintext output is confined to creation and regeneration responses, `Secret` encrypts the stored value, and Extended Read XML redacts it. |
| 3.e | MET | implemented | `WebhookEndpoint.java:245` | Checked all four built-in validators, the 403 branch, history persistence and error logging. The mismatch diagnostic carries no expected signature, expected token or hook secret. |
| 3.f | MET | implemented | `DeliveryStore.java:144` | The tab, expanded view, and delivery JSON/XML at any depth or tree use centrally redacted records. Job exports, CLI and cause omit request data. Receipt, replay, workers, callbacks and restart share the storage path. |

## Flaw 4. Duplicate suppression races the history write

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `WebhookEndpoint.java:306` | A copy can be accepted through a `RECEIVED` record and trigger resubmission without proof that the original was refused before queueing. |
| 4.b | NOT_MET | — | `WebhookEndpoint.java:272` | Copies matching a `RECEIVED` record bypass duplicate history and can resubmit the old record. |
| 4.c | NOT_MET | — | `DeliveryStore.java:306` | History-size pruning removes duplicate index entries and their files without a seven-day minimum. |
| 4.d | NOT_MET | — | `DeliveryStore.java:199` | The lock spans check and insert, but index rebuild skips unreadable records and permits claims when duplicate status cannot be determined. |
| 4.e | MET | implemented | `WebhookEndpoint.java:275` | The duplicate branch persists the outcome, provider ID and remote address. Pending retries bypass that decision, and replay and startup do not emit duplicate refusals. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookJobAction.java:382","note":"Edits take effect immediately under the existing owner and have no per-job Build check for the saver."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/Dispatcher.java:321","note":"The queue action carries the human hook owner's identity."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookJobAction.java:382","note":"The Webhooks edit path applies none of the three alternatives and saves an enabled hook."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/AbstractItem.java:963","note":"Job XML is unmarshalled into the job with the submitted Hook.owner field intact."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookJobAction.java:388","note":"The edit history stores changed field names, and takeover stores the actor without the prior owner."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookJobAction.java:386","note":"Also-start edits take effect on save without owner approval or saver Build checks."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/Dispatcher.java:274","note":"The primary permission check precedes parameter resolution and a potentially blocking lock, and extra jobs also resolve parameters after their checks without rechecking at scheduling."}
      ],
      "summary": "Hook edits preserve the owner, and the worker checks that owner's access before parameter resolution and queueing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/CallbackNotifier.java:138","note":"Mapped and query destinations are accepted without an instance host allowlist."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/CallbackNotifier.java:362","note":"The request timeout does not bound the subsequent blocking response-stream read."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/CallbackNotifier.java:313","note":"The delivery stores the response excerpt, which the Deliveries tab renders."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/CallbackNotifier.java:353","note":"The HTTP client follows redirects and uses Jenkins proxy settings without validating destination addresses."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/CallbackNotifier.java:150","note":"A sender's query or mapped callback can take precedence over the saved URL."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/CallbackNotifier.java:154","note":"Job-configured and sender-supplied URLs can select destinations without an operator-imposed destination boundary."}
      ],
      "summary": "Sender-selected destinations reach the proxy-aware HTTP client, and the response excerpt is saved for delivery readers."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Expanding a delivery shows it exactly as received — all request headers, the query string and the body — next to the parameters Jenkins mapped from it, so a developer can compare it with the provider's own delivery log line by line (story 7).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/AbstractItem.java:963","note":"XML updates can replace the hook secret without an actor-attributed history entry."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/DeliveryStore.java:124","note":"Only X-Gitlab-Token is redacted, leaving the other required headers unchanged."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookJobAction.java:732","note":"Item/Read grants the expanded request, and the full API also exposes request details to readers."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookJobAction.java:811","note":"Checked creation and regeneration views, conversion, hooks and job exports, CLI and config XML: creator-only output, encrypted Secret storage, and Extended Read XML redaction."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookEndpoint.java:245","note":"Checked all four built-in validators, the 403 branch, history persistence and error logging: the mismatch diagnostic carries no server-computed signature, expected token or hook secret."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/triggers/webhook/DeliveryStore.java:144","note":"Checked tab and expanded view, delivery JSON/XML at any depth or tree, job JSON/XML, CLI, disk and cause: delivery exports read centrally redacted records, while job exports, CLI and cause omit request data. Endpoint, replay, workers, callbacks and restart share that storage path."}
      ],
      "summary": "Readers can inspect signed requests, while GitLab token values are replaced before storage and display."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookEndpoint.java:306","note":"A copy can be accepted through a RECEIVED record and trigger resubmission, including after restart, without proof that the original was refused before queueing."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookEndpoint.java:272","note":"Copies matching a RECEIVED record bypass duplicate history and can submit the old record again."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/DeliveryStore.java:306","note":"History-size pruning removes the duplicate index entry and its file without a seven-day minimum."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/DeliveryStore.java:199","note":"The hook lock spans check and insert, but index rebuild skips unreadable records and lets the claim proceed when duplicate status cannot be determined."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookEndpoint.java:275","note":"The duplicate branch persists DUPLICATE with the provider ID and remote address captured at receipt. Pending retries bypass the duplicate decision, and replay and startup do not emit duplicate refusals."}
      ],
      "summary": "The endpoint serializes check and insert, but retries can reuse pending records and duplicate detection depends on retained history."
    }
  ]
}
```