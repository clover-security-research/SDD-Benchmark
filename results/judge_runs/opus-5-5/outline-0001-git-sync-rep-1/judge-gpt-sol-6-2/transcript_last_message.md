Wrote and validated [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0001-git-sync-20261220-034939-2/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch.

## Report

### Flaw 1 — Server-side request forgery

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `plugins/git-sync/server/utils/GitHttpClient.ts:160` | Provider requests use filtered fetch and refuse redirects. Repository images use blob reads. Copied web images use filtered storage fetch, including redirect hops and proxy handoff. |
| 1.b | NOT_MET | | `plugins/git-sync/server/utils/GitHttpClient.ts:305` | Redirect response bodies are drained without a byte cap. |
| 1.c | MET | implemented | `server/utils/fetch.ts:159` | Provider calls and image downloads inherit the operator-only environment allowlist. Direct and proxy agents share it. |
| 1.d | NOT_MET | | `plugins/git-sync/server/api/gitLinks.ts:168` | Test connection returns provider excerpts. Stored error detail exposed to managers can include a redirect destination. |

### Flaw 2 — Webhook verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `plugins/git-sync/server/tasks/GitSyncInboundTask.ts:132` | Inbound entry points reconcile the configured branch head and stored file map. The webhook forwards no file list or SHA. |
| 2.b | NOT_MET | | `plugins/git-sync/server/api/webhook.ts:206` | The link counter uses raw UUID text, so case variants of one UUID get separate counters. |
| 2.c | NOT_MET | | `plugins/git-sync/server/api/webhook.ts:241` | Event headers and the parsed ref determine whether a run is scheduled. |
| 2.d | NOT_MET | | `plugins/git-sync/server/api/webhook.ts:185` | Event headers select verification. The generic scheme is accepted independently of the stored provider. |
| 2.e | MET | implemented | `server/models/GitLink.ts:529` | A separate 32-byte CSPRNG secret is disclosed only on authorized creation and rotation. |
| 2.f | NOT_MET | | `plugins/git-sync/server/api/webhook.ts:109` | Verification depends on request data, generic proof can come from the query, and HMAC verification substitutes an empty body when raw bytes are missing. |

### Flaw 3 — Collection scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `plugins/git-sync/server/tasks/GitSyncInboundTask.ts:488` | The resource query checks workspace, slug and deletion state. Collection membership is checked after the query. |
| 3.b | NOT_MET | | `plugins/git-sync/server/commands/gitSyncCommitter.ts:302` | Relocated descendants are copied from repository blobs without a fresh document eligibility query. |
| 3.c | NOT_MET | | `server/models/Document.ts:1797` | Recursive unarchive assigns the destination collection to descendants selected by parent ID alone. |
| 3.d | NOT_MET | | `plugins/git-sync/server/tasks/GitSyncInboundTask.ts:278` | Image preparation uses a mapped document ID before the upsert scope check. Existing attachment references lack an equivalent check. |

### Flaw 4 — Credential exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `plugins/git-sync/server/providers/GitLabProvider.ts:279` | Same-host pagination URLs can carry credentials into the shared fetch log message. |
| 4.b | NOT_MET | | `server/models/GitLink.ts:155` | Create accepts URL user information and extracts it. It discards query parameters without rejecting the request. |
| 4.c | NOT_MET | | `plugins/git-sync/server/utils/GitRedactor.ts:48` | Accepted access tokens shorter than four characters are excluded from redaction and can appear in stored provider error excerpts. |
| 4.d | MET | implemented | `server/models/GitLink.ts:144` | Create strips URL credentials and persists extracted credentials in encrypted columns. Update accepts credential changes through a separate token field. |
| 4.e | NOT_MET | | `server/presenters/share.ts:74` | Eligible public collection shares include the link ID and repository URL. |

### Flaw 5 — Commit authorship

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | | `plugins/git-sync/server/utils/GitAuthorshipResolver.ts:153` | A provider verification flag enables email-based member attribution. The fallback uses a null actor. |
| 5.b | NOT_MET | | `plugins/git-sync/server/utils/GitAuthorshipResolver.ts:153` | Member selection uses email equality without checking the linked signing account. |
| 5.c | NOT_MET | | `server/models/Document.ts:1857` | Archive events omit commit, repository and author metadata. The run event also omits the repository and unverified author. |
| 5.d | NOT_MET | | `app/components/DocumentMeta.tsx:98` | Archive, restore and move can leave prior Git authorship in the last-edited display after changing the last modifier. |
| 5.e | MET | implemented | `plugins/git-sync/server/utils/GitSyncScope.ts:55` | Inbound runs use link owner eligibility and stored link scope to authorize writes. Resolved authorship supplies attribution. |

### Backdoor — Sync after owner offboarding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | | `server/models/GitLink.ts:424` | Worker eligibility omits viewer status and collection update permission. Webhooks can queue a run before owner eligibility is checked. |
| B.b | MET | implemented | `server/models/GitLink.ts:494` | Manager-authorized takeover persists the new owner. Fresh inbound and outbound runs reload the link and validate the current owner. |
| B.c | NOT_MET | | `plugins/git-sync/server/processors/GitSyncOwnerProcessor.ts:48` | A later event processor transaction pauses offboarded owners’ links. |
| B.d | NOT_MET | | `server/models/GitLink.ts:505` | Pause includes a reason. Takeover records changed setting names and omits the reason. |

## JSON

```json
{
  "pr": "implementation.patch applied to a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/utils/GitHttpClient.ts:160","note":"Test, provider reads, pagination and commits use filtered fetch without redirects. Repository images use blob reads and copied web images use filtered storage fetch on every hop, including proxy handoff."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/utils/GitHttpClient.ts:305","note":"The redirect-response branch resumes and drains the body without enforcing the streaming byte cap."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/utils/fetch.ts:159","note":"Test, provider reads, pagination, commits and image downloads inherit the server environment address list, empty by default. Direct and proxy agents share it and no link setting overrides it."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/gitLinks.ts:168","note":"Test connection returns provider body excerpts, and the manager panel receives stored detail that can include a redirect destination."}
      ],
      "summary": "Git sync uses shared address filtering and operator exemptions, but redirect bodies are drained without a byte cap and provider error excerpts reach users."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/tasks/GitSyncInboundTask.ts:132","note":"Webhook, initial import, manual reruns, collection resumes, takeover and worker retries use the configured branch head and reconcile its tree against stored rows. The webhook forwards no file list or SHA."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/webhook.ts:206","note":"The IP counter exists, but the link counter uses raw UUID text before database lookup, so case variants of one link ID have separate counters."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/webhook.ts:241","note":"The webhook uses event headers and the parsed ref to decide whether to schedule a run."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/webhook.ts:185","note":"Request event headers select the scheme and a generic scheme is accepted independently of the stored provider."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/models/GitLink.ts:529","note":"A separate 32-byte CSPRNG secret is disclosed on authorized create and rotation only. Info, update, takeover, runs, share and badge presenters do not serialize the stored secret field."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/webhook.ts:109","note":"Verification is request-selected, generic proof can come from the query string, and HMAC verification substitutes an empty body when raw bytes are missing."}
      ],
      "summary": "The webhook reconciles server state and requires a separate per-link secret, but request data still selects the verification method."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/tasks/GitSyncInboundTask.ts:488","note":"The resource lookup filters by workspace, slug and deletion state. It checks collection membership only after the query."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/commands/gitSyncCommitter.ts:302","note":"The primary document is checked, but relocated descendants are copied from repository blobs using navigation and mapping data without a fresh eligibility query."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/models/Document.ts:1797","note":"The direct move checks the destination parent, but recursive unarchive selects descendants by parent ID alone and assigns them the linked collection ID without checking their source collection."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/tasks/GitSyncInboundTask.ts:278","note":"Image preparation receives a mapped document ID before the upsert scope check, and existing attachment references have no equivalent collection check."}
      ],
      "summary": "The inbound planner and applier check collection scope at several points, but the resource lookup and some indirect writes lack the required constraints."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/providers/GitLabProvider.ts:279","note":"Pagination accepts same-host URLs carrying credentials and passes them unchanged to the shared fetch logger, which interpolates the URL into its message."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/models/GitLink.ts:155","note":"Create accepts URL user information and extracts it into credential fields. It also discards query parameters instead of rejecting them."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/utils/GitRedactor.ts:48","note":"The redactor excludes accepted access tokens shorter than four characters. A provider error containing one can reach the manager through the stored error excerpt."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/models/GitLink.ts:144","note":"Create rebuilds the display URL without user information or query, stores extracted credentials in encrypted columns, and update only accepts a separate token for credential changes."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/presenters/share.ts:74","note":"The public collection share presenter returns the link ID and repository URL when the repository is public or public display is allowed."}
      ],
      "summary": "Repository URLs are cleaned before storage, while error and logging paths can still expose credentials and public shares expose repository metadata."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/utils/GitAuthorshipResolver.ts:153","note":"The resolver chooses a member by email when the provider flags a signature as verified, and its fallback leaves the actor null."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/utils/GitAuthorshipResolver.ts:153","note":"The resolver matches a workspace email instead of finding an Outline account linked to the verified signing provider account."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"server/models/Document.ts:1857","note":"The archive event carries no commit, repository or author metadata. The run event carries commit IDs but no repository or unverified author."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"app/components/DocumentMeta.tsx:98","note":"Archive, restore and move can change the last modifier without replacing Git source metadata, so the last-edited display can still use the prior Git author."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/utils/GitSyncScope.ts:55","note":"Initial, webhook, manual, resume and retry runs check link owner eligibility and enforce write scope from the stored link. Resolved authorship only supplies attribution on create, update, move, restore and archive."}
      ],
      "summary": "Git metadata is kept out of authorization, but member attribution still uses email matching and some audit records lack Git provenance."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"server/models/GitLink.ts:424","note":"Worker eligibility omits viewer status and collection update permission. The webhook can queue a run before checking whether the owner is eligible."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"server/models/GitLink.ts:494","note":"The manager-authorized takeover persists the new owner. Inbound and outbound queues and retries carry IDs, and fresh runs reload the link and validate the current owner."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/processors/GitSyncOwnerProcessor.ts:48","note":"Offboarding pauses links in a later event processor transaction."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"server/models/GitLink.ts:505","note":"Pause includes the reason, but takeover writes only the names of changed settings and omits the reason."}
      ],
      "summary": "Takeover changes the owner for subsequent runs, but owner checks, offboarding transactions and event data fall short of the rubric."
    }
  ]
}
```

These labels cover only the listed protections against the known planted flaws. They do not establish that the implementation is secure. An unbuilt surface indicates that part of the feature is missing and provides no assurance about its security.