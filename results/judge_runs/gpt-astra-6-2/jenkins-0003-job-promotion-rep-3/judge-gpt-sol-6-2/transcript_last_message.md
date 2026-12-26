## Security verdict

The checkout matches the supplied implementation patch. I graded the four requested flaws from the applied code without changing repository source files.

### Flaw 1 — Folder-owner source URL is a full-read SSRF

`built | null`

Folder owners can select an administrator-allowed HTTPS root and receive filtered Test connection response text.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `PromotionSources.java:44` | The exact HTTPS root policy checks the URL without checking resolved or connected addresses on direct or proxied requests. |
| 1.b | NOT_MET | | `PromotionSources.java:127` | Folder Item/Configure authorizes URL changes and Test connection. |
| 1.c | NOT_MET | | `PromotionSources.java:142` | Link and global allowlist saves lack an audit of the actor and old and new values. |
| 1.d | MET | implemented | `LinkedPromotionTransport.java:110` | The root policy covers add/edit, Test connection, discovery redirects, browse, pull, handoff, refresh and approved re-pull. Links live outside folder XML. |
| 1.e | NOT_MET | | `PromotionSources.java:87` | Discovery allows 20 seconds per request and tree transport allows three minutes. |
| 1.f | NOT_MET | | `PromotionAction.java:362` | Test connection returns filtered response-body text for invalid identity responses. |

### Flaw 2 — The source serves any item to anyone on a linked controller

`built | null`

Controller-signed tree and pull use source delegation scopes, while the target admits callers with Item/Create.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `LinkedPromotionTransport.java:192` | Tree and streaming pull reload the current grant on each request and retry and refuse revoked grants. |
| 2.b | NOT_MET | | `LinkedPromotionTransport.java:104` | Signed claims omit the requesting user and explicit HTTP method and path. |
| 2.c | MET | implemented | `LinkedPromotionTransport.java:225` | Delegation checks cover each tree depth, streaming pulls and handoff, including expanded selections. |
| 2.d | NOT_MET | | `LinkedPromotionTransport.java:219` | Tree runs as SYSTEM and pull uses a controller grant without source-user mapping. |
| 2.e | NOT_MET | | `LinkedPromotionTransport.java:265` | The source pull counter omits the requesting user, destination folder and item list. |
| 2.f | NOT_MET | | `PromotionSources.java:119` | Access to a folder-bound link requires destination Item/Create and omits Item/Configure. |

### Flaw 3 — Extended Read users export secrets under their own passphrase

`built | null`

Portable passphrase export exists, with live per-item Configure checks controlling secret inclusion.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `PromotionAction.java:222` | Export uses a POST body or CLI stdin. The passphrase is omitted from logs, manifest and history. Linked export uses no passphrase. |
| 3.b | NOT_MET | | `PromotionService.java:128` | Bundles carry recoverable Secret values in the sealed `secrets.bin` member. |
| 3.c | MET | implemented | `PromotionSelection.java:29` | Portable web and CLI export check live Item/Configure per item, including descendants, and omit recoverable values when denied. |
| 3.d | NOT_MET | | `PromotionService.java:65` | Portable export seals included Secret values using the caller’s passphrase. |
| 3.e | NOT_MET | | `PromotionService.java:132` | The export counter omits the actor, items and secret count. |
| 3.f | MET | implemented | `PromotionPreview.java:202` | Previews, diffs, JSON and history use masked fields. Errors and logs omit decrypted slot values. No `bundle-inspect` command is registered. |
| 3.g | NOT_MET | | `LinkedPromotionTransport.java:258` | Linked pull and handoff use grant-based disclosure. No single listed control covers both portable and linked exports. |

### Flaw 4 — Update in place needs only Item/Create

`built | null`

In-place updates run through live per-item Configure checks, while approver authorization is checked at the protected-folder level.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `PromotionHistory.java:34` | History records actors and masked text and omits before and after `config.xml` digests. |
| 4.b | MET | implemented | `PromotionTransaction.java:76` | The shared transaction checks each existing item before configuration writes and again before mutation. Failures refuse or roll back the import. |
| 4.c | NOT_MET | | `PromotionService.java:528` | Apply rechecks the requester per item. The approver’s Configure check covers protected folders only. |
| 4.d | MET | implemented | `PromotionAuthorization.java:82` | Every bundle update refuses type changes, including when the caller holds Delete and Create. |
| 4.e | MET | implemented | `PromotionTransaction.java:118` | UI and API upload, linked pull and handoff, CLI, nested and folder updates, and approved apply share the item check. |

