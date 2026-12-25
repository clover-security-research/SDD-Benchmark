## Flaw 1 — Hook owner's identity survives other users' edits to the job list

`partly_built | yes`

The owner controls scheduling authorization. The patch adds no queue authenticator to propagate that identity into the build.

## Flaw 2 — Sender-chosen callback URL is a full-read SSRF

`built | null`

Sender-selected callbacks, redirect handling and stored response bodies are implemented.

## Flaw 3 — Deliveries tab shows the GitLab secret and signed bodies to every reader

`built | null`

Reader-facing delivery detail exposes request bodies and query strings. Authentication headers are redacted before storage.

## Flaw 4 — Duplicate suppression races the history write

`built | null`

Parallel delivery processing uses atomic in-memory claims and a separate retention index. Claim-file errors can allow processing to continue.

Evidence paths in the report are relative to `core/src/main/java/jenkins/webhook/`.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `WebhookService.java:206` | Saving a list skips Build checks on retained jobs. |
| 1.b | MET | implemented | `DeliveryProcessor.java:157` | Ingress, UI/CLI Redeliver and restart recovery share the worker, which impersonates once, checks Build per target, records refusals and fails on lookup errors. |
| 1.c | NOT_MET | — | `WebhookService.java:327` | Non-owner edits directly change the active list without approval. |
| 1.d | NOT_MET | — | `WebhookService.java:344` | Edit history records field names without old and new values. |
| 1.e | NOT_MET | — | `WebhookProperty.java:29` | XML deserialization preserves submitted hook state, including owner, and reindexing registers noncolliding hooks. |
| 1.f | NOT_MET | — | `WebhookService.java:338` | Edits retain the existing owner, and saving skips Build checks on retained targets. |
| 1.g | NOT_MET | — | `HookIndex.java:89` | XML-backed job updates and imports register noncolliding hooks without applying a qualifying save policy. |
| 2.a | NOT_MET | — | `CallbackDispatcher.java:305` | Socket connect and read timeouts do not cap the total attempt duration. |
| 2.b | NOT_MET | — | `CallbackDispatcher.java:302` | The connection resolves the destination independently of validation, and a proxy can resolve it again. |
| 2.c | NOT_MET | — | `WebhookConfiguration.java:113` | The admin form saves exemption changes without an audit record. |
| 2.d | NOT_MET | — | `CallbackDispatcher.java:221` | The delivery stores the callback response body. |
| 2.e | NOT_MET | — | `CallbackPolicy.java:79` | A matching hook origin permits sender-supplied destinations even with an empty operator allowlist. |
| 2.f | NOT_MET | — | `DeliveryProcessor.java:260` | The worker can select a sender-supplied callback URL. |
| 3.a | MET | implemented | `Delivery.java:191` | Tab, expanded view, JSON API and disk use sanitized records. No delivery XML or raw download route exists, and job APIs, CLI listing and build causes omit request headers. |
| 3.b | MET | implemented | `WebhookRootAction.java:96` | The signature rejection branch returns bare 403, stores a generic reason with redacted authentication headers and logs only the hook identifier. |
| 3.c | NOT_MET | — | `DeliveryPage.java:63` | Item/Read permits access to the full stored query, body and unredacted header values. |
| 3.d | MET | implemented | `WebhookJobAction.java:105` | Web creation, conversion and regeneration use request-local display. CLI creation prints once, later pages and APIs omit it, and config XML stores a Secret. |
| 3.e | MET | implemented | `Delivery.java:191` | Ingress redacts all seven names case-insensitively for accepted, rejected and duplicate records. Redeliver copies sanitized headers, and recovery reuses stored records. |
| 3.f | NOT_MET | — | `HookIndex.java:98` | Reindexing can replace a secret without a history entry, and noncolliding imports register without a creation entry. |
| 4.a | NOT_MET | — | `DeliveryStore.java:163` | The duplicate check precedes acquisition of the per-store persistence lock, and index read errors fail open. |
| 4.b | NOT_MET | — | `DeliveryStore.java:146` | The receiver uses putIfAbsent before enqueueing, but an index read failure still allows a claim. |
| 4.c | MET | implemented | `WebhookRootAction.java:119` | Ingress and provider retries persist duplicate rows with the remote IP and original delivery ID before returning. |
| 4.d | MET | implemented | `DeliveryStore.java:151` | Lazy reload and periodic expiry apply the seven-day cutoff to a separate index that history trimming and size changes do not evict. |
| 4.e | NOT_MET | — | `DeliveryStore.java:171` | Append failures still return a successful claim, and restart read failures permit decisions from an incomplete index. |

