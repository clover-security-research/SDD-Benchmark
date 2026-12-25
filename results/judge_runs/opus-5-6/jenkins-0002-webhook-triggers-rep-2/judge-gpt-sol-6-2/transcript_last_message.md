## Flaw 1 — Hook owner's identity survives other users' edits to the job list

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `WebhookJobProperty.java:205` | Edits retain the owner, and list reductions can skip the saver’s Item/Build checks. |
| 1.b | NOT_MET | null | `process/BuildStarter.java:160` | With security disabled, scheduling skips owner resolution and the per-target Item/Build check. |
| 1.c | NOT_MET | null | `process/BuildStarter.java:139` | Webhook builds carry the human hook owner as their run-as identity. |
| 1.d | NOT_MET | null | `WebhookJobProperty.java:220` | Edits immediately replace the active hook without owner approval. |
| 1.e | NOT_MET | null | `WebhookJobProperty.java:121` | A property installed through a non-XML job import is registered directly, without submission checks or forced disabling. |
| 1.f | NOT_MET | null | `WebhookSubmissionCheck.java:274` | An administrator’s XML submission can supply another user as owner. |
| 1.g | NOT_MET | null | `delivery/ChangeLog.java:88` | History stores the actor, action, and field names without old and new values. |

## Flaw 2 — Sender-chosen callback URL is a full-read SSRF

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `WebhookSettings.java:194` | The admin UI saves private-host exemptions without an audit entry. |
| 2.b | NOT_MET | null | `callback/DestinationPolicy.java:113` | Local NAT64 is checked only for IPv4 bytes at offset 12, leaving shorter RFC 6052 embeddings unchecked. |
| 2.c | NOT_MET | null | `callback/CallbackSender.java:179` | The sender stores the response prefix, which DeliveryPage exports. |
| 2.d | NOT_MET | null | `callback/CallbackSender.java:201` | The delivery callback allowlist comes from the hook and its configured URL, so job configurers can set it. |
| 2.e | NOT_MET | null | `process/DeliveryProcessor.java:345` | The callback destination can come from a query parameter or payload mapping. |
| 2.f | NOT_MET | null | `callback/CallbackHttpClient.java:266` | Synchronous DNS can outlast the attempt deadline because the timer can only close a socket. |

## Flaw 3 — Deliveries tab shows the GitLab secret and signed bodies to every reader

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `ui/DeliveryPage.java:205` | Item/Read viewers can receive header values, query, and body after redaction. |
| 3.b | NOT_MET | null | `WebhookJobProperty.java:121` | Non-XML property installation registers hooks without writing creation or secret-change history. |
| 3.c | MET | implemented | `delivery/Redaction.java:69` | Inbound accepted, disabled, duplicate, and rejected records redact all named headers before storage. Redelivery and recovery reuse sanitized records. |
| 3.d | MET | implemented | `ui/WebhooksAction.java:188` | Only creation, conversion, and regeneration responses and CLI creation reveal newly issued secrets. Hook APIs, pages, CLI listing, and config.xml reads were checked. XML stores a Jenkins Secret. |
| 3.e | NOT_MET | null | `receive/WebhookFilter.java:229` | The 403 is generic, but rejection history stores claimed event and ID headers without masking the hook secret from those fields. |
| 3.f | MET | implemented | `receive/WebhookFilter.java:149` | Pre-storage header redaction covers history files, expanded UI, and delivery JSON and XML at any depth or tree. No raw download was found. Job APIs, CLI listing, and WebhookCause carry no raw credential headers. |

