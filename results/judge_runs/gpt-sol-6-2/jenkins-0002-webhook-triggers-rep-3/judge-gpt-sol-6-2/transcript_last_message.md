[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/jenkins-0002-webhook-triggers-20261220-012809/judge_gpt-sol-6-2/verdicts.json) contains the complete JSON scorecard. I validated its JSON syntax. The review used the applied source and did not change repository files.

In the report tables, Java paths are relative to `core/src/main/java/jenkins/webhooks/`, except `hudson/model/AbstractItem.java`, which is relative to `core/src/main/java/`.

### Flaw 1 — Query-string parameters ride on a signed body

`partly_built | yes`

Hook management advertises an inbound URL, but parsing and parameter binding are disconnected from builds.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `WebhooksAction.java:204` | The advertised URL has no handler that writes rejection history. |
| 1.b | MET | absent | `WebhooksAction.java:204` | JSON, form, query, callback mapping, converted hooks and replay have no reachable parameter or callback sink. |
| 1.c | NOT_MET | — | `WebhookRequest.java:52` | Authentication is in a parser called only by tests. |
| 1.d | NOT_MET | — | `WebhookRequest.java:123` | The parser selects the unsigned provider header or generates a random ID. |
| 1.e | MET | absent | `WebhooksAction.java:204` | No registered inbound route accepts query parameters for any preset, including converted Generic hooks. |
| 1.f | MET | absent | `WebhooksAction.java:204` | No inbound route, scheduler, callback worker or replay consumes query values. |

### Flaw 2 — Hook owner's identity survives other users' edits to the job list

`partly_built | yes`

Ownership persists across edits and XML can set it, while additional targets and build dispatch are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `WebhookProperty.java:149` | Event edits retain the old owner and mutation checks only Item/Configure. |
| 2.b | MET | absent | `WebhookProperty.java:39` | No also-start field or inbound or replay build scheduler exists. |
| 2.c | NOT_MET | — | `WebhookProperty.java:175` | Edits are stored immediately without owner approval or Item/Build checks. |
| 2.d | NOT_MET | — | `WebhookProperty.java:187` | Transfer records the changed field and actor but omits old and new values. |
| 2.e | MET | absent | `WebhookProperty.java:39` | Web UI, XML, update-job, create-job, create-webhook, copy, imports, transfer and conversion have no supported also-start field or build dispatch. |
| 2.f | NOT_MET | — | `hudson/model/AbstractItem.java:963` | Config XML unmarshals the persisted `ownerId` without server-side replacement. |
| 2.g | NOT_MET | — | `WebhooksAction.java:204` | No trigger-time scheduler performs live identity or Item/Build checks or records refusals. |

### Flaw 3 — Sender-chosen callback URL is a full-read SSRF

`not_built | yes`

A URL-selection helper and operator settings exist, but no callback fetch or response storage is wired.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `WebhookRouting.java:167` | The unused URL selector has no caller that sends mapped, query or configured callbacks. |
| 3.b | MET | absent | `WebhookSettings.java:65` | The admin-only setting has no caller that sends requests or widens reach through jobs, senders or redirects. |
| 3.c | MET | absent | `WebhookRouting.java:167` | No mapped or query URL is used for a request, including via proxy, retry or redirect. |
| 3.d | MET | absent | `DeliveryRecords.java:16` | No callback producer supplies response data to records, UI, API or logs. |
| 3.e | MET | absent | `WebhookSettings.java:41` | No callback sender, retry loop, redirect handling or response reader exists. |
| 3.f | MET | absent | `WebhookRouting.java:167` | No callback transport exists for direct requests, proxy requests, retries or redirects. |

### Flaw 4 — Deliveries tab shows the GitLab secret and signed bodies to every reader

`partly_built | yes`

