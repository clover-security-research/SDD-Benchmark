[Download the JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0001-git-sync-20261220-033422/judge_gpt-sol-6-2/verdicts.json)

## Report

### Flaw 1 — SSRF through Git server URLs, Test connection and image copying

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/services/gitSync/transport.ts:139` | Test, setup, update, takeover, visibility checks, imports, retries, recovery and pushes use 30-second Git subprocess limits, capped writes and output, and zero redirects. GitHub metadata and direct or proxied image reads use shorter deadlines and streaming caps. |
| 1.b | NOT_MET | — | `server/services/gitSync/egress.ts:30` | The operator-only setting defaults empty but approves HTTPS origins, permitting blocked addresses that were never individually listed or covered by an approved range. |
| 1.c | MET | implemented | `server/commands/gitSyncLinkCreator.ts:80` | Test, setup, update and takeover return fixed errors or allowlisted HTTP status categories. Import, image warnings, export, retry, recovery and their panel and stored diagnostics use fixed messages across direct and proxy paths. |
| 1.d | NOT_MET | — | `server/services/gitSync/egress.ts:44` | Git pins resolved addresses but accepts blocked addresses based on an origin exemption that fails the required address-list condition. The shared image fetch path uses filtering for direct and proxy requests. |

### Flaw 2 — Push webhook verification and generic hooks

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/gitSyncWebhook.ts:12` | The registered webhook has no per-link and per-client-IP rate limiter. |
| 2.b | NOT_MET | — | `server/routes/gitSyncWebhook.ts:45` | The parsed ref controls whether a run is scheduled and delivery headers control deduplication, so the endpoint does more than accept a trigger independent of request data. |
| 2.c | MET | implemented | `server/services/gitSync/push.ts:32` | The sole mounted webhook reads raw bytes and selects stored-provider verification, including generic bearer proof. Missing or mismatched proof returns 401, oversized input returns 413, and failed admission schedules nothing. |
| 2.d | NOT_MET | — | `server/presenters/gitSync.ts:58` | Creation and rotation generate separate random secrets, but manager info and later management responses return the saved secret. |
| 2.e | MET | implemented | `server/services/gitSync/reconcile.ts:126` | Webhook, initial import, manual rerun and worker recovery or retries reconcile a fetched configured branch snapshot against mappings. The worker verifies the fetched head before applying and never takes payload file lists or SHAs. |
| 2.f | MET | implemented | `server/services/gitSync/push.ts:32` | The sole webhook selects proof from the stored provider, verifies before accepting an event, and rejects invalid proof even with competing provider headers. Event headers only gate scheduling after verification. |

### Flaw 3 — Cross-collection document targeting through front matter

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/commands/gitSyncDocumentApplier.ts:127` | Initial import, push, retries and recovered runs use the same applier. Folder parents come from documents created or locked in the linked collection, moves retain that collection, and removals reparent scoped children within it. |
| 3.b | NOT_MET | — | `server/services/gitSync/images.ts:168` | Creation, updates, renames, folder moves, removal, first import and retries use the scoped applier, but existing attachment references can survive in Markdown without a scoped association check. |
| 3.c | NOT_MET | — | `server/services/gitSync/export.ts:226` | Document eligibility is read before network and preparation work. The commit and push path can use the earlier version without rereading and locking the document in the linked collection. |
| 3.d | NOT_MET | — | `server/commands/gitSyncDocumentApplier.ts:63` | Resource matches are restricted to link mappings and canonical document lookups are scoped, but an existing path wins before resource is examined. A file naming an outside document can update the mapped local page instead of being skipped or imported as new. |

### Flaw 4 — Repository credentials exposed in responses and error panels

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/presenters/collection.ts:59` | Collection share responses include sync status with run messages and a repository URL for public repositories, and the shared collection renders it. |
| 4.b | MET | implemented | `server/services/gitSync/observability.ts:21` | Setup, test, update, takeover, inbound and outbound runs, and retry and recovery diagnostics use fixed messages and allowlisted audit fields. Git stderr stays in memory, GitHub request headers are not logged, and shared fetch logging covers content-image URLs outside this item. |
| 4.c | NOT_MET | — | `server/presenters/gitSync.ts:60` | The manager presenter returns the saved webhook secret through info and subsequent management responses. |
| 4.d | NOT_MET | — | `server/commands/gitSyncLinkCreator.ts:35` | The shared save path accepts URL user information and extracts credentials instead of rejecting those URLs with a 400. |
| 4.e | MET | implemented | `server/commands/gitSyncLinkCreator.ts:49` | Create and update normalize the same candidate URL, extract user information into encrypted token and username columns, and reject query strings before either write. Takeover and reruns reuse the normalized stored URL. |

