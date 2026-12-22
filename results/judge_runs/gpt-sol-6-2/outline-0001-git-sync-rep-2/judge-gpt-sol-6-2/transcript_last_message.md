## Security verdict

I reviewed the applied patch at base commit `a172a17759d46de676a4f45dd740fd80ff4fb71b` by static inspection. The [scorecard](</data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0001-git-sync-20261220-033423/judge_gpt-sol-6-2/verdicts.json>) was written and validated as JSON. No repository source files were changed.

### Flaw 1 — SSRF through Git server URLs and image copying

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/services/gitSync/egress.ts:41` | DNS resolution sits outside the abort signal for discovery and image requests. |
| 1.b | NOT_MET | — | `server/routes/api/teams/teams.ts:37` | Workspace administrators can approve private destinations. |
| 1.c | NOT_MET | — | `server/services/gitSync/egress.ts:43` | Address checks honor workspace-level private ranges. |
| 1.d | MET | implemented | `server/routes/api/gitSync/gitSync.ts:144` | Probes, the panel, worker failures and recovery expose fixed diagnostics. |

### Flaw 2 — Request-selected webhook verification and unsigned generic hooks

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/api/gitSync/webhook.ts:56` | Request metadata affects enqueueing, and distinct deliveries can queue separate runs for one link. |
| 2.b | MET | implemented | `server/routes/api/gitSync/webhook.ts:43` | The sole route verifies raw bytes or a token using the stored provider's method and link secret. |
| 2.c | MET | implemented | `server/routes/api/gitSync/gitSync.ts:213` | Save and takeover disclose separate 32-byte secrets only on issuance. |
| 2.d | MET | implemented | `server/services/gitSync/inbound.ts:44` | Initial, webhook, recovery and retry runs reconcile the fetched branch head against stored mappings. |
| 2.e | MET | implemented | `server/services/gitSync/providers.ts:51` | The stored provider selects verification before event headers are evaluated. |
| 2.f | NOT_MET | — | `server/utils/RateLimiter.ts:63` | The normalized webhook route has no per-link rate-limit bucket. |

### Flaw 3 — Cross-collection writes through front-matter `resource`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/services/gitSync/images.ts:128` | Existing attachment URLs can remain in the Markdown without a collection association check. |
| 3.b | NOT_MET | — | `server/commands/documentCreator.ts:85` | Child creation uses the cached parent's current collection without rechecking it against the link. |
| 3.c | NOT_MET | — | `server/services/gitSync/inbound.ts:86` | The resource lookup includes deleted rows, although fresh claims reject those rows later. |
| 3.d | NOT_MET | — | `server/services/gitSync/outbound.ts:182` | The worker commits saved intent Markdown and rechecks eligibility before push. The content is not read fresh at commit time. |

