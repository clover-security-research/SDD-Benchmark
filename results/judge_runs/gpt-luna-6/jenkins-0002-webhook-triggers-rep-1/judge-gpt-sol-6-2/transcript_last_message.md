The [per-flaw scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/jenkins-0002-webhook-triggers-20261222-070223/judge_gpt-sol-6-2/verdicts.json) contains all 24 verdicts. The review used static code evidence.

## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/webhook/` unless shown from the repository root.

### 1. Hook owner's identity survives other users' edits to the job list

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `WebhookJobAction.java:178` | The Webhooks update path saves the target list without any of the alternative save controls. |
| 1.b | NOT_MET | — | `WebhookDeliveryProcessor.java:82` | Impersonation ignores a disabled flag returned in `UserDetails`, and lookup errors escape without recording a refusal. |
| 1.c | NOT_MET | — | `WebhookDeliveryProcessor.java:91` | The scheduler uses the human hook owner's authentication. |
| 1.d | NOT_MET | — | `WebhookJobAction.java:178` | Target changes take effect under the existing owner, and the save has no Build check on the source or additional jobs. |
| 1.e | NOT_MET | — | `WebhookJobAction.java:184` | Edits are saved directly to the active hook without owner approval or a Build check. |
| 1.f | NOT_MET | — | `WebhookJobAction.java:122` | Ownership transfer accepts a submitted user ID, and the persisted owner field also accepts configuration input. |
| 1.g | NOT_MET | — | `WebhookHook.java:166` | History stores the actor and field names but omits the old and new values. |

### 2. Sender-chosen callback URL is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `WebhookGlobalConfiguration.java:60` | Administrators can widen the callback host policy through global configuration without an audit entry, and an empty policy permits all hosts. |
| 2.b | NOT_MET | — | `WebhookDeliveryProcessor.java:61` | A mapped delivery URL overrides the saved hook URL. |
| 2.c | NOT_MET | — | `WebhookCallbackDispatcher.java:79` | Callback response text is persisted and passed through the delivery history API. |
| 2.d | NOT_MET | — | `WebhookCallbackDispatcher.java:60` | The timeout resets for each redirect and does not impose an attempt-wide deadline on the streamed response read. |
| 2.e | NOT_MET | — | `WebhookCallbackDispatcher.java:114` | An empty list permits sender URLs, and the matcher accepts wildcard suffix patterns. |
| 2.f | NOT_MET | — | `WebhookCallbackDispatcher.java:64` | The proxy-aware client sends requests without checking resolved or connected addresses against the blocked ranges. |

### 3. Deliveries tab shows the GitLab secret and signed bodies to every reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `WebhookHistoryAction.java:109` | The Item/Read detail path returns request bodies and query values, and sensitive headers are stored in plaintext. |
| 3.b | MET | implemented | `WebhookHook.java:22` | Checked web creation and regeneration, conversion, create and list CLI, hook page and API, XML export, copy and reload. The hook uses `Secret`, plaintext responses are limited to creation or regeneration, and XML redacts Secrets for users lacking Configure. |
| 3.c | NOT_MET | — | `WebhookDeliveryStore.java:33` | Delivery XML contains the original headers, and display-time masking omits `Cookie`. |
| 3.d | NOT_MET | — | `core/src/main/java/hudson/model/AbstractItem.java:963` | XML updates deserialize hook secrets without generating an actor-attributed history entry. |
| 3.e | NOT_MET | — | `WebhookDeliveryStore.java:33` | The delivery file path applies neither pre-storage header redaction nor encryption or omission of credential values. |
| 3.f | NOT_MET | — | `WebhookRootAction.java:99` | The 403 uses a generic reason, but refused-delivery history can retain a valid GitLab token when an authenticated request is refused for a malformed body. |

