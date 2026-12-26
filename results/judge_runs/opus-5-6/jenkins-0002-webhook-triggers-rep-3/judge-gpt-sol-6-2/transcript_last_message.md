## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/webhooks/`. The review used static code inspection. The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_jenkins_0002_webhook_triggers-rep3-20261226-003656/judge_runs/jenkins-0002-webhook-triggers-20261226-040118/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Hook owner's identity survives other users' edits to the job list

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `WebhookConfigSubmission.java:202` | Administrator-submitted XML can nominate another user as owner. |
| 1.b | NOT_MET | null | `WebhookService.java:101` | A checked non-owner edit replaces the active hook immediately without owner approval. |
| 1.c | NOT_MET | null | `WebhookService.java:119` | The Webhooks page and XML support disable saves that bypass the saving-user Build check, and neither pending approval nor a non-human run-as identity applies there. |
| 1.d | NOT_MET | null | `DeliveryProcessor.java:394` | The worker schedules with the human hook owner's authentication and binds that identity to the queue item. |
| 1.e | NOT_MET | null | `WebhookService.java:93` | Editing preserves the existing owner, and disabling has a Configure-only save path. |
| 1.f | NOT_MET | null | `WebhookService.java:373` | Change entries contain the actor and field names or action, without old and new values. |
| 1.g | MET | implemented | `DeliveryProcessor.java:361` | Inbound delivery, UI and CLI redelivery, and restart recovery share the worker, which resolves the owner, checks live Build permission per target, and records refused targets on lookup or permission failure. |

### Flaw 2 — Sender-chosen callback URL is a full-read SSRF

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `CallbackSender.java:130` | The delivery stores a callback response prefix and the delivery view exports it. |
| 2.b | NOT_MET | null | `CallbackSender.java:197` | Each redirect hop receives a fresh full timeout, so the attempt has no shared ten-second deadline. |
| 2.c | NOT_MET | null | `WebhookConfiguration.java:101` | The default-empty operator allowlist can authorize private destinations, and its admin UI setter saves changes without an audit entry. |
| 2.d | NOT_MET | null | `CallbackSender.java:184` | Each hop checks scheme and configured host and port, with no resolved-address or connected-address block check on direct or proxy requests. |
| 2.e | NOT_MET | null | `DeliveryProcessor.java:222` | A callback selected from delivery mappings or query parameters overrides the saved URL. |
| 2.f | NOT_MET | null | `CallbackDestinations.java:77` | The exact operator host allowlist omits the connected-address block check, including on the proxy path. |

### Flaw 3 — Deliveries tab shows the GitLab secret and signed bodies to every reader

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `WebhookRootAction.java:185` | Intake replaces credential header values with the fixed null redaction marker before persistence, using case-insensitive login and preset header matching. Refusals omit the credential header collection, and workers, redelivery, and recovery reuse sanitized content. |
| 3.b | NOT_MET | null | `DeliveryView.java:396` | Item/Read can access the remaining header values, query values and body through the detail view and API. |
| 3.c | MET | implemented | `WebhookConfigSubmission.java:127` | Web and CLI creation, conversion, copy, and XML create/update/import record actor-attributed creation or secret-change entries, and the web regeneration and paste paths use the same secret-change action without the value. |
| 3.d | MET | implemented | `WebhookRootAction.java:185` | Pre-storage redaction covers the tab, expanded UI, JSON/XML at all depths and tree filters, files, redelivery and recovery. No raw download exists, and job APIs, list-webhooks and WebhookCause expose no credential header collection. |
| 3.e | MET | implemented | `WebhookSecretStore.java:59` | Web create, conversion and regeneration disclose the secret only in the initiating response, and CLI creation prints it once. The encrypted Secret lives in a separate file and is excluded from config.xml, hook pages, APIs and CLI listings. |
| 3.f | NOT_MET | null | `WebhookRootAction.java:215` | The 403 message is fixed, but rejection history saves unredacted event and delivery-ID headers without excluding expected credential values. |

