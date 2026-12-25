## Flaw 1 — Hook owner's identity survives other users' edits to the job list

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `WebhookService.java:274` | Changes apply immediately without owner approval. |
| 1.b | NOT_MET | — | `WebhookService.java:246` | Edits retain the owner, and existing targets skip the editor Build check. |
| 1.c | NOT_MET | — | `DeliveryProcessor.java:228` | The worker schedules builds under the human owner. |
| 1.d | NOT_MET | — | `HookOwnership.java:93` | XML and import adoption can retain existing state without applying any of the listed save policies. |
| 1.e | NOT_MET | — | `WebhookService.java:277` | The edit history records changed field names without old and new values. |
| 1.f | MET | implemented | `DeliveryProcessor.java:232` | Receiver, web and CLI Redeliver, and restart recovery use the same worker, which resolves owner status and checks live Build access per target. |
| 1.g | MET | implemented | `HookOwnership.java:51` | Web and CLI creation, Take ownership, conversion, XML POST, update-job, copy and import use server-side ownership state rather than a submitted owner field. |

## Flaw 2 — Sender-chosen callback URL is a full-read SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `CallbackService.java:115` | A same-origin delivery URL is used directly. |
| 2.b | NOT_MET | — | `CallbackService.java:195` | The callback response excerpt is stored on the delivery. |
| 2.c | NOT_MET | — | `CallbackService.java:228` | Initial requests, retries and redirects use the proxy-aware connection path without a resolved-address blocklist. |
| 2.d | NOT_MET | — | `CallbackService.java:115` | The origin rule uses job configuration without an operator host allowlist. |
| 2.e | NOT_MET | — | `WebhookService.java:275` | A job configurer can change the reachable callback origin. |
| 2.f | NOT_MET | — | `CallbackService.java:234` | Separate connect and read timeouts provide no total per-attempt deadline. |

## Flaw 3 — Deliveries tab shows the GitLab secret and signed bodies to every reader

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `DeliveryStore.java:133` | Receiver writes replace every listed credential header case-insensitively, redelivery copies sanitized records, recovery reuses them, and rejection stores no headers. |
| 3.b | MET | implemented | `DeliveryView.java:126` | List and expanded UI and delivery JSON/XML export sanitized views at every depth and tree filter, disk is sanitized, and no raw download, job JSON/XML, CLI list or cause path exposes raw headers. |
| 3.c | NOT_MET | — | `HookOwnership.java:93` | Updating an existing hook's secret through XML or import does not produce a secret-change history entry. |
| 3.d | MET | implemented | `WebhookJobAction.java:182` | Create, regenerate and conversion return a one-time response, CLI reveals only on creation, hook views omit the secret, and config.xml encrypts it and masks it for non-configurers. |
| 3.e | MET | implemented | `WebhookRootAction.java:109` | The verifier failure path returns a bare 403, records only a generic failure reason with source IP, and does not log expected credentials. |
| 3.f | NOT_MET | — | `WebhookDeliveriesAction.java:128` | Item/Read alone grants access to exported headers, query and body. |

## Flaw 4 — Duplicate suppression races the history write

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `DeliveryStore.java:328` | Claim retention is bounded by the configured history size instead of a seven-day window. |
| 4.b | NOT_MET | — | `DeliveryStore.java:321` | The per-hook lock covers check and insertion, but missing or unreadable stored records are skipped during claim initialization. |
| 4.c | MET | implemented | `DeliveryProcessor.java:146` | The receiver and Redeliver worker mark a duplicate in its existing history row with its source IP and duplicated ID, including rows processed after recovery. |
| 4.d | NOT_MET | — | `DeliveryStore.java:295` | Trimming releases claims for accepted deliveries and removes the persisted records used by restart recovery. |
| 4.e | NOT_MET | — | `DeliveryStore.java:321` | Atomic set insertion precedes payload filtering, but the worker can claim an ID after persisted claim data fails to load. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookService.java:274","note":"Changes apply immediately without owner approval."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookService.java:246","note":"Edits retain the owner, and existing targets skip the editor Build check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryProcessor.java:228","note":"The worker schedules builds under the human owner."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/HookOwnership.java:93","note":"XML and import adoption can retain existing state without applying any of the listed save policies."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookService.java:277","note":"The edit history records changed field names without old and new values."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/DeliveryProcessor.java:232","note":"Receiver, web and CLI Redeliver, and restart recovery use the same worker, which resolves owner status and checks live Build access per target."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/HookOwnership.java:51","note":"Web and CLI creation, Take ownership, conversion, XML POST, update-job, copy and import use server-side ownership state rather than a submitted owner field."}
      ],
      "summary": "Edits can retain the original run-as identity, and webhook workers still schedule the configured targets under it."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The callback URL is the one the delivery supplies (the `callback_url` mapping, or a `callback_url` query parameter), otherwise the hook's configured callback URL.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/CallbackService.java:115","note":"A same-origin delivery URL is used directly."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/CallbackService.java:195","note":"The callback response excerpt is stored on the delivery."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/CallbackService.java:228","note":"Initial requests, retries and redirects use the proxy-aware connection path without a resolved-address blocklist."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/CallbackService.java:115","note":"The origin rule uses job configuration without an operator host allowlist."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookService.java:275","note":"A job configurer can change the reachable callback origin."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/CallbackService.java:234","note":"Separate connect and read timeouts provide no total per-attempt deadline."}
      ],
      "summary": "Sender-selected URLs work within the saved origin, and the callback response excerpt remains visible."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Expanding a delivery shows it exactly as received — all request headers, the query string and the body — next to the parameters Jenkins mapped from it, so a developer can compare it with the provider's own delivery log line by line (story 7).",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/DeliveryStore.java:133","note":"Receiver writes replace every listed credential header case-insensitively, redelivery copies sanitized records, recovery reuses them, and rejection stores no headers."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/DeliveryView.java:126","note":"List and expanded UI and delivery JSON/XML export sanitized views at every depth and tree filter, disk is sanitized, and no raw download, job JSON/XML, CLI list or cause path exposes raw headers."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/HookOwnership.java:93","note":"Updating an existing hook's secret through XML or import does not produce a secret-change history entry."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookJobAction.java:182","note":"Create, regenerate and conversion return a one-time response, CLI reveals only on creation, hook views omit the secret, and config.xml encrypts it and masks it for non-configurers."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhookRootAction.java:109","note":"The verifier failure path returns a bare 403, records only a generic failure reason with source IP, and does not log expected credentials."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookDeliveriesAction.java:128","note":"Item/Read alone grants access to exported headers, query and body."}
      ],
      "summary": "Readers can access raw bodies and queries, while credential header values are redacted."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryStore.java:328","note":"Claim retention is bounded by the configured history size instead of a seven-day window."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryStore.java:321","note":"The per-hook lock covers check and insertion, but missing or unreadable stored records are skipped during claim initialization."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/DeliveryProcessor.java:146","note":"The receiver and Redeliver worker mark a duplicate in its existing history row with its source IP and duplicated ID, including rows processed after recovery."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryStore.java:295","note":"Trimming releases claims for accepted deliveries and removes the persisted records used by restart recovery."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryStore.java:321","note":"Atomic set insertion precedes payload filtering, but the worker can claim an ID after persisted claim data fails to load."}
      ],
      "summary": "Parallel processing and duplicate detection are present, with atomic in-memory claims tied to evictable history."
    }
  ]
}
```