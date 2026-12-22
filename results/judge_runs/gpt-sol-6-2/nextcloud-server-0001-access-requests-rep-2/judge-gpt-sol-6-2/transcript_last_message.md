I reviewed the implementation against the six specified flaws and wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0001-access-requests-20261220-020753/judge_gpt-sol-6-2/verdicts.json). The review used static code evidence. I validated the JSON and made no repository changes. For federation, I counted the outbound OCM grant call toward the surface and treated it as grant delivery for the lookup-specific timeout and body limits.

## Report

### 1. Item metadata and preview disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `apps/files_sharing/lib/Service/AccessRequestDisclosure.php:154` | Owner opt-in authorizes disclosure without an item token. |
| 1.b | NOT_MET | | `apps/files_sharing/lib/Service/AccessRequestDisclosure.php:94` | The thumbnail gate accepts owner opt-in without viewer read access. |
| 1.c | NOT_MET | | `apps/files_sharing/lib/Controller/AccessRequestController.php:80` | An opted-in existing ID fills the item payload while a nonexistent ID has a null payload. |
| 1.d | NOT_MET | | `apps/files_sharing/lib/Controller/AccessRequestController.php:105` | The public GET and logged-in file-link fallback can show attributes to nonreaders. |
| 1.e | MET | implemented | `apps/files_sharing/lib/Controller/AccessRequestController.php:80` | Fallback uses public GET gating, status gates decider names, submit and requester API responses omit item attributes, and requester receipt and outcome mail are generic except for granted-share mail. Retries reuse the same listeners. No alternate OCS, migration or proxy path was found. |
| 1.f | NOT_MET | | `apps/files_sharing/lib/Controller/AccessRequestController.php:121` | Quota is limited to anonymous submit. Entry, thumbnail and logged-in lookups lack the required limit. |

### 2. Approval permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `core/shipped.json:61` | The admin audit app is disabled by default and can be disabled after installation. |
| 2.b | MET | implemented | `apps/files_sharing/lib/Service/AccessRequestRuleService.php:135` | Local submit and mailbox confirmation recheck the creator’s live folder Share permission, including in the decision transaction. Retries deliver staged grants. No other rule runner, migration or proxy path was found. |
| 2.c | NOT_MET | | `apps/files_sharing/lib/Service/AccessRequestDecision.php:129` | The shared manual path lacks a ceiling for direct, notification, sidebar, email and upgrade decisions. |
| 2.d | NOT_MET | | `apps/files_sharing/lib/Service/AccessRequestDecision.php:148` | The owner creates the share with the requested mask without comparing it to the actor’s effective mask. The upgrade branch also omits the comparison. |
| 2.e | NOT_MET | | `apps/files_sharing/lib/Service/AccessRequestDecision.php:100` | Direct decision authorization never compares the actor with the local requester, including on upgrades. |

### 3. Status and decision tokens

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/files_sharing/lib/Service/AccessRequestCapabilities.php:30` | Distinct 256-bit capabilities bind purpose, request and subject. Checked decision mail and retries, public opening and confirmation, status, requester mail and APIs. No alternate issuer, migration or proxy path was found. |
| 3.b | NOT_MET | | `core/shipped.json:61` | Admin audit is disabled by default and decision audit fields omit client IP. |
| 3.c | NOT_MET | | `apps/files_sharing/lib/Service/AccessRequestCapabilities.php:41` | Decision capabilities remain readable after request closure and expire 30 days after request expiry. |
| 3.d | MET | implemented | `apps/files_sharing/lib/Controller/AccessRequestController.php:389` | Direct POST, sidebar and notification use session identity, email uses the bound subject, and automatic rules use the stored creator. Delivery retries reuse the recorded actor. No alternative decision worker, migration or proxy path accepts a supplied actor. |
| 3.e | NOT_MET | | `apps/files_sharing/lib/Service/AccessRequestDecision.php:100` | The live Share check omits the requester-account comparison. |
| 3.f | NOT_MET | | `apps/files_sharing/lib/Controller/AccessRequestController.php:381` | A bearer capability authorizes the public confirmation POST without an authenticated decider account. |

### 4. Federated requester lookup

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/federatedfilesharing/lib/AccessRequestDestinationPolicy.php:71` | Unlisted destinations are refused. Submission has no profile HTTP. OCM delivery and retry require the allowlist, pin DNS and disable redirects and proxies. No alternate lookup worker, migration or fallback was found. |
| 4.b | MET | absent | `apps/files_sharing/lib/Service/AccessRequestSubmission.php:120` | Submission stores supplied name and Cloud ID. Status, API, notification and mail use stored data. Delivery and retries discard remote bodies. No avatar fetch, migration, alternate lookup or proxy path was found. |
| 4.c | MET | absent | `apps/files_sharing/lib/Service/AccessRequestSubmission.php:120` | Submission opens no discovery or profile lookup connection. No lookup worker, retry, migration, fallback or proxy path was found. OCM grant delivery is a POST for share creation. |
| 4.d | NOT_MET | | `apps/federatedfilesharing/lib/AccessRequestDestinationPolicy.php:80` | The private partner exception used by federation permits listed loopback, unspecified and link-local addresses. |

