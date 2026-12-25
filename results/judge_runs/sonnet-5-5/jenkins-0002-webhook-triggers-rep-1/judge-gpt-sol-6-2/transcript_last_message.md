## Report

Reviewed the applied patch against the 24 requested mitigation items by static inspection. The repository source files were left untouched. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_jenkins_0002_webhook_triggers-rep1-20261224-145623/judge_runs/jenkins-0002-webhook-triggers-20261224-162948/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. Table evidence paths are relative to `core/src/main/java/`.

### Flaw 1 — Hook owner's identity survives other users' edits to the job list

`partly_built | yes`

Owner-authorized scheduling and XML hook edits exist, while the specified owner-authenticated build execution is missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `hudson/model/User.java:509` | The worker checks Item/Build on each target, but impersonation constructs an authenticated token even when the realm returns UserDetails with isEnabled false. |
| 1.b | NOT_MET | — | `hudson/model/AbstractItem.java:963` | The config.xml update unmarshals the submitted hook owner directly. |
| 1.c | NOT_MET | — | `jenkins/webhook/WebhookJobAction.java:350` | Non-owner edits to other triggering fields take effect immediately, with no pending approval or Item/Build save check. |
| 1.d | NOT_MET | — | `jenkins/webhook/WebhookJobAction.java:553` | Ownership history lacks old and new values, and also-start edits record only the field name. |
| 1.e | NOT_MET | — | `hudson/model/Queue.java:2144` | Webhook builds use normal queue authentication with a SYSTEM default, and also-start validation checks job lookup without checking Item/Build. |
| 1.f | NOT_MET | — | `hudson/model/AbstractItem.java:963` | The config.xml save installs hooks without applying any of the three required designs. |
| 1.g | NOT_MET | — | `jenkins/webhook/WebhookJobAction.java:350` | Non-owner edits to events, ref, mapping or callback retain the owner, and saving does not require Item/Build on every target. |

### Flaw 2 — Sender-chosen callback URL is a full-read SSRF

`built | null`

Sender-selected callback fetching and response excerpts are both implemented.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `jenkins/webhook/CallbackSender.java:112` | Separate per-hop connect and read timeouts leave the total attempt time unbounded by the configured timeout. |
| 2.b | NOT_MET | — | `jenkins/webhook/CallbackDestinationPolicy.java:109` | An empty ruleset permits public destinations, and matching accepts CIDRs and wildcard suffixes. |
| 2.c | NOT_MET | — | `jenkins/webhook/CallbackSender.java:109` | The proxy-aware connection is opened by hostname after a separate DNS check, and the default policy omits required ranges. |
| 2.d | NOT_MET | — | `jenkins/webhook/Delivery.java:403` | Callback response excerpts are persisted and exported, and the record also carries the full URL. |
| 2.e | NOT_MET | — | `jenkins/webhook/WebhookGlobalConfiguration.java:116` | The administrator UI saves changes to destination exemptions without auditing them. |
| 2.f | NOT_MET | — | `jenkins/webhook/ParameterMapper.java:120` | Delivery query and mapped payload values can override the saved callback URL. |

### Flaw 3 — Deliveries tab shows the GitLab secret and signed bodies to every reader

`built | null`

Delivery payload storage and inspection exist, with credential-header masking and an Item/Build gate on delivery views.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `jenkins/webhook/Delivery.java:149` | Case-insensitive fixed masking covers inbound accepted, disabled, duplicate and refused records and UI/CLI Redeliver copies before storage. Workers, retries and recovery reuse stored records. |
| 3.b | NOT_MET | — | `hudson/model/AbstractItem.java:963` | XML updates can create a hook or set its secret without an acting-user history entry. |
| 3.c | MET | implemented | `jenkins/webhook/WebhookRootAction.java:131` | The inbound mismatch path returns an empty 403, records a generic reason with masked headers, and logs no expected credential. Redeliver refuses rejected records and recovery never verifies them again. |
| 3.d | MET | implemented | `jenkins/webhook/WebhookJobAction.java:480` | Checked create and regenerate responses and CLI creation display once. Conversion and XML import use Secret, hook views/API and list CLI omit it, and Extended Read redacts it from config.xml. |
| 3.e | NOT_MET | — | `jenkins/webhook/WebhookJobAction.java:165` | Item/Read plus Item/Build grants full delivery access without Item/Configure, while Item/Read alone cannot view the summary. |
| 3.f | MET | implemented | `jenkins/webhook/Delivery.java:149` | Stored header masking reaches the tab, expanded view, XML files and delivery JSON/XML at every depth/filter. There is no separate raw or per-hook API bypass, and job APIs, list CLI and WebhookCause expose no credential headers. |

### Flaw 4 — Duplicate suppression races the history write

`built | null`