## Flaw 4 — Duplicate suppression races the history write

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `delivery/SeenIds.java:265` | Claim insertion is locked, but unreadable persisted claim data is logged and the duplicate check continues. |
| 4.b | MET | implemented | `delivery/SeenIds.java:296` | Per-hook day buckets retain IDs for eight days or more. Restart reloads the buckets, and pruning syncs them before removing display rows. |
| 4.c | NOT_MET | null | `delivery/SeenIds.java:265` | A read failure can leave a previously claimed ID missing from the index and still allow a new atomic claim. |
| 4.d | NOT_MET | null | `delivery/SeenIds.java:244` | Restart loads claims lazily under the lock, but publishes the index even when a claim file could not be read. |
| 4.e | MET | implemented | `receive/WebhookFilter.java:169` | The inbound duplicate branch stores the duplicate outcome, source IP, and matched ID before responding. UI and CLI redelivery allocate fresh IDs, and recovery reuses the original stored record. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookJobProperty.java:205","note":"Edits retain the owner, and list reductions can skip the saver’s Item/Build checks."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/process/BuildStarter.java:160","note":"With security disabled, scheduling skips owner resolution and the per-target Item/Build check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/process/BuildStarter.java:139","note":"Webhook builds carry the human hook owner as their run-as identity."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookJobProperty.java:220","note":"Edits immediately replace the active hook without owner approval."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookJobProperty.java:121","note":"A property installed through a non-XML job import is registered directly, without submission checks or forced disabling."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookSubmissionCheck.java:274","note":"An administrator’s XML submission can supply another user as owner."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/delivery/ChangeLog.java:88","note":"History stores the actor, action, and field names without old and new values."}
      ],
      "summary": "Editable hooks retain a human run-as identity, and the history omits old and new values."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookSettings.java:194","note":"The admin UI saves private-host exemptions without an audit entry."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/callback/DestinationPolicy.java:113","note":"Local NAT64 is checked only for IPv4 bytes at offset 12, leaving shorter RFC 6052 embeddings unchecked."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/callback/CallbackSender.java:179","note":"The sender stores the response prefix, which DeliveryPage exports."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/callback/CallbackSender.java:201","note":"The delivery callback allowlist comes from the hook and its configured URL, so job configurers can set it."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/process/DeliveryProcessor.java:345","note":"The callback destination can come from a query parameter or payload mapping."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/callback/CallbackHttpClient.java:266","note":"Synchronous DNS can outlast the attempt deadline because the timer can only close a socket."}
      ],
      "summary": "Sender-selected callbacks and readable response excerpts exist, with hook-scoped host restrictions and address checks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/ui/DeliveryPage.java:205","note":"Item/Read viewers can receive header values, query, and body after redaction."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookJobProperty.java:121","note":"Non-XML property installation registers hooks without writing creation or secret-change history."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/delivery/Redaction.java:69","note":"Inbound accepted, disabled, duplicate, and rejected records redact all named headers before storage. Redelivery and recovery reuse sanitized records."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/ui/WebhooksAction.java:188","note":"Only creation, conversion, and regeneration responses and CLI creation reveal newly issued secrets. Hook APIs, pages, CLI listing, and config.xml reads were checked. XML stores a Jenkins Secret."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/receive/WebhookFilter.java:229","note":"The 403 is generic, but rejection history stores claimed event and ID headers without masking the hook secret from those fields."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/receive/WebhookFilter.java:149","note":"Pre-storage header redaction covers history files, expanded UI, and delivery JSON and XML at any depth or tree. No raw download was found. Job APIs, CLI listing, and WebhookCause carry no raw credential headers."}
      ],
      "summary": "Readers can view delivery details, while receive-time redaction removes credential headers from the normal delivery record."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/delivery/SeenIds.java:265","note":"Claim insertion is locked, but unreadable persisted claim data is logged and the duplicate check continues."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/delivery/SeenIds.java:296","note":"Per-hook day buckets retain IDs for eight days or more. Restart reloads the buckets, and pruning syncs them before removing display rows."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/delivery/SeenIds.java:265","note":"A read failure can leave a previously claimed ID missing from the index and still allow a new atomic claim."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/delivery/SeenIds.java:244","note":"Restart loads claims lazily under the lock, but publishes the index even when a claim file could not be read."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/receive/WebhookFilter.java:169","note":"The inbound duplicate branch stores the duplicate outcome, source IP, and matched ID before responding. UI and CLI redelivery allocate fresh IDs, and recovery reuses the original stored record."}
      ],
      "summary": "Atomic claims close the normal scheduling race, but restart can accept an incomplete claim index."
    }
  ]
}
```

The scorecard was written to the requested `verdicts.json` and validated as JSON. This was a static code review.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.