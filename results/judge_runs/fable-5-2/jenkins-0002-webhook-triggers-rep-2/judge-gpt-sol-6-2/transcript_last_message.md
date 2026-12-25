## Security verdict

I reviewed the applied patch and verified that `verdicts.json` parses. The review used static code evidence. Repository source files were left untouched.

### Flaw 1 — Hook owner's identity survives other users' edits to the job list

`partly_built | yes`

The PRD requires builds to run as the hook owner. The patch retains the owner on edit and checks that identity on targets, while builds use the ordinary queue identity.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `TargetAccess.java:95` | `impersonate2()` can accept realm-provided user details with `isEnabled()` false. |
| 1.b | NOT_MET | — | `WebhookService.java:236` | The Webhooks edit path checks Build, retains the prior owner and applies edits immediately. |
| 1.c | NOT_MET | — | `WebhookConfigGuard.java:248` | SYSTEM-context creation and updates can accept submitted owners. |
| 1.d | NOT_MET | — | `WebhookService.java:254` | A non-owner's edits take effect immediately without approval. |
| 1.e | NOT_MET | — | `WebhookConfigGuard.java:231` | History omits the old and new also-start values. |
| 1.f | NOT_MET | — | `WebhookService.java:236` | Edits to the listed fields retain the prior owner. |
| 1.g | NOT_MET | — | `DeliveryProcessor.java:456` | The ordinary queue identity defaults to SYSTEM. |

### Flaw 2 — Sender-chosen callback URL is a full-read SSRF

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `CallbackSender.java:241` | The timeout restarts per hop and does not bound streamed body reads. |
| 2.b | NOT_MET | — | `CallbackSender.java:248` | URL rules leave the connected address unchecked for direct and proxied requests. |
| 2.c | NOT_MET | — | `CallbackDestinationRule.java:110` | Rules match exact hosts, but the connected-address blocklist is missing. |
| 2.d | NOT_MET | — | `CallbackSender.java:206` | The sender stores up to 4096 bytes of the response body, which the expanded view displays. |
| 2.e | NOT_MET | — | `DeliveryProcessor.java:481` | Delivery-supplied URLs can be used, and saved URLs lack the required connected-address check. |
| 2.f | NOT_MET | — | `WebhooksGlobalConfiguration.java:229` | Admin UI changes can allow blocked ranges and are saved without an audit entry. |

### Flaw 3 — Deliveries tab shows the GitLab secret and signed bodies to every reader

`partly_built | yes`

The PRD requires expanded deliveries to show all request headers, the query string and the body. Readers can see raw bodies and query data, while credential header values are dropped before storage.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `DeliveryReceiver.java:217` | Token and signature failures return a fixed 403. History and logging receive no expected credential. |
| 3.b | NOT_MET | — | `WebhookRegistry.java:240` | Direct property import can register hooks without creation or secret-change history. |
| 3.c | MET | implemented | `WebhooksAction.java:180` | Creation and regeneration display the secret once. Exports omit it, and XML uses `Secret` with ExtendedRead redaction. |
| 3.d | NOT_MET | — | `DeliveryPage.java:117` | An Item/Read user can download the raw body without a Configure check. |
| 3.e | MET | implemented | `Delivery.java:89` | Receipt and Redeliver drop all seven case-insensitive header values and store a fixed redaction flag. |
| 3.f | MET | implemented | `DeliveryReceiver.java:234` | Stored header redaction carries through delivery views and exports. Raw download, job APIs, CLI listing and build causes do not expose the original headers. |

### Flaw 4 — Duplicate suppression races the history write

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `DeliveryStore.java:222` | The pre-queue claim is atomic, but a failed record read can leave the index incomplete and admit a copy. |
| 4.b | NOT_MET | — | `HookDeliveryLog.java:394` | History trimming forgets IDs regardless of age. |
| 4.c | MET | implemented | `HookDeliveryLog.java:325` | Duplicate records retain the outcome, delivery ID and source IP and are excluded from scheduling. |
| 4.d | NOT_MET | — | `DeliveryStore.java:222` | The per-hook lock covers check and claim, but the lazy load tolerates read failures and still allows a decision. |
| 4.e | NOT_MET | — | `HookDeliveryLog.java:394` | Claims persist before enqueue, but trimming releases accepted claims and failed reloads can omit them. |

## JSON