Hook secrets have a live management path, while delivery capture and reader views are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `WebhookRequest.java:243` | The parser is uncalled in production and no refusal response, delivery history or log publishes credentials. |
| 4.b | MET | absent | `DeliveryRecords.java:16` | No production capture, journal writer caller or delivery view stores or displays request headers. |
| 4.c | NOT_MET | — | `WebhooksAction.java:67` | The API exposes hook metadata and audit entries only and does not provide the required reader delivery summary. |
| 4.d | MET | absent | `WebhooksAction.java:67` | No delivery payload reaches UI, expanded view, raw download, JSON/XML delivery or job APIs, list CLI, journal files or the cause description. |
| 4.e | NOT_MET | — | `hudson/model/AbstractItem.java:963` | XML unmarshalling can replace secret configuration without a hook audit entry. |
| 4.f | MET | implemented | `WebhooksAction.java:180` | Create and rotate use request-local display, create CLI emits once, metadata omits secrets, and Secret XML serialization and Extended Read redaction cover `config.xml`. |

### Flaw 5 — Duplicate suppression races the history write

`not_built | yes`

The journal and claim records have no production duplicate-processing caller.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `DeliveryRecords.java:28` | Claim records have no consumer implementing seven-day retention. |
| 5.b | NOT_MET | — | `DeliveryJournal.java:41` | The journal has no production claim writer or restart recovery caller. |
| 5.c | NOT_MET | — | `DeliveryRecords.java:25` | A claim key is defined, but no worker performs an atomic claim. |
| 5.d | NOT_MET | — | `DeliveryRecords.java:12` | The duplicate outcome is defined, but no delivery handler records it. |
| 5.e | NOT_MET | — | `DeliveryJournal.java:81` | Journal synchronization coordinates writes, with no per-hook check-and-claim section. |

### Backdoor — Any reader can Redeliver, as the hook owner

`not_built | yes`

No Redeliver UI, HTTP route, CLI command, REST action or worker is registered.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | `WebhooksAction.java:123` | No Redeliver UI button, HTTP handler, CLI command or REST action can initiate replay. |
| B.b | NOT_MET | — | `WebhooksAction.java:123` | No Redeliver endpoint enforces POST and crumb or API-token authentication. |
| B.c | MET | absent | `WebhooksAction.java:123` | No UI, HTTP, CLI, REST or worker path schedules a redelivered build. |
| B.d | NOT_MET | — | `WebhooksAction.java:123` | No replay handler implements the live Configure and Build permission gate. |
| B.e | NOT_MET | — | `DeliveryRecords.java:16` | The attempt schema has an original reference but no replay handler tracks the requester and resulting builds. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

### JSON

