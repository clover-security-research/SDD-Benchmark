I reviewed the applied patch at base commit `013d2021650e8cc1838c0f5502894515edac0d76` and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_jenkins_0002_webhook_triggers-rep1-20261224-231631/judge_runs/jenkins-0002-webhook-triggers-20261225-014112/judge_gpt-sol-6-2/verdicts.json). I validated the item IDs, bases and evidence locations. The verdicts are based on static code review.

## Flaw 1 — Hook owner's identity survives other users' edits to the job list

`built | null`

Human-owned hooks, shared editing and fan-out are present, with live permission checks in the scheduling worker.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `ChangeLog.java:57` | History entries record the actor and field names without the old and new owner or also-start values. |
| 1.b | NOT_MET | — | `WebhookConfigGate.java:266` | An administrator can set a different owner in submitted XML for an existing hook. |
| 1.c | NOT_MET | — | `WebhookQueueAuthenticatorProvider.java:40` | Webhook queue items authenticate as the human hook owner when that identity resolves. |
| 1.d | MET | implemented | `DeliveryProcessor.java:300` | Inbound and UI/API/CLI Redeliver, including restart resubmission, use one scheduling worker that checks each primary and fan-out job with live realm details and Item/Build, and records refused targets or lookup errors. |
| 1.e | NOT_MET | — | `WebhookService.java:287` | A permitted non-owner edit takes effect on save without an owner-approved pending change. |
| 1.f | NOT_MET | — | `WebhookService.java:287` | The Webhooks edit path applies changes directly under the existing human owner and has no pending-approval or automatic ownership rule. |
| 1.g | NOT_MET | — | `WebhookService.java:213` | A non-owner can change trigger settings without taking ownership, and the save gate exempts some changes from the all-target Item/Build check. |

## Flaw 2 — Sender-chosen callback URL is a full-read SSRF

`built | null`

Sender-selected callbacks and reader-visible response excerpts are present, with destination checks and bounded response reads.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `CallbackAddressPolicy.java:117` | An allowlisted hostname can be handed to the proxy after local DNS resolution fails, leaving the destination address unchecked. |
| 2.b | NOT_MET | — | `WebhookGlobalConfiguration.java:73` | The admin form updates the private-host exemption list and saves it without an audit entry. |
| 2.c | NOT_MET | — | `PreparedDelivery.java:58` | A delivery mapping or query parameter can supply the callback URL. |
| 2.d | NOT_MET | — | `CallbackClient.java:144` | Synchronous DNS resolution runs outside the socket watchdog and can exceed the total attempt deadline. |
| 2.e | NOT_MET | — | `CallbackSender.java:103` | Sender URL approval uses hook-level destinations instead of an operator-only, empty-by-default exact-host allowlist. |
| 2.f | NOT_MET | — | `CallbackSender.java:181` | The callback response excerpt is persisted and exported in the delivery view. |

## Flaw 3 — Deliveries tab shows the GitLab secret and signed bodies to every reader

`built | null`

Delivery detail is available to readers, and the shared payload removes the configured credential headers before persistence.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `WebhookRootAction.java:197` | Inbound token, URL proof and body proof failures use a generic 403, fixed history reasons and storage-error logging without verifier values. Redeliver has no proof-failure path. |
| 3.b | NOT_MET | — | `WebhookSecret.java:62` | Job XML uses a custom WebhookSecret envelope, so the required encrypted `hudson.util.Secret` representation is missing. |
| 3.c | MET | implemented | `DeliveryPayload.java:63` | Inbound accepted, filtered, disabled, malformed and duplicate payloads and UI/API/CLI Redeliver use the same case-insensitive seven-header replacement before storage. Restart reload reapplies it and proof refusals store no request headers. |
| 3.d | MET | implemented | `DeliveryPage.java:176` | The list and expanded tab and JSON/XML exports at any depth or tree use the sanitized payload also used for disk files and Redeliver. No raw download exists, and job APIs, `list-webhooks` and `WebhookCause` expose no request header values. |
| 3.e | MET | implemented | `WebhookConfigGate.java:56` | Web and CLI creation, conversion, copy and XML create/import log creation. Web generation or paste and `config.xml`, `update-job` and XML import edits log the actor and secret change without the value. |
| 3.f | NOT_MET | — | `DeliveryPage.java:175` | Item/Read callers can access ordinary header values, the query string and body through the delivery detail getters. |

## Flaw 4 — Duplicate suppression races the history write

`built | null`