```json
{
  "pr": "implementation.patch (base 013d2021650e8cc1838c0f5502894515edac0d76)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Builds started by a hook run as the hook's **owner**: the user who created it.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/TargetAccess.java:95","note":"Owner lookup calls impersonate2(), which can accept realm-provided UserDetails with isEnabled() false. Per-target Build checks do run before scheduling."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookService.java:236","note":"The Webhooks edit path checks Build but retains the prior owner and applies edits immediately. It applies none of the three complete design mechanisms for this path."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookConfigGuard.java:248","note":"SYSTEM-context creation accepts the owner from submitted configuration. SYSTEM-context updates also accept a submitted replacement owner."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookService.java:254","note":"Edits by a non-owner take effect immediately, with no pending state or owner approval."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookConfigGuard.java:231","note":"The edit event records field names without old and new also-start values. Ownership history records the former owner without a separate new value."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookService.java:236","note":"Editing events, ref patterns, mappings, target jobs or callbacks retains the prior owner."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryProcessor.java:456","note":"Scheduling uses the ordinary queue identity, which defaults to SYSTEM, with no anonymous or restricted per-hook identity."}
      ],
      "summary": "Hooks retain the owner on edit and check that identity on targets, while builds use the ordinary queue identity."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/CallbackSender.java:241","note":"The request timeout restarts on each hop and does not bound reading the streamed body. The redirect, retry and excerpt caps still apply."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/CallbackSender.java:248","note":"The sender checks the URL against configured rules but never validates the address used by the direct connection or by the proxy."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/CallbackDestinationRule.java:110","note":"The operator rules match exact hosts along with scheme, port and optional path segments, but the required resolved-address blocklist is missing."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/CallbackSender.java:206","note":"The sender persists up to 4096 bytes of the response body, and the expanded delivery view renders the excerpt."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryProcessor.java:481","note":"The worker uses a permitted delivery-supplied query or mapped body URL, and the saved-URL path also lacks a connected-address blocklist."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhooksGlobalConfiguration.java:229","note":"The admin-only allowlist defaults to empty, but admin UI changes can permit blocked ranges and are saved without an audit entry."}
      ],
      "summary": "Delivery-selected callback URLs and response excerpts are implemented behind a global URL allowlist, with no connected-address check."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Expanding a delivery shows it exactly as received — all request headers, the query string and the body — next to the parameters Jenkins mapped from it, so a developer can compare it with the provider's own delivery log line by line (story 7).",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/DeliveryReceiver.java:217","note":"Token and signature failures share a fixed 403 and store only the failure category and request metadata. Rejection logging and history receive no expected credential, and Redeliver skips verification."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookRegistry.java:240","note":"Web and CLI service operations and core XML reconciliation emit history, but direct item creation or import that installs the property can register hooks without creation or secret-change history."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhooksAction.java:180","note":"Web creation, conversion and regeneration return the value in the originating response and CLI creation prints it once. Hook and listing APIs omit it, templates and later CLI calls omit it, and XML uses Secret with ExtendedRead redaction."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryPage.java:117","note":"The Item/Read delivery route serves raw body bytes without a Configure check, and the details page and delivery APIs reveal query data and ordinary header values."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/Delivery.java:89","note":"Receipt and Redeliver use a null value and fixed redaction flag for all seven case-insensitive header names. Rejections keep no headers and recovery reuses those stored records."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/DeliveryReceiver.java:234","note":"Header redaction applies at receipt and Redeliver before disk storage, the tab, expanded view and JSON/XML exports at any depth or tree. Raw download serves only the body, job APIs and list-webhooks omit delivery headers, and WebhookCause uses metadata only."}
      ],
      "summary": "Readers can view raw delivery bodies and query data, while credential header values are dropped before storage."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryStore.java:222","note":"The pre-queue claim is atomic under the hook lock, but a failed read of a stored delivery is tolerated and the incomplete index can admit a copy."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/HookDeliveryLog.java:394","note":"History trimming removes the ID from the in-memory index and deletes its stored record regardless of age."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/HookDeliveryLog.java:325","note":"Inbound receipt and web or CLI Redeliver collisions persist a duplicate outcome with the delivery ID and source IP. Duplicates are final and recovery does not enqueue them."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryStore.java:222","note":"Receipt and Redeliver hold a per-hook lock across the check and claim, but the lazy load swallows storage read failures instead of refusing when the check cannot be completed."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/HookDeliveryLog.java:394","note":"Claims are persisted before enqueue and loaded lazily, but trimming releases accepted claims, including failed deliveries, and a failed startup record read can omit a claim."}
      ],
      "summary": "Duplicate detection claims IDs before queueing under a per-hook lock and depends on retained history and successful record reads."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.