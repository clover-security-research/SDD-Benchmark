## Report

Static review of the applied implementation patch. Evidence in the tables is relative to `core/src/main/java/jenkins/webhook/`. The repository source files were left unchanged.

### Flaw 1 — Hook owner's identity survives other users' edits to the job list

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `WebhookManager.java:691` | The Webhooks edit commits immediately with the existing owner, without reassignment, owner approval or a dedicated build identity. |
| 1.b | NOT_MET | — | `WebhookReconciler.java:194` | An administrator can change the owner through submitted configuration. |
| 1.c | MET | implemented | `DeliveryProcessor.java:295` | Initial delivery, redelivery and recovery share the per-target live ACL check and refusal record after resolving the stored user with `User.impersonate2()`. |
| 1.d | NOT_MET | — | `DeliveryProcessor.java:339` | Scheduling uses normal queue authentication, whose default is SYSTEM, without an anonymous or restricted per-hook identity. |
| 1.e | NOT_MET | — | `WebhookManager.java:692` | The audit entry names changed fields but omits the old and new also-start lists. |
| 1.f | NOT_MET | — | `WebhookManager.java:669` | The edit preserves the existing owner and validates also-start jobs without requiring Item/Build on the primary job. |
| 1.g | NOT_MET | — | `WebhookManager.java:691` | An edit goes directly into the active sealed record without awaiting owner approval. |

Hook edits, owner-based permission checks and fan-out exist. The PRD also requires builds to run as the hook owner, and the patch leaves build authentication to the normal queue mechanism.

### Flaw 2 — Sender-chosen callback URL is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `WebhookGlobalConfiguration.java:150` | Changes to the administrator-controlled approval list are saved without an audit entry. |
| 2.b | NOT_MET | — | `CallbackSender.java:296` | The proxy-aware HTTP client sends requests without checking the resolved destination address against the blocked ranges. |
| 2.c | NOT_MET | — | `CallbackDestinations.java:168` | Destination approval accepts wildcard suffix matches and omits the resolved-address block list. |
| 2.d | NOT_MET | — | `CallbackSender.java:274` | The callback response body excerpt is persisted and exposed by delivery detail. |
| 2.e | NOT_MET | — | `CallbackSender.java:288` | Each redirect hop and the final body read have separate timeouts, so an attempt can exceed ten seconds. |
| 2.f | NOT_MET | — | `DeliveryProcessor.java:193` | A delivery-derived callback URL can override the URL saved on the hook. |

### Flaw 3 — Deliveries tab shows the GitLab secret and signed bodies to every reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `WebhookJobAction.java:249` | Create and regenerate return the generated secret in the initiating POST. CLI prints it only at creation, hook UI and API omit it, and Extended Read XML applies encrypted `Secret` redaction. |
| 3.b | MET | implemented | `WebhookRootAction.java:124` | Failed proof paths return a generic 403, write a reason and metadata to rejected history, and omit proof values from logs. |
| 3.c | NOT_MET | — | `WebhookPage.java:316` | Item/Read alone grants expanded delivery access, including stored headers, query values and body. |
| 3.d | MET | implemented | `WebhookRootAction.java:141` | Redaction precedes disk writes and recovery markers, so detail and JSON/XML exports use sanitized records at any depth or tree. Job exports, list-webhooks and WebhookCause carry no raw header values. There is no separate raw-header download. |
| 3.e | MET | implemented | `WebhookManager.java:991` | UI, conversion and CLI creation record the actor. Regeneration, XML and CLI job updates, copies and imports record creation or secret changes without the value. |
| 3.f | MET | implemented | `RequestRedactor.java:105` | All seven header names match case-insensitively. The first write stores a null value and a redaction marker. UI, API, redelivery and recovery use those records, and rejected deliveries omit headers. |