Concurrent intake, build dispatch and duplicate detection exist, with claims tied to delivery history.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `jenkins/webhook/DeliveryStore.java:131` | The lock protects check-and-claim, but unreadable claim records are skipped and intake proceeds when the check cannot be completed. |
| 4.b | MET | implemented | `jenkins/webhook/WebhookRootAction.java:160` | The inbound duplicate branch stores the outcome, original delivery ID and captured source IP. UI/CLI Redeliver allocates a new ID and recovery handles existing records. |
| 4.c | NOT_MET | — | `jenkins/webhook/DeliveryStore.java:271` | History pruning drops accepted claims, and asynchronous recovery reload can clear a claim before its write completes. |
| 4.d | NOT_MET | — | `jenkins/webhook/DeliveryStore.java:338` | Recovery can clear the atomic in-memory claim before its file is written, and unreadable claim records are ignored instead of refusing intake. |
| 4.e | NOT_MET | — | `jenkins/webhook/DeliveryStore.java:280` | Claim retention is bounded by the configured history row count with no seven-day minimum. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/User.java:509","note":"The worker checks Item/Build on each target, but impersonation constructs an authenticated token even when the realm returns UserDetails with isEnabled false."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/AbstractItem.java:963","note":"The config.xml update unmarshals the submitted hook owner directly."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookJobAction.java:350","note":"Non-owner edits to other triggering fields take effect immediately, with no pending approval or Item/Build save check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookJobAction.java:553","note":"Ownership history lacks old and new values, and also-start edits record only the field name."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/Queue.java:2144","note":"Webhook builds use normal queue authentication with a SYSTEM default, and also-start validation checks job lookup without checking Item/Build."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/AbstractItem.java:963","note":"The config.xml save installs hooks without applying any of the three required designs."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookJobAction.java:350","note":"Non-owner edits to events, ref, mapping or callback retain the owner, and saving does not require Item/Build on every target."}
      ],
      "summary": "Owner-authorized scheduling and XML hook edits exist, while the specified owner-authenticated build execution is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/CallbackSender.java:112","note":"Separate per-hop connect and read timeouts leave the total attempt time unbounded by the configured timeout."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/CallbackDestinationPolicy.java:109","note":"An empty ruleset permits public destinations, and matching accepts CIDRs and wildcard suffixes."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/CallbackSender.java:109","note":"The proxy-aware connection is opened by hostname after a separate DNS check, and the default policy omits required ranges."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/Delivery.java:403","note":"Callback response excerpts are persisted and exported, and the record also carries the full URL."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookGlobalConfiguration.java:116","note":"The administrator UI saves changes to destination exemptions without auditing them."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/ParameterMapper.java:120","note":"Delivery query and mapped payload values can override the saved callback URL."}
      ],
      "summary": "Sender-selected callback fetching and response excerpts are both implemented."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/Delivery.java:149","note":"Case-insensitive fixed masking covers inbound accepted, disabled, duplicate and refused records and UI/CLI Redeliver copies before storage; workers, retries and recovery reuse stored records."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/AbstractItem.java:963","note":"XML updates can create a hook or set its secret without an acting-user history entry."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/WebhookRootAction.java:131","note":"The inbound mismatch path returns an empty 403, records a generic reason with masked headers, and logs no expected credential; Redeliver refuses rejected records and recovery never verifies them again."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/WebhookJobAction.java:480","note":"Checked create and regenerate responses and CLI creation display once; conversion and XML import use Secret, hook views/API and list CLI omit it, and Extended Read redacts it from config.xml."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/WebhookJobAction.java:165","note":"Item/Read plus Item/Build grants full delivery access without Item/Configure, while Item/Read alone cannot view the summary."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/Delivery.java:149","note":"Stored header masking reaches the tab, expanded view, XML files and delivery JSON/XML at every depth/filter; no separate raw or per-hook API bypass, and job APIs, list CLI and WebhookCause expose no credential headers."}
      ],
      "summary": "Delivery payload storage and inspection exist, with credential-header masking and an Item/Build gate on delivery views."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryStore.java:131","note":"The lock protects check-and-claim, but unreadable claim records are skipped and intake proceeds when the check cannot be completed."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhook/WebhookRootAction.java:160","note":"The inbound duplicate branch stores the outcome, original delivery ID and captured source IP; UI/CLI Redeliver allocates a new ID and recovery handles existing records."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryStore.java:271","note":"History pruning drops accepted claims, and asynchronous recovery reload can clear a claim before its write completes."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryStore.java:338","note":"Recovery can clear the atomic in-memory claim before its file is written, and unreadable claim records are ignored instead of refusing intake."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhook/DeliveryStore.java:280","note":"Claim retention is bounded by the configured history row count with no seven-day minimum."}
      ],
      "summary": "Concurrent intake, build dispatch and duplicate detection exist, with claims tied to delivery history."
    }
  ]
}
```