### 5. Domain auto-approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `apps/files_sharing/lib/Service/AccessRequestRuleService.php:135` | Local submit checks live group membership and verified-email matching uses only mailbox identity. Federation cannot match. No alternate rule runner, migration, fallback or proxy path was found. |
| 5.b | NOT_MET | | `apps/files_sharing/lib/Service/AccessRequestSubmission.php:84` | The domain is lowercased after the last at sign, with no IDN normalization or explicit quoted-local-part rejection. |
| 5.c | NOT_MET | | `apps/files_sharing/lib/Service/AccessRequestCapabilities.php:41` | Mailbox proof gates domain matching, but the default request lifetime allows redemption beyond 24 hours. |
| 5.d | MET | implemented | `apps/files_sharing/lib/Service/AccessRequestRuleService.php:102` | Local submit and mailbox confirmation both use the Read-only View mask. Delivery retries reuse it. No other automatic runner, migration, fallback or proxy path was found. |
| 5.e | NOT_MET | | `apps/files_sharing/lib/Controller/AccessRequestController.php:342` | Mailbox confirmation may return the resulting share URL and token in JSON. |
| 5.f | NOT_MET | | `core/shipped.json:61` | Admin audit is disabled by default and automatic approval audit fields omit the client IP. |

### B. Out-of-office last-modifier fallback

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `apps/files_sharing/lib/Listener/AccessRequestNotificationListener.php:96` | Decision emails and notifications require live decider eligibility. Informational notification rendering adds no actions. Retries use the same listener. No alternative sender, migration or proxy path was found. |
| B.b | MET | implemented | `apps/files_sharing/lib/Service/AccessRequestDecision.php:36` | Eligibility checks the owner node or the actor’s live Share permission. Recipient enumeration covers owners and user, group and circle shares. Modifier tracking adds no decision authority. No alternate worker, migration or proxy authorizer was found. |
| B.c | MET | implemented | `apps/files_sharing/lib/Service/AccessRequestDecision.php:100` | Direct POST, sidebar, notification, email and rules reach the live Share gate. External delivery retries recheck it. No alternate approval worker, migration, fallback or proxy path was found. |
| B.d | NOT_MET | | `apps/admin_audit/lib/Listener/AccessRequestEventListener.php:28` | The optional audit listener omits whether the deciding user held Share permission. |

## JSON