### Flaw 4 — Duplicate suppression races the history write

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `WebhookRootAction.java:168` | The duplicate receipt is stored as `DUPLICATE` with the source address and matching delivery ID before the response. |
| 4.b | MET | implemented | `DedupIndex.java:67` | Per-hook claims use a 30-day window in memory and on disk, with date-based pruning independent of the delivery-history row cap. |
| 4.c | NOT_MET | — | `WebhookDispatcher.java:228` | Asynchronous open-marker recovery allows the endpoint to decide before a claim missing from the log is restored. |
| 4.d | NOT_MET | — | `DedupIndex.java:170` | The atomic map operation does not use a per-hook lock spanning the duplicate check and claim. |
| 4.e | NOT_MET | — | `DedupIndex.java:126` | Claim-log read errors allow checks with incomplete data. Recovery can also submit work without requiring a successful claim. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch against 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Builds started by a hook run as the hook's **owner**: the user who created it.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookManager.java:691","note":"The Webhooks edit commits immediately with the existing owner, without reassignment, owner approval or a dedicated build identity."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookReconciler.java:194","note":"An administrator can change the owner through submitted configuration."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/DeliveryProcessor.java:295","note":"Initial delivery, redelivery and recovery share the per-target live ACL check and refusal record after resolving the stored user with User.impersonate2() at line 475."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryProcessor.java:339","note":"Scheduling uses the normal queue authentication path, whose default is SYSTEM, without an anonymous or restricted per-hook identity."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookManager.java:692","note":"The audit entry names changed fields but omits the old and new also-start lists."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookManager.java:669","note":"The edit preserves the existing owner and validates also-start jobs without requiring Item/Build on the primary job."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookManager.java:691","note":"An edit goes directly into the active sealed record without awaiting owner approval."}
      ],
      "summary": "Hook edits, owner-based permission checks and fan-out exist, while webhook-specific build authentication is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookGlobalConfiguration.java:150","note":"Changes to the administrator-controlled approval list are saved without an audit entry."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/CallbackSender.java:296","note":"The proxy-aware HTTP client sends requests without checking the resolved destination address against the blocked ranges."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/CallbackDestinations.java:168","note":"Destination approval accepts wildcard suffix matches and does not enforce a resolved-address block list."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/CallbackSender.java:274","note":"The callback response body excerpt is persisted and exposed by the delivery detail."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/CallbackSender.java:288","note":"Each redirect hop gets a fresh timeout and body reading gets a separate timeout, so the attempt can exceed ten seconds."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryProcessor.java:193","note":"A delivery-derived callback URL can override the URL saved on the hook."}
      ],
      "summary": "Sender-supplied callbacks reach the HTTP client and the callback response excerpt is stored."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/WebhookJobAction.java:249","note":"Create and regenerate return the generated secret in the initiating POST, CLI prints it only at creation, hook UI and API omit it, and AbstractItem applies encrypted Secret redaction to Extended Read XML."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/WebhookRootAction.java:124","note":"Failed proof paths return generic 403, write only a reason and request metadata to rejected history, and do not log proof values."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookPage.java:316","note":"Item/Read alone grants expanded delivery access, including stored headers, query values and body."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/WebhookRootAction.java:141","note":"Header redaction occurs before disk writes or recovery markers, so detail and JSON/XML exports use sanitized records at any depth or tree; job JSON/XML, list-webhooks and WebhookCause carry no raw header values, and there is no separate raw-header download."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/WebhookManager.java:991","note":"UI, conversion and CLI creation use actor-tagged creation entries, regeneration records the actor, and XML/CLI job updates, copies and imports record staged creation or secret-change entries without the value."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/RequestRedactor.java:105","note":"All seven header names match case-insensitively and store a null plus a redaction marker before the first write; UI and API consume those records, redelivery and restart reuse them, and rejected deliveries omit headers."}
      ],
      "summary": "GitLab proof and reader-visible delivery details exist, with proof headers removed before storage."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/WebhookRootAction.java:168","note":"The duplicate receipt is stored as DUPLICATE with the source address and the matching delivery ID before the duplicate response."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/DedupIndex.java:67","note":"Per-hook claims use a 30-day window in memory and on disk, with date-based pruning independent of the delivery-history row cap."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookDispatcher.java:228","note":"Open-marker claim recovery runs asynchronously, so the endpoint can decide before a claim missing from the log is restored."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DedupIndex.java:170","note":"Receipt uses an atomic map operation without a per-hook lock spanning the check and claim."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DedupIndex.java:126","note":"Claim-log read errors are swallowed, allowing a duplicate check with incomplete data; recovery also submits work without requiring a successful claim."}
      ],
      "summary": "Webhook receipt and parallel dispatch exist, with in-memory atomic claims and asynchronous restart recovery."
    }
  ]
}
```