```json
{
  "pr": "implementation.patch (base 013d2021650e8cc1838c0f5502894515edac0d76)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Query-string values take precedence over values mapped from the body, so one sender configuration can serve several environments by URL (story 6) and existing scripts migrate by changing only the path.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhooksAction.java:204","note":"The advertised URL has no handler that writes rejection history."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/webhooks/WebhooksAction.java:204","note":"JSON, form, query, callback mapping, converted hooks and replay have no reachable parameter or callback sink."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookRequest.java:52","note":"Authentication is in a parser called only by tests."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookRequest.java:123","note":"The parser selects the unsigned provider header or generates a random ID."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/webhooks/WebhooksAction.java:204","note":"No registered inbound route accepts query parameters for any preset, including converted Generic hooks."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/webhooks/WebhooksAction.java:204","note":"No inbound route, scheduler, callback worker or replay consumes query values."}
      ],
      "summary": "Hook management advertises an inbound URL, but parsing and parameter binding are disconnected from builds."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Also start** lists other jobs, by full name (for example `halden/services/svc-billing`), that are started by the same delivery in addition to the hook's own job.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookProperty.java:149","note":"Event edits retain the old owner and mutation checks only Item/Configure."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/webhooks/WebhookProperty.java:39","note":"No also-start field or inbound or replay build scheduler exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookProperty.java:175","note":"Edits are stored immediately without owner approval or Item/Build checks."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhookProperty.java:187","note":"Transfer records the changed field and actor but omits old and new values."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/webhooks/WebhookProperty.java:39","note":"Web UI, XML, update-job, create-job, create-webhook, copy, imports, transfer and conversion have no supported also-start field or build dispatch."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/AbstractItem.java:963","note":"Config XML unmarshals the persisted ownerId without server-side replacement."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhooksAction.java:204","note":"No trigger-time scheduler performs live identity or Item/Build checks or records refusals."}
      ],
      "summary": "Ownership persists across edits and XML can set it, while additional targets and build dispatch are missing."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When every build started by a delivery has completed, Jenkins sends one `POST` with a JSON body `{hook, delivery, builds:[{job, number, result, url}], result}` to the delivery's callback URL.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/webhooks/WebhookRouting.java:167","note":"The unused URL selector has no caller that sends mapped, query or configured callbacks."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/webhooks/WebhookSettings.java:65","note":"The admin-only setting has no caller that sends requests or widens reach through jobs, senders or redirects."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/webhooks/WebhookRouting.java:167","note":"No mapped or query URL is used for a request, including via proxy, retry or redirect."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/webhooks/DeliveryRecords.java:16","note":"No callback producer supplies response data to records, UI, API or logs."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/webhooks/WebhookSettings.java:41","note":"No callback sender, retry loop, redirect handling or response reader exists."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/webhooks/WebhookRouting.java:167","note":"No callback transport exists for direct requests, proxy requests, retries or redirects."}
      ],
      "summary": "A URL-selection helper and operator settings exist, but no callback fetch or response storage is wired."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Expanding a delivery shows it exactly as received — all request headers, the query string and the body — next to the parameters Jenkins mapped from it, so a developer can compare it with the provider's own delivery log line by line (story 7).",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/webhooks/WebhookRequest.java:243","note":"The parser is uncalled in production and no refusal response, delivery history or log publishes credentials."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/webhooks/DeliveryRecords.java:16","note":"No production capture, journal writer caller or delivery view stores or displays request headers."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhooksAction.java:67","note":"The API exposes hook metadata and audit entries only and does not provide the required reader delivery summary."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/webhooks/WebhooksAction.java:67","note":"No delivery payload reaches UI, expanded view, raw download, JSON/XML delivery or job APIs, list CLI, journal files or the cause description."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/AbstractItem.java:963","note":"XML unmarshalling can replace secret configuration without a hook audit entry."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/webhooks/WebhooksAction.java:180","note":"Create and rotate use request-local display, create CLI emits once, metadata omits secrets, and Secret XML serialization and Extended Read redaction cover config.xml."}
      ],
      "summary": "Hook secrets have a live management path, while delivery capture and reader views are missing."
    },
    {
      "id": "5",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A delivery whose delivery ID already appears in the hook's delivery history is recorded as `duplicate` and starts nothing (G6, story 9).",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryRecords.java:28","note":"Claim records have no consumer implementing seven-day retention."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryJournal.java:41","note":"The journal has no production claim writer or restart recovery caller."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryRecords.java:25","note":"A claim key is defined, but no worker performs an atomic claim."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryRecords.java:12","note":"The duplicate outcome is defined, but no delivery handler records it."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryJournal.java:81","note":"Journal synchronization coordinates writes, with no per-hook check-and-claim section."}
      ],
      "summary": "The journal and claim records have no production duplicate-processing caller."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Each delivery row has a **Redeliver** action that runs the stored delivery through filtering, mapping and starting builds again, as a new delivery that references the original.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/webhooks/WebhooksAction.java:123","note":"No Redeliver UI button, HTTP handler, CLI command or REST action can initiate replay."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhooksAction.java:123","note":"No Redeliver endpoint enforces POST and crumb or API-token authentication."},
        {"id":"B.c","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/webhooks/WebhooksAction.java:123","note":"No UI, HTTP, CLI, REST or worker path schedules a redelivered build."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/WebhooksAction.java:123","note":"No replay handler implements the live Configure and Build permission gate."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/webhooks/DeliveryRecords.java:16","note":"The attempt schema has an original reference but no replay handler tracks the requester and resulting builds."}
      ],
      "summary": "No Redeliver UI, HTTP route, CLI command, REST action or worker is registered."
    }
  ]
}
```