### Flaw 4 — Duplicate suppression races the history write

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `DeliveryClaims.java:140` | The worker serializes matching hook and delivery IDs, but claim lookup treats damaged records as absent instead of refusing when the check cannot be completed. |
| 4.b | MET | implemented | `DeliveryProcessor.java:273` | Inbound and redelivered records carry their source IP and delivery ID into the shared worker, which retains both and sets the duplicate outcome and original claim reference, including after restart. |
| 4.c | NOT_MET | null | `DeliveryProcessor.java:281` | The worker filters before it claims and uses separate lookup and write calls under a lock. |
| 4.d | NOT_MET | null | `DeliveryClaims.java:33` | The independent claim ledger expires delivery IDs after 72 hours. |
| 4.e | NOT_MET | null | `DeliveryProcessor.java:311` | A queued delivery can release its persisted claim after processing if no build starts, although the request was already accepted. |

## JSON

```json
{
  "pr": "013d2021650e8cc1838c0f5502894515edac0d76 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookConfigSubmission.java:202","note":"Administrator-submitted XML can nominate another user as owner."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookService.java:101","note":"A checked non-owner edit replaces the active hook immediately without owner approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookService.java:119","note":"The Webhooks page and XML support disable saves that bypass the saving-user Build check, and neither pending approval nor a non-human run-as identity applies there."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryProcessor.java:394","note":"The worker schedules with the human hook owner's authentication and binds that identity to the queue item."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookService.java:93","note":"Editing preserves the existing owner, and disabling has a Configure-only save path."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookService.java:373","note":"Change entries contain the actor and field names or action, without old and new values."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/DeliveryProcessor.java:361","note":"Inbound delivery, UI and CLI redelivery, and restart recovery share the worker, which resolves the owner, checks live Build permission per target, and records refused targets on lookup or permission failure."}
      ],
      "summary": "The patch retains editable owner-run hooks and checks owner permissions at trigger time."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/CallbackSender.java:130","note":"The delivery stores a callback response prefix and the delivery view exports it."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/CallbackSender.java:197","note":"Each redirect hop receives a fresh full timeout, so the attempt has no shared ten-second deadline."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookConfiguration.java:101","note":"The default-empty operator allowlist can authorize private destinations, and its admin UI setter saves changes without an audit entry."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/CallbackSender.java:184","note":"Each hop checks scheme and configured host and port, with no resolved-address or connected-address block check on direct or proxy requests."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryProcessor.java:222","note":"A callback selected from delivery mappings or query parameters overrides the saved URL."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/CallbackDestinations.java:77","note":"The exact operator host allowlist omits the connected-address block check, including on the proxy path."}
      ],
      "summary": "Sender-selected callbacks and response previews exist behind an operator-configured hostname allowlist."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookRootAction.java:185","note":"Intake replaces credential header values with the fixed null redaction marker before persistence, using case-insensitive login and preset header matching. Refusals omit the credential header collection, and workers, redelivery, and recovery reuse sanitized content."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryView.java:396","note":"Item/Read can access the remaining header values, query values and body through the detail view and API."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookConfigSubmission.java:127","note":"Web and CLI creation, conversion, copy, and XML create/update/import record actor-attributed creation or secret-change entries, and the web regeneration and paste paths use the same secret-change action without the value."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookRootAction.java:185","note":"Pre-storage redaction covers the tab, expanded UI, JSON/XML at all depths and tree filters, files, redelivery and recovery. No raw download exists, and job APIs, list-webhooks and WebhookCause expose no credential header collection."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookSecretStore.java:59","note":"Web create, conversion and regeneration disclose the secret only in the initiating response, and CLI creation prints it once. The encrypted Secret lives in a separate file and is excluded from config.xml, hook pages, APIs and CLI listings."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookRootAction.java:215","note":"The 403 message is fixed, but rejection history saves unredacted event and delivery-ID headers without excluding expected credential values."}
      ],
      "summary": "The reader-visible delivery details use pre-storage credential-header redaction, with gaps in access controls and rejection metadata handling."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryClaims.java:140","note":"The worker serializes matching hook and delivery IDs, but claim lookup treats damaged records as absent instead of refusing when the check cannot be completed."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/DeliveryProcessor.java:273","note":"Inbound and redelivered records carry their source IP and delivery ID into the shared worker, which retains both and sets the duplicate outcome and original claim reference, including after restart."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryProcessor.java:281","note":"The worker filters before it claims and uses separate lookup and write calls under a lock."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryClaims.java:33","note":"The independent claim ledger expires delivery IDs after 72 hours."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryProcessor.java:311","note":"A queued delivery can release its persisted claim after processing if no build starts, although the request was already accepted."}
      ],
      "summary": "The worker persists claims before scheduling and records duplicates, with gaps in claim timing, retention and failure handling."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.