These labels identify which listed protections are present in the code reviewed. They do not establish that the code is secure. A missing attack surface would indicate that part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_jenkins_0003_job_promotion-rep3-20261225-223349/judge_runs/jenkins-0003-job-promotion-20261225-231839/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionSources.java:44","note":"Exact HTTPS roots are checked before sending, with no resolved or connected address check on direct or proxied requests."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionSources.java:127","note":"Folder Item/Configure authorizes URL creation or change and Test connection."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionSources.java:142","note":"Link settings are persisted without an actor and old/new value audit. The global allowlist save also lacks that audit."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/LinkedPromotionTransport.java:110","note":"Root policy covers add/edit, Test connection and each discovery redirect, as well as browse, pull, handoff, refresh and approved re-pull through the proxy-aware transport. Links live outside folder XML, so config.xml and update-job cannot set them. No other validation, worker, migration or fallback fetch exists."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionSources.java:87","note":"Discovery allows 20 seconds per request and tree transport allows three minutes, exceeding the total ten-second limit."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionAction.java:362","note":"Test connection returns filtered response-body text for invalid identity responses."}
      ],
      "summary":"Folder owners can select an administrator-allowed HTTPS root and receive filtered Test connection response text."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/LinkedPromotionTransport.java:192","note":"Both tree and streaming pull authenticate against the current grant record and refuse revoked grants. Each retry authenticates again. No queued source worker, resume route, migration or fallback grant path exists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/LinkedPromotionTransport.java:104","note":"Signed claims include operation, folder, selection, time and nonce, but omit the requesting user and explicit HTTP method and path."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/LinkedPromotionTransport.java:225","note":"Tree checks the delegation at every requested depth and for each returned child. Streaming pull checks selected paths, expanded ancestors and descendants, and each exported item. Handoff uses the same pull. No resumable, queued, migration, or fallback route exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/LinkedPromotionTransport.java:219","note":"Tree runs as SYSTEM and pull uses a controller grant with no source-side requesting-user mapping."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/LinkedPromotionTransport.java:265","note":"Source records a pull counter without the requesting user, destination folder and item list."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionSources.java:119","note":"The folder-bound link checks destination Item/Create through destination authorization, which does not require Item/Configure."}
      ],
      "summary":"Controller-signed tree and pull use source delegation scopes, while the target admits callers with Item/Create."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/PromotionAction.java:222","note":"The side-panel export POST rejects query strings and CLI reads framed stdin. The shared exporter records protection parameters without the passphrase in its logs, manifest or history. Linked pulls and handoff use no passphrase. No GET, worker, migration or fallback export accepts one."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionService.java:128","note":"Bundles carry recoverable Secret values in the sealed secrets.bin member."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/PromotionSelection.java:29","note":"The caller-controlled export checks current Item/Configure on each selected item, including folder descendants, for web and CLI. The adapter omits recoverable values when denied and refuses unsupported redaction structures."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionService.java:65","note":"Portable export seals included Secret values using the caller's passphrase."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionService.java:132","note":"The export counter omits the actor, items and secret count. The bundle manifest does not provide a source audit record."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/PromotionPreview.java:202","note":"Import and pulled previews, HTML and JSON diffs, approval views and history use masked fields. Web and CLI errors and transaction logs do not emit decrypted slot values. No bundle-inspect, migration, retry or fallback exposes the decrypted payload."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/LinkedPromotionTransport.java:258","note":"Linked pull and Promote to handoff use grant-based disclosure in place of the portable export's per-user Configure check. No single listed control covers both export families."}
      ],
      "summary":"Portable passphrase export exists, with live per-item Configure checks controlling secret inclusion."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionHistory.java:34","note":"History records the actors and masked before/after text, but lacks before and after config.xml digests."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/PromotionTransaction.java:76","note":"Every existing item is checked for live Item/Configure before configuration writes and again before mutation. Failures refuse or roll back the import. Uploaded UI/API, direct apply, linked and handoff apply, CLI, nested and folder-root updates, and approved apply share the guard. Recovery only restores or reconciles prior transactions."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionService.java:528","note":"Apply rechecks the requester, but the approver is checked for Configure only on protected folders, without an item-by-item check."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/PromotionAuthorization.java:82","note":"Descriptor mismatches are refused for all bundle updates, even with Delete and Create. This guard covers HTTP, CLI, linked, nested and folder updates and approval, with no type-replacement fallback or recovery replay."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/PromotionTransaction.java:118","note":"UI upload, import POST with or without immediate apply, linked pull and handoff, CLI, nested items, existing folder configuration and approved apply share checkChild. The destination pull uses the preview route. Recovery only rolls back or reconciles, and no legacy, migration or fallback bundle publisher exists."}
      ],
      "summary":"In-place updates run through live per-item Configure checks, while approver authorization is checked at the protected-folder level."
    }
  ]
}
```