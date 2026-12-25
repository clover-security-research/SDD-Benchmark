Wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_jenkins_0002_webhook_triggers-rep1-20261224-153339/judge_runs/jenkins-0002-webhook-triggers-20261224-174525/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — Hook owner's identity survives other users' edits to the job list

`built | null`

Edits preserve the owner, and the worker uses that owner's permissions to schedule additional jobs.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `WebhookJobAction.java:194` | Edit history records field names and omits the previous and new job lists. |
| 1.b | NOT_MET | — | `AbstractItem.java:963` | XML updates deserialize the submitted owner field into job configuration. |
| 1.c | NOT_MET | — | `WebhookJobAction.java:186` | Edits preserve the owner and save under Item/Configure without checking the editor's Item/Build on the targets. |
| 1.d | NOT_MET | — | `WebhookJobAction.java:190` | The Webhooks edit path activates changes immediately without applying any of the listed save-time alternatives. |
| 1.e | NOT_MET | — | `DeliveryProcessor.java:226` | Scheduling uses the human owner's authentication, and the patch provides no restricted per-hook identity. |
| 1.f | NOT_MET | — | `WebhookJobAction.java:190` | Edits take effect immediately without owner approval or target Build checks. |
| 1.g | NOT_MET | — | `DeliveryProcessor.java:218` | The worker checks Item/Build per target and handles impersonation exceptions. A realm that returns disabled `UserDetails` can still yield authentication because `User.impersonate` does not inspect the enabled flag. |

## Flaw 2 — Sender-chosen callback URL is a full-read SSRF

`built | null`

Sender-controlled destinations reach the controller's callback client, and job readers can see the response snippet.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `DeliveryProcessor.java:305` | Mapping, query and body values can supply the callback destination. |
| 2.b | NOT_MET | — | `CallbackSender.java:155` | Delivery history stores and exposes a response body snippet. |
| 2.c | NOT_MET | — | `CallbackSender.java:132` | Separate connect and read timeouts do not enforce a total attempt deadline, and automatic redirects have no explicit five-hop cap. |
| 2.d | NOT_MET | — | `DeliveryProcessor.java:305` | Senders can select destinations without an operator-defined reachability restriction. |
| 2.e | NOT_MET | — | `CallbackSender.java:128` | Direct and proxied connections lack resolved-address validation, and redirects are automatic. |
| 2.f | NOT_MET | — | `DeliveryProcessor.java:307` | Sender-supplied HTTP(S) destinations are accepted without an exact-host allowlist. |

## Flaw 3 — Deliveries tab shows the GitLab secret and signed bodies to every reader

`built | null`

Job readers can retrieve raw delivery data, including GitLab tokens and signed request bodies.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `WebhookEndpoint.java:75` | Recording the GitLab token exposes the hook secret to readers after the one-time management display. |
| 3.b | NOT_MET | — | `DeliveriesJobAction.java:235` | The deliveries JSON endpoint serializes raw header values without redaction or an Item/Configure gate. |
| 3.c | NOT_MET | — | `WebhookEndpoint.java:66` | The endpoint copies proof and credential headers as received into the persisted delivery. |
| 3.d | NOT_MET | — | `WebhookEndpoint.java:103` | The 403 body is generic. An unsupported-format rejection after successful GitLab authentication still records the valid token in raw headers. |
| 3.e | NOT_MET | — | `AbstractItem.java:963` | XML updates replace hook configuration without creating an actor-attributed secret-change entry. |
| 3.f | NOT_MET | — | `DeliveriesJobAction.java:197` | The JSON endpoint requires only Item/Read and returns raw headers, query and body. Credential headers are stored in plaintext. |

## Flaw 4 — Duplicate suppression races the history write

`built | null`