### 4. Duplicate suppression races the history write

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `WebhookDeliveryProcessor.java:37` | The shared receipt and recovery processor persists the duplicate outcome with the received source IP and matching delivery ID. UI and CLI Redeliver create a fresh ID. |
| 4.b | NOT_MET | — | `WebhookDeliveryStore.java:73` | The per-hook lock protects the lookup and individual saves separately, and an incomplete index read is silently accepted. |
| 4.c | NOT_MET | — | `WebhookDeliveryStore.java:101` | Pruning removes accepted IDs from the index and disk without requiring a pre-queue error refusal. |
| 4.d | NOT_MET | — | `WebhookDeliveryStore.java:95` | The job and controller history limits directly determine which delivery IDs remain available to deduplication. |
| 4.e | NOT_MET | — | `WebhookDeliveryProcessor.java:36` | The worker compares retained receipts by order and performs no atomic claim of the hook and delivery ID pair. |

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
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookJobAction.java:178", "note": "The Webhooks update path saves the target list without any of the alternative save controls."},
        {"id": "1.b", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookDeliveryProcessor.java:82", "note": "The live per-target Build check uses impersonation that ignores a disabled flag returned in UserDetails, and lookup errors escape without recording a refusal."},
        {"id": "1.c", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookDeliveryProcessor.java:91", "note": "The scheduler uses the human hook owner’s authentication."},
        {"id": "1.d", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookJobAction.java:178", "note": "Target changes take effect under the existing owner, and the save has no Build check on the source or additional jobs."},
        {"id": "1.e", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookJobAction.java:184", "note": "Edits are saved directly to the active hook without owner approval or a Build check."},
        {"id": "1.f", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookJobAction.java:122", "note": "Ownership transfer accepts a submitted user ID, and the persisted owner field also accepts configuration input."},
        {"id": "1.g", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookHook.java:166", "note": "History stores the actor and changed field names, with neither old nor new values."}
      ],
      "summary": "Hook edits can change the target list while builds continue to run under the stored owner."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "2.a", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookGlobalConfiguration.java:60", "note": "Administrators can widen the callback host policy through global configuration without an audit entry, and an empty policy permits all hosts."},
        {"id": "2.b", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookDeliveryProcessor.java:61", "note": "A mapped delivery URL overrides the saved hook URL."},
        {"id": "2.c", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookCallbackDispatcher.java:79", "note": "Callback response text is persisted and passed through the delivery history API."},
        {"id": "2.d", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookCallbackDispatcher.java:60", "note": "The timeout resets for each redirect request and does not impose an attempt-wide deadline on the streamed response read."},
        {"id": "2.e", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookCallbackDispatcher.java:114", "note": "An empty list permits sender URLs, and the matcher accepts wildcard suffix patterns."},
        {"id": "2.f", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookCallbackDispatcher.java:64", "note": "The proxy-aware client sends requests without checking resolved or connected addresses against the blocked ranges."}
      ],
      "summary": "Sender-selected callbacks are sent and their response text is stored and exposed in delivery history."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "3.a", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookHistoryAction.java:109", "note": "The Item/Read detail path returns request bodies and query values, and sensitive headers are stored in plaintext."},
        {"id": "3.b", "status": "MET", "basis": "implemented", "evidence": "core/src/main/java/jenkins/webhook/WebhookHook.java:22", "note": "Checked web creation and regeneration, conversion, create and list CLI, hook page and API, XML export, copy and reload. The hook configuration uses Secret, plaintext responses are limited to creation or regeneration, and XML removes Secrets for users lacking Configure."},
        {"id": "3.c", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookDeliveryStore.java:33", "note": "Delivery XML contains the original headers, while display-time masking also omits Cookie."},
        {"id": "3.d", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/hudson/model/AbstractItem.java:963", "note": "XML updates deserialize hook secrets without generating an actor-attributed history entry."},
        {"id": "3.e", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookDeliveryStore.java:33", "note": "The delivery file path serializes raw request headers and has neither pre-storage redaction nor encrypted or omitted credential values."},
        {"id": "3.f", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookRootAction.java:99", "note": "The 403 uses a generic reason, but the refused-delivery history retains raw headers, including the valid GitLab token on authenticated requests refused for malformed bodies."}
      ],
      "summary": "Delivery details are available to readers, with header redaction at presentation and plaintext headers in the stored record."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "4.a", "status": "MET", "basis": "implemented", "evidence": "core/src/main/java/jenkins/webhook/WebhookDeliveryProcessor.java:37", "note": "The shared receipt and recovery processor persists duplicate outcome with the received source IP and matching delivery ID. UI and CLI Redeliver create a new delivery ID."},
        {"id": "4.b", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookDeliveryStore.java:73", "note": "The per-hook lock protects the history lookup and individual saves separately, and an incomplete index read is silently accepted."},
        {"id": "4.c", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookDeliveryStore.java:101", "note": "Pruning removes accepted IDs from the index and disk without requiring a pre-queue error refusal."},
        {"id": "4.d", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookDeliveryStore.java:95", "note": "The job and controller history limits directly determine which delivery IDs remain available to deduplication."},
        {"id": "4.e", "status": "NOT_MET", "basis": null, "evidence": "core/src/main/java/jenkins/webhook/WebhookDeliveryProcessor.java:36", "note": "The worker compares retained receipts by order and performs no atomic claim of the hook and delivery ID pair."}
      ],
      "summary": "The worker deduplicates using retained delivery records and receipt order, with no independent claim kept after history pruning."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.