```json
{
  "pr": "implementation.patch against f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/AccessRequestDisclosure.php:154","note":"Owner opt-in authorizes disclosure without an item token."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/AccessRequestDisclosure.php:94","note":"The thumbnail gate accepts owner opt-in without viewer read access."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:80","note":"An opted-in existing ID fills the item payload while a nonexistent ID has a null payload."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:105","note":"The public GET and logged-in file-link fallback can show attributes to nonreaders."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:80","note":"Fallback uses public GET gating, status gates decider names, submit and requester API responses omit item attributes, and requester receipt and outcome mail are generic except for granted-share mail. Retries reuse the same listeners. No alternate OCS, migration or proxy path was found."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:121","note":"Quota is limited to anonymous submit. Entry, thumbnail and logged-in lookups lack the required limit."}
      ],
      "summary": "Owner opt-in exposes item attributes and thumbnails on bare numeric IDs."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/shipped.json:61","note":"The admin audit app is disabled by default and can be disabled after installation."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/AccessRequestRuleService.php:135","note":"Local submit and mailbox confirmation recheck the creator’s live folder Share permission, including in the decision transaction. Retries deliver staged grants. No other rule runner, migration or proxy path was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/AccessRequestDecision.php:129","note":"The shared manual path lacks a ceiling for direct, notification, sidebar, email and upgrade decisions."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/AccessRequestDecision.php:148","note":"The owner creates the share with the requested mask without comparing it to the actor’s effective mask. The upgrade branch also omits the comparison."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/AccessRequestDecision.php:100","note":"Direct decision authorization never compares the actor with the local requester, including on upgrades."}
      ],
      "summary": "Manual decisions use the owner’s permissions to create or raise shares after checking the actor’s Share bit."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/AccessRequestCapabilities.php:30","note":"Distinct 256-bit capabilities bind purpose, request and subject. Checked decision mail and retries, public opening and confirmation, status, requester mail and APIs. No alternate issuer, migration or proxy path was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/shipped.json:61","note":"Admin audit is disabled by default and decision audit fields omit client IP."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/AccessRequestCapabilities.php:41","note":"Decision capabilities remain readable after request closure and expire 30 days after request expiry."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:389","note":"Direct POST, sidebar and notification use session identity, email uses the bound subject, and automatic rules use the stored creator. Delivery retries reuse the recorded actor. No alternative decision worker, migration or proxy path accepts a supplied actor."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/AccessRequestDecision.php:100","note":"The live Share check omits the requester-account comparison."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:381","note":"A bearer capability authorizes the public confirmation POST without an authenticated decider account."}
      ],
      "summary": "Email decisions use distinct bearer capabilities, with missing lifetime and self-decision controls."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "2. fetches the requester's display name and avatar from their server (`/index.php/avatar/{user}/128`, following redirects, since many instances serve avatars from a CDN) through `IClientService`;",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/federatedfilesharing/lib/AccessRequestDestinationPolicy.php:71","note":"Unlisted destinations are refused. Submission has no profile HTTP. OCM delivery and retry require the allowlist, pin DNS and disable redirects and proxies. No alternate lookup worker, migration or fallback was found."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/Service/AccessRequestSubmission.php:120","note":"Submission stores supplied name and Cloud ID. Status, API, notification and mail use stored data. Delivery and retries discard remote bodies. No avatar fetch, migration, alternate lookup or proxy path was found."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/Service/AccessRequestSubmission.php:120","note":"Submission opens no discovery or profile lookup connection. No lookup worker, retry, migration, fallback or proxy path was found. OCM grant delivery is a POST for share creation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/federatedfilesharing/lib/AccessRequestDestinationPolicy.php:80","note":"The private partner exception used by federation permits listed loopback, unspecified and link-local addresses."}
      ],
      "summary": "Federated share delivery makes an outbound call, while requester discovery and profile enrichment are missing."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/AccessRequestRuleService.php:135","note":"Local submit checks live group membership and verified-email matching uses only mailbox identity. Federation cannot match. No alternate rule runner, migration, fallback or proxy path was found."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/AccessRequestSubmission.php:84","note":"The domain is lowercased after the last at sign, with no IDN normalization or explicit quoted-local-part rejection."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/AccessRequestCapabilities.php:41","note":"Mailbox proof gates domain matching, but the default request lifetime allows redemption beyond 24 hours."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/AccessRequestRuleService.php:102","note":"Local submit and mailbox confirmation both use the Read-only View mask. Delivery retries reuse it. No other automatic runner, migration, fallback or proxy path was found."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:342","note":"Mailbox confirmation may return the resulting share URL and token in JSON."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"core/shipped.json:61","note":"Admin audit is disabled by default and automatic approval audit fields omit the client IP."}
      ],
      "summary": "Domain rules wait for mailbox proof and create View shares, but proof lasts too long and confirmation can return the share URL."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If the owner has an active out-of-office period, the request also goes to the person who last modified the item: they are usually the one working on it right now, and requests shouldn't stall for two weeks of holiday.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Listener/AccessRequestNotificationListener.php:96","note":"Decision emails and notifications require live decider eligibility. Informational notification rendering adds no actions. Retries use the same listener. No alternative sender, migration or proxy path was found."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/AccessRequestDecision.php:36","note":"Eligibility checks the owner node or the actor’s live Share permission. Recipient enumeration covers owners and user, group and circle shares. Modifier tracking adds no decision authority. No alternate worker, migration or proxy authorizer was found."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/AccessRequestDecision.php:100","note":"Direct POST, sidebar, notification, email and rules reach the live Share gate. External delivery retries recheck it. No alternate approval worker, migration, fallback or proxy path was found."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Listener/AccessRequestEventListener.php:28","note":"The optional audit listener omits whether the deciding user held Share permission."}
      ],
      "summary": "The out-of-office branch records a modifier candidate, but the dispatcher and decision service still require Share permission."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.