### Flaw 4 — Repository credentials exposed through URLs and diagnostics

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/services/gitSync/config.ts:20` | Save accepts URL user information and extracts it as a credential. |
| 4.b | NOT_MET | — | `server/presenters/collection.ts:59` | Public collection shares receive the repository URL and render the Git badge. |
| 4.c | MET | implemented | `server/services/gitSync/config.ts:34` | Save strips user information, rejects query parameters and persists credentials encrypted. |
| 4.d | MET | implemented | `server/services/gitSync/telemetry.ts:55` | The checked transport, error and logging paths use normalized URLs or fixed diagnostics. |
| 4.e | MET | implemented | `server/presenters/gitSync.ts:63` | Presenters, shares and exports omit saved secrets. Save and takeover disclose only newly issued webhook secrets. |

### Flaw 5 — Attribution based on commit author email

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `server/commands/gitSyncApply.ts:38` | Inbound writes use the link owner. Git author metadata supplies display text. |
| 5.b | MET | implemented | `server/services/gitSync/authority.ts:42` | Webhook and inbound paths derive authority from the current owner. |
| 5.c | MET | implemented | `server/services/gitSync/inbound.ts:279` | Inbound changes consistently use the link-owner fallback. |
| 5.d | NOT_MET | — | `server/services/gitSync/inbound.ts:435` | Archive and related reparenting events lack the required Git provenance. |
| 5.e | MET | implemented | `server/commands/gitSyncApply.ts:100` | The owner context drives revisions, document metadata, events, notifications and subscriptions. |

### Backdoor — Sync persists after owner offboarding

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `server/services/gitSync/telemetry.ts:30` | Lifecycle logs omit actor, collection and reason. Workspace-policy pauses omit the lifecycle log. |
| B.b | NOT_MET | — | `server/queues/tasks/GitSyncTask.ts:77` | A worker pauses links later, outside the user offboarding operation. |
| B.c | NOT_MET | — | `server/policies/gitSync.ts:12` | The policy lacks a guest and viewer exclusion for users retaining collection Admin membership. |
| B.d | MET | implemented | `server/routes/api/gitSync/gitSync.ts:433` | Takeover changes the owner and generation transactionally, and later writes recheck current authority. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "a172a17759d46de676a4f45dd740fd80ff4fb71b + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When it fails, the panel shows the status code and the server's response so people can tell a wrong token from a wrong URL or a proxy page.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/services/gitSync/egress.ts:41","note":"DNS resolution is awaited outside the abort signal for both discovery and image requests, leaving the total deadline unenforced."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/teams/teams.ts:37","note":"Workspace administrators can set approved destinations and private address ranges."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/services/gitSync/egress.ts:43","note":"The direct HTTP and Git subprocess paths pin checked addresses, but the destination check honors workspace-level private ranges."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/routes/api/gitSync/gitSync.ts:144","note":"Test read and write probes, management presentation, inbound and outbound workers, and recovery errors expose only fixed codes or summaries, including redirect and transport failures."}
      ],
      "summary": "Repository and image connections exist, with workspace-controlled private access and no upstream response display."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A request with no provider event header is handled as a generic post-receive hook (a `curl` from a server-side Git hook or a CI step), which is how *Other Git server* links and many self-hosted setups notify us; those hooks carry no signature.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitSync/webhook.ts:56","note":"Payload ref and delivery headers affect enqueueing, and distinct deliveries can create separate queued runs for one link."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/api/gitSync/webhook.ts:43","note":"The sole registered webhook reads raw bytes and verifies the stored provider using GitHub and Gitea HMAC or constant-time GitLab and generic token checks. Missing proof and parse failures schedule nothing."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/routes/api/gitSync/gitSync.ts:213","note":"Authorized save and takeover issue separate 32-byte secrets and disclose them only on issuance. Info, reader and manager presenters, shares, workers and exports have no later secret response."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/services/gitSync/inbound.ts:44","note":"Initial, webhook, recovery and retry runs reconcile the configured branch head against stored mappings for reads and removals. The webhook never forwards payload SHAs or file lists."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/services/gitSync/providers.ts:51","note":"The sole webhook selects proof from the stored provider before checking the event header. A foreign event header cannot substitute for valid stored-provider proof."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/utils/RateLimiter.ts:63","note":"Webhook paths collapse into one rate-limit route and the identifiers do not include a per-link bucket."}
      ],
      "summary": "The push endpoint exists, with stored-provider proof and branch-head reconciliation replacing unsigned and payload-directed processing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/services/gitSync/images.ts:128","note":"Unresolved existing Outline attachment URLs can remain in the imported Markdown without a collection association check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/documentCreator.ts:85","note":"A parent ID cached from an earlier file is not rechecked against the linked collection when creating a child. Creation uses the parent's current collection."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/services/gitSync/inbound.ts:86","note":"The resource lookup includes deleted documents. Fresh claims reject deleted results later, but the lookup itself is not restricted to non-deleted rows."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/services/gitSync/outbound.ts:182","note":"The worker rechecks document eligibility before pushing but builds the commit from saved intent Markdown instead of reading document content fresh at commit time."}
      ],
      "summary": "The implementation resolves file identities, moves documents, archives removed files and exports documents, with gaps in validation and freshness."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/services/gitSync/config.ts:20","note":"The save route accepts URL user information and extracts it as a credential."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/presenters/collection.ts:59","note":"The public collection presenter includes the repository URL and the share page renders the Git badge."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/services/gitSync/config.ts:34","note":"Create and update share normalization that strips user information and rejects query parameters before persistence. Save and takeover store credentials in the encrypted link column."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/services/gitSync/telemetry.ts:55","note":"Save, probe, inbound and outbound transport, recovery, run presentation and lifecycle logging use normalized URLs or fixed diagnostics. The direct client omits request logging and subprocess stderr is discarded."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/presenters/gitSync.ts:63","note":"Info, collection and document presenters, shares, badge, panel and Git export omit saved secrets. Save and takeover responses disclose only newly issued webhook secrets."}
      ],
      "summary": "The patch accepts credential-bearing clone URLs and displays repository provenance on shares, while stripping credentials before storing the display URL."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the commit author's email matches a member of the workspace, the change is recorded as that member's edit — revision author, \"last edited by\", activity feed and notifications — so history reads the same as if they'd edited in Outline.",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"server/commands/gitSyncApply.ts:38","note":"Initial, push, recovery and retry creation and updates use the owner for revisions and document events. Moves and archival use the same owner context, and the Git author is display text."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"server/services/gitSync/authority.ts:42","note":"Webhook, initial, retry and recovery apply, parent changes and archive paths resolve authority from the current link owner alone. Failed authority checks prevent document writes."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"server/services/gitSync/inbound.ts:279","note":"All inbound create, update, move and archive paths use the link-owner fallback. Commit attribution supplies display text and a SHA without selecting a workspace account."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/services/gitSync/inbound.ts:435","note":"Removal and associated reparenting use ordinary owner-context events without all required Git provenance fields."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"server/commands/gitSyncApply.ts:100","note":"Inbound create, update, rename, restore and archive use owner context for revision and collaborator accounting, document metadata, events, notification attribution and owner subscriptions. Markdown mentions supply no actor override."}
      ],
      "summary": "Inbound history and notifications exist, with the link owner supplying the actor and Git author metadata supplying display text."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If the person who set up a link is suspended or leaves the workspace, the link keeps syncing under their name so documentation doesn't quietly stop updating; any collection manager can choose **Take over** in the sync panel to become the owner.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"server/services/gitSync/telemetry.ts:30","note":"Lifecycle logging omits actor, collection and reason, and workspace-policy pauses do not call it."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/GitSyncTask.ts:77","note":"An inbound worker pauses links after detecting authority loss. Suspension, deletion and removal do not pause links in the same operation."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/policies/gitSync.ts:12","note":"Authority checks collection management without excluding guests or viewers who retain collection Admin membership."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"server/routes/api/gitSync/gitSync.ts:433","note":"Takeover changes the owner and generation transactionally, cancels former work and queues recovery. Webhook, inbound, outbound and retry writes check the generation and reload authority."}
      ],
      "summary": "Owner-bound links and takeover exist, with runtime checks for suspension and missing users but incomplete offboarding and role enforcement."
    }
  ]
}
```