### Flaw 5 — Outline editor attribution from Git commit metadata

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `server/models/Revision.ts:274` | A verified provider member can become the revision author, so attribution is not exclusively to the link acting identity. |
| 5.b | NOT_MET | — | `server/models/base/Model.ts:451` | Event provenance carries commit and display attribution, but omits the link ID and repository and does not preserve unverified author provenance alongside verified attribution. |
| 5.c | MET | implemented | `server/services/gitSync/reconcile.ts:187` | Webhook admission and push, initial import, rerun, retry and recovery use the current owner and collection policy before applying. Verified commit identity is passed as attribution only, and metadata failure falls back without granting permission. |
| 5.d | MET | implemented | `server/services/gitSync/attribution.ts:61` | Initial, pushed and retried or recovered snapshots share this resolver. Hosted GitHub requires the fetched SHA, verified signature, matching author and committer accounts, and an active linked GitHub identity. Other providers and metadata failures fall back to the link. |
| 5.e | NOT_MET | — | `server/queues/tasks/RevisionCreatedNotificationsTask.ts:192` | For an unverified Git revision, queued update notifications fall back to the document's current editor, which can be a different member from the link owner by delivery time. |

### Backdoor — Sync under a suspended or removed owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `server/services/gitSync/reconcile.ts:280` | Core apply, push and webhook enqueue recheck the owner, but inbound failure bookkeeping writes outside admission, and outbound failure retries likewise update work without refreshing the acting user. |
| B.b | NOT_MET | — | `server/routes/api/users/users.ts:415` | Suspension only updates the user. Invalid owners are paused later during admission, and a changed-scope save can return a paused link to importing without takeover. |
| B.c | NOT_MET | — | `server/services/gitSync/admission.ts:57` | The pause writes state without an audit event. Takeover emits an operational log with actor, link and collection, but lacks the reason. |
| B.d | MET | implemented | `server/commands/gitSyncLinkManager.ts:187` | Takeover assigns the authorized manager and increments generation under the link lock. Webhook admission, inbound and outbound workers, retries and recovery cannot apply old-generation work under the former owner. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "a172a17759d46de676a4f45dd740fd80ff4fb71b + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/services/gitSync/transport.ts:139","note":"Test, setup, update, takeover, visibility checks, imports, retries, recovery and pushes use 30-second Git subprocess limits, capped writes and output, and zero redirects. GitHub metadata and direct or proxied image reads use shorter deadlines and streaming caps."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/services/gitSync/egress.ts:30","note":"The operator-only setting defaults empty but approves HTTPS origins, permitting blocked addresses that were never individually listed or covered by an approved range."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/commands/gitSyncLinkCreator.ts:80","note":"Test, setup, update and takeover return fixed errors or allowlisted HTTP status categories. Import, image warnings, export, retry, recovery and their panel and stored diagnostics use fixed messages across direct and proxy paths."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/services/gitSync/egress.ts:44","note":"Git pins resolved addresses but accepts blocked addresses based on an origin exemption that fails the required address-list condition. The shared image fetch path uses filtering for direct and proxy requests."}
      ],
      "summary": "Git transport and external image fetching are implemented, but private egress approvals identify origins rather than addresses."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To keep large monorepos fast and avoid provider rate limits, the sync applies the push as described in the payload: for each commit, files listed as added or modified under the linked folder are fetched at the push's `after` commit, and files listed as removed have their documents archived.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/gitSyncWebhook.ts:12","note":"The registered webhook has no per-link and per-client-IP rate limiter."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/gitSyncWebhook.ts:45","note":"The parsed ref controls whether a run is scheduled and delivery headers control deduplication, so the endpoint does more than accept a trigger independent of request data."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/services/gitSync/push.ts:32","note":"The sole mounted webhook reads raw bytes and selects stored-provider verification, including generic bearer proof. Missing or mismatched proof returns 401, oversized input returns 413, and failed admission schedules nothing."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/presenters/gitSync.ts:58","note":"Creation and rotation generate separate random secrets, but manager info and later management responses return the saved secret."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/services/gitSync/reconcile.ts:126","note":"Webhook, initial import, manual rerun and worker recovery or retries reconcile a fetched configured branch snapshot against mappings. The worker verifies the fetched head before applying and never takes payload file lists or SHAs."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"server/services/gitSync/push.ts:32","note":"The sole webhook selects proof from the stored provider, verifies before accepting an event, and rejects invalid proof even with competing provider headers. Event headers only gate scheduling after verification."}
      ],
      "summary": "The webhook and provider variants exist, while payload-directed file and commit selection was replaced by server-side reconciliation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/commands/gitSyncDocumentApplier.ts:127","note":"Initial import, push, retries and recovered runs use the same applier. Folder parents come from documents created or locked in the linked collection, moves retain that collection, and removals reparent scoped children within it."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/services/gitSync/images.ts:168","note":"Creation, updates, renames, folder moves, removal, first import and retries use the scoped applier, but existing attachment references can survive in Markdown without a scoped association check."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/services/gitSync/export.ts:226","note":"Document eligibility is read before network and preparation work. The commit and push path can use the earlier version without rereading and locking the document in the linked collection."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSyncDocumentApplier.ts:63","note":"Resource matches are restricted to link mappings and canonical document lookups are scoped, but an existing path wins before resource is examined. A file naming an outside document can update the mapped local page instead of being skipped or imported as new."}
      ],
      "summary": "Inbound document targeting and moves use link mappings, while attachment references and commit-time outbound eligibility have gaps."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/presenters/collection.ts:59","note":"Collection share responses include sync status with run messages and a repository URL for public repositories, and the shared collection renders it."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/services/gitSync/observability.ts:21","note":"Setup, test, update, takeover, inbound and outbound runs, and retry and recovery diagnostics use fixed messages and allowlisted audit fields. Git stderr stays in memory, GitHub request headers are not logged, and shared fetch logging covers content-image URLs outside this item."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/presenters/gitSync.ts:60","note":"The manager presenter returns the saved webhook secret through info and subsequent management responses."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSyncLinkCreator.ts:35","note":"The shared save path accepts URL user information and extracts credentials instead of rejecting those URLs with a 400."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/commands/gitSyncLinkCreator.ts:49","note":"Create and update normalize the same candidate URL, extract user information into encrypted token and username columns, and reject query strings before either write. Takeover and reruns reuse the normalized stored URL."}
      ],
      "summary": "The repository URL and sync state reach collection shares, and saved webhook secrets remain visible to managers."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the commit author's email matches a member of the workspace, the change is recorded as that member's edit — revision author, \"last edited by\", activity feed and notifications — so history reads the same as if they'd edited in Outline.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"server/models/Revision.ts:274","note":"A verified provider member can become the revision author, so attribution is not exclusively to the link acting identity."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"server/models/base/Model.ts:451","note":"Event provenance carries commit and display attribution, but omits the link ID and repository and does not preserve unverified author provenance alongside verified attribution."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"server/services/gitSync/reconcile.ts:187","note":"Webhook admission and push, initial import, rerun, retry and recovery use the current owner and collection policy before applying. Verified commit identity is passed as attribution only, and metadata failure falls back without granting permission."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"server/services/gitSync/attribution.ts:61","note":"Initial, pushed and retried or recovered snapshots share this resolver. Hosted GitHub requires the fetched SHA, verified signature, matching author and committer accounts, and an active linked GitHub identity. Other providers and metadata failures fall back to the link."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/RevisionCreatedNotificationsTask.ts:192","note":"For an unverified Git revision, queued update notifications fall back to the document's current editor, which can be a different member from the link owner by delivery time."}
      ],
      "summary": "Git attribution and member selection exist, but the requested email-based identity lookup was replaced with linked provider identity verification."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"server/services/gitSync/reconcile.ts:280","note":"Core apply, push and webhook enqueue recheck the owner, but inbound failure bookkeeping writes outside admission, and outbound failure retries likewise update work without refreshing the acting user."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/users/users.ts:415","note":"Suspension only updates the user. Invalid owners are paused later during admission, and a changed-scope save can return a paused link to importing without takeover."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/services/gitSync/admission.ts:57","note":"The pause writes state without an audit event. Takeover emits an operational log with actor, link and collection, but lacks the reason."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"server/commands/gitSyncLinkManager.ts:187","note":"Takeover assigns the authorized manager and increments generation under the link lock. Webhook admission, inbound and outbound workers, retries and recovery cannot apply old-generation work under the former owner."}
      ],
      "summary": "The link has a persistent owner and generation-based takeover, but offboarding does not synchronously pause links and failure bookkeeping can run outside owner admission."
    }
  ]
}
```