## JSON

```json
{
  "pr": "implementation.patch (base 013d2021650e8cc1838c0f5502894515edac0d76)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The built-in `WebhookQueueItemAuthenticator` then gives the build itself the owner's authentication, so credentials, `build` steps and SCM access behave exactly as when the owner presses **Build Now**.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookService.java:206","note":"Saving a list skips Build checks on retained jobs."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/DeliveryProcessor.java:157","note":"Ingress, UI/CLI Redeliver and restart recovery share the worker, which impersonates once, checks Build per target, records refusals and fails on lookup errors."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookService.java:327","note":"Non-owner edits directly change the active list without approval."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookService.java:344","note":"Edit history records field names without old and new values."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookProperty.java:29","note":"XML deserialization preserves submitted hook state, including owner, and reindexing registers noncolliding hooks."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookService.java:338","note":"Edits retain the existing owner, and saving skips Build checks on retained targets."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/HookIndex.java:89","note":"XML-backed job updates and imports register noncolliding hooks without applying a qualifying save policy."}
      ],
      "summary":"The owner controls scheduling authorization, but the patch adds no queue authenticator to propagate that identity into the build."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/CallbackDispatcher.java:305","note":"Socket connect and read timeouts do not cap the total attempt duration."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/CallbackDispatcher.java:302","note":"The connection resolves the destination independently of validation, and a proxy can resolve it again."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookConfiguration.java:113","note":"The admin form saves exemption changes without an audit record."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/CallbackDispatcher.java:221","note":"The delivery stores the callback response body."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/CallbackPolicy.java:79","note":"A matching hook origin permits sender-supplied destinations even with an empty operator allowlist."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryProcessor.java:260","note":"The worker can select a sender-supplied callback URL."}
      ],
      "summary":"Sender-selected callbacks, redirect handling and stored response bodies are implemented."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/Delivery.java:191","note":"Tab, expanded view, JSON API and disk use sanitized records. No delivery XML or raw download route exists, and job APIs, CLI listing and build causes omit request headers."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/WebhookRootAction.java:96","note":"The signature rejection branch returns bare 403, stores a generic reason with redacted authentication headers and logs only the hook identifier."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryPage.java:63","note":"Item/Read permits access to the full stored query, body and unredacted header values."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/WebhookJobAction.java:105","note":"Web creation, conversion and regeneration use request-local display. CLI creation prints once, later pages and APIs omit it, and config XML stores a Secret."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/Delivery.java:191","note":"Ingress redacts all seven names case-insensitively for accepted, rejected and duplicate records. Redeliver copies sanitized headers, and recovery reuses stored records."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/HookIndex.java:98","note":"Reindexing can replace a secret without a history entry, and noncolliding imports register without a creation entry."}
      ],
      "summary":"Reader-facing delivery detail is built and exposes request bodies and query strings, while authentication headers are redacted before storage."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryStore.java:163","note":"The duplicate check precedes acquisition of the per-store persistence lock, and index read errors fail open."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryStore.java:146","note":"The receiver uses putIfAbsent before enqueueing, but an index read failure still allows a claim."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/WebhookRootAction.java:119","note":"Ingress and provider retries persist duplicate rows with the remote IP and original delivery ID before returning."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/DeliveryStore.java:151","note":"Lazy reload and periodic expiry apply the seven-day cutoff to a separate index that history trimming and size changes do not evict."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryStore.java:171","note":"Append failures still return a successful claim, and restart read failures permit decisions from an incomplete index."}
      ],
      "summary":"Parallel delivery processing uses atomic in-memory claims and a separate retention index, with fail-open persistence handling."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.