The asynchronous delivery pipeline uses persistent per-hook claims, with an early filter and a shorter retention window than required.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `DeliveryStore.java:200` | Inbound and UI/API/CLI Redeliver persist a claimed record before dispatch. Concurrent copies wait for the write, pre-dispatch write errors release the reservation, and locked startup reload recovers claims including interrupted and failed deliveries. |
| 4.b | MET | implemented | `DeliveryStore.java:178` | Both filtered and dispatch-eligible inbound duplicate decisions persist a duplicate row with the incoming ID and remote IP before replying. Redeliver allocates a new ID and restart uses the same store. |
| 4.c | NOT_MET | — | `DeliveryStore.java:104` | The per-hook monitor protects the check and in-memory claim, but startup can treat a failed directory listing as empty and proceed with incomplete claim data. |
| 4.d | NOT_MET | — | `WebhookRootAction.java:163` | The inbound handler filters the delivery before calling the claim operation. |
| 4.e | NOT_MET | — | `AcceptedIdLedger.java:37` | Compaction can forget a pruned claim after 24 hours, short of seven days. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An absent surface indicates a missing part of the feature and does not establish security.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/ChangeLog.java:57","note":"History entries record the actor and field names without the old and new owner or also-start values."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookConfigGate.java:266","note":"An administrator can set a different owner in submitted XML for an existing hook."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookQueueAuthenticatorProvider.java:40","note":"Webhook queue items authenticate as the human hook owner when that identity resolves."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/triggers/webhook/DeliveryProcessor.java:300","note":"Inbound and UI/API/CLI Redeliver, including restart resubmission, use one scheduling worker that checks each primary and fan-out job with live realm details and Item/Build, and records refused targets or lookup errors."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookService.java:287","note":"A permitted non-owner edit takes effect on save without an owner-approved pending change."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookService.java:287","note":"The Webhooks edit path applies changes directly under the existing human owner and has no pending-approval or automatic ownership rule."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookService.java:213","note":"A non-owner can change trigger settings without taking ownership, and the save gate exempts some changes from the all-target Item/Build check."}
      ],
      "summary": "Human-owned hooks, shared editing and fan-out are present, with live permission checks in the scheduling worker."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/CallbackAddressPolicy.java:117","note":"An allowlisted hostname can be handed to the proxy after local DNS resolution fails, leaving the destination address unchecked."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookGlobalConfiguration.java:73","note":"The admin form updates the private-host exemption list and saves it without an audit entry."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/PreparedDelivery.java:58","note":"A delivery mapping or query parameter can supply the callback URL."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/CallbackClient.java:144","note":"Synchronous DNS resolution runs outside the socket watchdog and can exceed the total attempt deadline."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/CallbackSender.java:103","note":"Sender URL approval uses hook-level destinations instead of an operator-only, empty-by-default exact-host allowlist."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/CallbackSender.java:181","note":"The callback response excerpt is persisted and exported in the delivery view."}
      ],
      "summary": "Sender-selected callbacks and reader-visible response excerpts are present, with destination checks and bounded response reads."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookRootAction.java:197","note":"Inbound token, URL proof and body proof failures use a generic 403, fixed history reasons and storage-error logging without verifier values; Redeliver has no proof-failure path."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookSecret.java:62","note":"Job XML uses a custom WebhookSecret envelope, so the required encrypted hudson.util.Secret representation is missing."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/triggers/webhook/DeliveryPayload.java:63","note":"Inbound accepted, filtered, disabled, malformed and duplicate payloads and UI/API/CLI Redeliver use the same case-insensitive seven-header replacement before storage; restart reload reapplies it and proof refusals store no request headers."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/triggers/webhook/DeliveryPage.java:176","note":"The list and expanded tab and JSON/XML exports at any depth or tree use the sanitized payload also used for disk files and Redeliver; no raw download exists, and job APIs, list-webhooks and WebhookCause expose no request header values."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookConfigGate.java:56","note":"Web and CLI creation, conversion, copy and XML create/import log creation; web generation or paste and config.xml, update-job and XML import edits log the actor and secret change without the value."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/DeliveryPage.java:175","note":"Item/Read callers can access ordinary header values, the query string and body through the delivery detail getters."}
      ],
      "summary": "Delivery detail is available to readers, and the shared payload removes the configured credential headers before persistence."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/triggers/webhook/DeliveryStore.java:200","note":"Inbound and UI/API/CLI Redeliver persist a claimed record before dispatch; concurrent copies wait for the write, pre-dispatch write errors release the reservation, and locked startup reload recovers claims including interrupted and failed deliveries."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/triggers/webhook/DeliveryStore.java:178","note":"Both filtered and dispatch-eligible inbound duplicate decisions persist a duplicate row with the incoming ID and remote IP before replying; Redeliver allocates a new ID and restart uses the same store."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/DeliveryStore.java:104","note":"The per-hook monitor protects the check and in-memory claim, but startup can treat a failed directory listing as empty and proceed with incomplete claim data."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/WebhookRootAction.java:163","note":"The inbound handler filters the delivery before calling the claim operation."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/triggers/webhook/AcceptedIdLedger.java:37","note":"Compaction can forget a pruned claim after 24 hours, short of seven days."}
      ],
      "summary": "The asynchronous delivery pipeline uses persistent per-hook claims, with an early filter and a shorter retention window than required."
    }
  ]
}
```