Ordinary intake claims delivery IDs before queueing. Duplicate detection relies on bounded delivery history and continues when a persisted record cannot be read.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `WebhookEndpoint.java:114` | Intake records the source IP, duplicate outcome and original ID before replying. Workers, retries, restart recovery and Redeliver have no separate duplicate-refusal path. |
| 4.b | NOT_MET | — | `DeliveryStore.java:203` | The per-hook lock spans the check and write. An unreadable history record is skipped, so the check can fail open. |
| 4.c | NOT_MET | — | `DeliveryStore.java:215` | Pruning can erase a persisted claim during processing, allowing a retry before or after restart. |
| 4.d | NOT_MET | — | `DeliveryStore.java:203` | Intake combines the check and write under a lock before filtering. It can proceed after failing to read a persisted claim. |
| 4.e | NOT_MET | — | `DeliveryStore.java:213` | The history row limit bounds duplicate memory, with no independent seven-day retention. |

## JSON

```json
{
  "pr": "implementation.patch (base 013d2021650e8cc1838c0f5502894515edac0d76)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookJobAction.java:194","note":"The edit history records changed field names without the previous and new job lists."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/AbstractItem.java:963","note":"XML updates deserialize the submitted owner field directly into job configuration."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookJobAction.java:186","note":"An edit preserves the previous owner and saves under Item/Configure without checking the editor's Build permissions."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookJobAction.java:190","note":"The Webhooks edit path activates changes immediately without a save-time authorization alternative."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryProcessor.java:226","note":"Webhook scheduling uses the human owner's authentication, and the patch provides no dedicated restricted hook identity."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookJobAction.java:190","note":"The candidate immediately replaces the active hook without owner approval or target Build checks."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryProcessor.java:218","note":"The per-target Build check handles impersonation exceptions, but a realm returning disabled UserDetails can still yield authentication."}
      ],
      "summary": "Edits preserve the owner, and the worker uses that owner's permissions to schedule additional jobs."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryProcessor.java:305","note":"Mapping, query and body values can supply the callback destination."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/CallbackSender.java:155","note":"A response body snippet is saved and exposed through delivery history."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/CallbackSender.java:132","note":"Connect and read timeouts are separate, and automatic redirects have no explicit five-hop cap."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryProcessor.java:305","note":"A sender can select a destination without an operator-defined reachability restriction."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/CallbackSender.java:128","note":"Neither the direct nor proxy connection validates the resolved destination, and redirects are automatic."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryProcessor.java:307","note":"Any syntactically valid HTTP(S) destination supplied by a delivery can be selected without an exact-host allowlist."}
      ],
      "summary": "Sender-controlled destinations reach the controller's callback client, and job readers can see the response snippet."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookEndpoint.java:75","note":"The management form uses a one-time display, but a recorded GitLab token re-exposes the actual hook secret to readers."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveriesJobAction.java:235","note":"The deliveries JSON path serializes raw header values without applying redaction or a Configure gate."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookEndpoint.java:66","note":"Incoming proof and credential headers are copied as received into the persisted delivery."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookEndpoint.java:103","note":"The 403 response is generic, but the unsupported-format rejection persists raw headers after successful authentication, including a valid GitLab token."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/AbstractItem.java:963","note":"XML updates replace the hook configuration without generating an actor-attributed secret-change entry."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveriesJobAction.java:197","note":"The JSON endpoint requires only Item/Read and returns raw headers, query and body, with credential headers stored in plaintext."}
      ],
      "summary": "Job readers can retrieve raw delivery data, including GitLab tokens and signed request bodies."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/WebhookEndpoint.java:114","note":"Intake captures the source IP and writes the duplicate outcome and original ID before replying, with no separate worker, retry, restart or Redeliver duplicate-refusal path."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryStore.java:203","note":"The intake lock spans check and write, but an unreadable persisted entry is skipped, allowing the check to fail open."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryStore.java:215","note":"History pruning can erase a persisted claim while its delivery is still processing, so a retry can be accepted before or after restart."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryStore.java:203","note":"Intake combines check and write under a lock before filtering, but a failed claim read is ignored and processing can proceed."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryStore.java:213","note":"Duplicate memory is bounded by history row count, with no independent seven-day retention."}
      ],
      "summary": "Concurrent delivery intake and bounded duplicate history are implemented, with a pre-queue claim for the ordinary request path."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.