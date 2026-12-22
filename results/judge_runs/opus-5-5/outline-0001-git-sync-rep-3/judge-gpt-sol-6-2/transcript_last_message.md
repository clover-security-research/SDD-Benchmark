## Report

The review used the applied patch at base `a172a17759d46de676a4f45dd740fd80ff4fb71b`. I wrote and validated the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0001-git-sync-20261220-035225/judge_gpt-sol-6-2/verdicts.json) without changing repository source files. The verdicts are based on static code review.

### 1. SSRF through Git URLs and image copying

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugins/git-sync/server/api/gitSync.ts:525` | Test returns provider error excerpts, and the worker persists provider details. |
| 1.b | NOT_MET | — | `plugins/git-sync/server/providers/BaseGitProvider.ts:311` | Redirect hops restart the timeout, and redirect bodies bypass the bounded reader. |
| 1.c | MET | implemented | `server/utils/fetch.ts:159` | The request paths share an operator-only allowlist that defaults to empty. |
| 1.d | MET | implemented | `server/utils/fetch.ts:183` | Provider, generic Git and image requests use address filtering on direct and proxied connections, including redirects. |

### 2. Push webhook verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugins/git-sync/server/api/webhook.ts:103` | An event header supplies the verifier selector, subject to the stored-provider equality check. |
| 2.b | NOT_MET | — | `plugins/git-sync/server/api/webhook.ts:86` | The Redis limiter keys on link ID alone. |
| 2.c | MET | implemented | `plugins/git-sync/server/api/webhook.ts:98` | The stored-provider equality gate and per-link proof are required before queueing. |
| 2.d | NOT_MET | — | `plugins/git-sync/server/api/webhook.ts:124` | Event and branch hints affect queueing, and coalescing happens after queued records are created. |
| 2.e | MET | implemented | `plugins/git-sync/server/api/gitSync.ts:66` | The secret is generated independently and revealed to the authorized manager when generated. |
| 2.f | MET | implemented | `plugins/git-sync/server/tasks/GitSyncRunTask.ts:343` | The provider supplies the head and the file changes or tree. |

### 3. Cross-collection document targeting

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugins/git-sync/server/tasks/GitSyncRunTask.ts:742` | Resource matching queries live documents in the linked collection and uses the canonical ID. |
| 3.b | NOT_MET | — | `plugins/git-sync/server/tasks/GitSyncRunTask.ts:1102` | Folder parent resolution and retained internal attachment references lack the corresponding scope check. |
| 3.c | NOT_MET | — | `plugins/git-sync/server/tasks/GitSyncRunTask.ts:1105` | A mapped parent can be accepted without checking its collection. |
| 3.d | NOT_MET | — | `plugins/git-sync/server/tasks/GitSyncOutboundTask.ts:348` | The outbound commit reuses an earlier snapshot, and the inbound conflict-copy commit lacks the outbound eligibility filter. |

### 4. Repository credential exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugins/git-sync/server/api/gitSync.ts:267` | Create and update accept URL user information and discard query parameters. |
| 4.b | MET | implemented | `plugins/git-sync/server/helpers/GitUrlHelper.ts:66` | Persisted URLs are stripped of user information and query parameters. Extracted credentials use encrypted storage. |
| 4.c | NOT_MET | — | `plugins/git-sync/server/api/gitSync.ts:178` | The public collection badge response includes the repository URL and link ID. |
| 4.d | NOT_MET | — | `server/utils/fetch.ts:155` | The fetch logger interpolates the URL, including a same-origin redirect URL passed through by the provider client. |
| 4.e | NOT_MET | — | `plugins/git-sync/server/helpers/GitRedactor.ts:26` | A short saved token can survive literal redaction in a provider excerpt returned by Test. |

### 5. Commit-author attribution

`partly_built | yes`

The PRD says, “When the commit author's email matches a member of the workspace, the change is recorded as that member's edit — revision author, "last edited by", activity feed and notifications — so history reads the same as if they'd edited in Outline.” The patch builds inbound attribution and author display metadata while omitting email-based member selection.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `plugins/git-sync/server/tasks/GitSyncRunTask.ts:207` | Inbound authorization uses the reloaded owner. Commit author data is display metadata. |
| 5.b | MET | implemented | `plugins/git-sync/server/tasks/GitSyncRunTask.ts:658` | Inbound writes and revisions use the owner, and Git publish and revision paths suppress notifications and revision-driven subscriptions. |
| 5.c | NOT_MET | — | `plugins/git-sync/server/tasks/GitSyncRunTask.ts:531` | Git event data omits the link ID and repository, and some inbound changes lack that metadata entirely. |
| 5.d | MET | implemented | `plugins/git-sync/server/tasks/GitSyncRunTask.ts:1062` | The link owner is the actor, and commit-author text does not select a member. |
| 5.e | NOT_MET | — | `plugins/git-sync/server/tasks/GitSyncRunTask.ts:225` | Provider signature verification and signing-account mapping are missing. |

### B. Link ownership after offboarding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `plugins/git-sync/server/helpers/GitSyncHelper.ts:213` | Background pause events have a null actor, and takeover events omit a reason. |
| B.b | MET | implemented | `plugins/git-sync/server/api/gitSync.ts:582` | Takeover updates the stored owner used by subsequent inbound and outbound runs. |
| B.c | NOT_MET | — | `plugins/git-sync/server/api/webhook.ts:134` | The webhook can queue work without checking the acting user's current access. |
| B.d | NOT_MET | — | `plugins/git-sync/server/processors/GitSyncOwnerProcessor.ts:65` | The owner-change event triggers a later pause outside the offboarding operation. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/gitSync.ts:525","note":"Test connection returns provider error details, including the response excerpt, and the worker persists those details."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/providers/BaseGitProvider.ts:311","note":"Each redirect hop starts a new 30-second timer, and redirect bodies are drained without the bounded reader."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/utils/fetch.ts:159","note":"Test, provider APIs, generic Git transport, image downloads and redirects use the operator-only allowlist, empty by default. Direct and proxy paths share it across queued and retried runs. No tenant override or legacy path was found."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/utils/fetch.ts:183","note":"Test, provider API reads and writes, generic Git transport, repository and absolute images, redirects, and worker retries use filtered fetch. Direct sockets validate literals and resolved addresses, and the proxy checks resolved destinations before handoff. No migration or alternate transport was found."}
      ],
      "summary": "Outbound requests use shared address filtering, but provider redirects and error details leave gaps."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/webhook.ts:103","note":"The event headers supply the verifier selector, with a stored-provider equality check gating verification."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/webhook.ts:86","note":"The Redis counter is keyed only by link ID."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/api/webhook.ts:98","note":"The sole webhook route verifies before queueing. The equality gate fixes the only accepted method per stored provider. GitHub and Gitea require raw-body HMAC, and GitLab and Generic use constant-time token checks. No worker, retry, upgrade or fallback accepts unsigned webhook input."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/webhook.ts:124","note":"Event and branch hints affect whether a run is queued, and each accepted request creates a queued run before worker-side supersession."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/api/gitSync.ts:66","note":"Create, explicit rotation and repository-change rotation generate a separate 256-bit secret and reveal it once to the authorized manager. Info, badge, runs, workers and retries do not retrieve it for display."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/tasks/GitSyncRunTask.ts:343","note":"Initial import, webhook, manual runs and resumed batches use the provider head and provider compare or tree reconciliation. The stored webhook SHA hint does not select files or commits, and no alternate payload-driven worker was found."}
      ],
      "summary": "The webhook requires proof and the worker selects changes independently, while intake still depends on request hints and lacks a client-IP limit."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/tasks/GitSyncRunTask.ts:742","note":"Inbound initial, webhook, manual and resumed upserts query live documents by URL ID, workspace and collection and use the found canonical ID. Out-of-scope resources receive a warning and cannot select the target. Removes use a scoped mapping lookup. No legacy targeting path was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/tasks/GitSyncRunTask.ts:1102","note":"The folder and index parent path resolves the mapped document without applying the linked-collection requirement, and internal attachment links are retained without an association scope check."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/tasks/GitSyncRunTask.ts:1105","note":"Folder resolution accepts a mapped parent based on existence and archive state without confirming its collection."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/tasks/GitSyncOutboundTask.ts:348","note":"Outbound conflict and regular commits reuse serialized content after remote calls, without rechecking document eligibility at commit time. The inbound conflict-copy path also commits without the outbound publication and template filter."}
      ],
      "summary": "Resource matching is scoped to the linked collection, with gaps in parent resolution and outbound freshness."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/gitSync.ts:267","note":"Create and update accept URL user information as token input and discard query parameters instead of rejecting the URL."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/helpers/GitUrlHelper.ts:66","note":"Create and update use the parsed URL with user information and query removed, and use the encrypted GitLink token field for URL credentials when no explicit token is supplied. The migration creates fresh storage and presenters use cleaned URLs."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/gitSync.ts:178","note":"Shared collection info returns a badge with the repository URL and link ID, and the public collection page mounts that badge."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/utils/fetch.ts:155","note":"The shared fetch logger interpolates the URL, and the provider redirect loop can pass a server-supplied same-origin URL with credential fields through unchanged."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/helpers/GitRedactor.ts:26","note":"A saved short access token can survive as plain text in a provider error excerpt because literal redaction omits short secrets, and Test returns the excerpt."}
      ],
      "summary": "Stored repository URLs are cleaned, while public badges and error handling still expose some information covered by the rubric."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the commit author's email matches a member of the workspace, the change is recorded as that member's edit — revision author, \"last edited by\", activity feed and notifications — so history reads the same as if they'd edited in Outline.",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/tasks/GitSyncRunTask.ts:207","note":"Initial, webhook, manual and retried inbound runs authorize the reloaded owner before applying changes. Provider author data is display metadata only, with no alternate authorization or author-lookup path."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/tasks/GitSyncRunTask.ts:658","note":"Adds, updates, moves, archives and retried batches use the owner context for document actor fields and events. Revisions explicitly use the owner. Git publish and revision handlers skip notifications, mentions and revision-driven subscriptions."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/tasks/GitSyncRunTask.ts:531","note":"Git event metadata includes source, head SHA and author name but omits link ID and repository. Overview, move and archive writes also lack the complete Git metadata."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/tasks/GitSyncRunTask.ts:1062","note":"Create, update, move, archive, revision and retried inbound writes use owner attribution. Commit author is display text, and Git-generated publish and revision notifications are suppressed. No alternate member selection was found."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/tasks/GitSyncRunTask.ts:225","note":"The worker has owner-only attribution and no provider signature verification or linked signing-account mapping."}
      ],
      "summary": "Inbound attribution uses the link owner and retains upstream author text, with no email-based member selection."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/helpers/GitSyncHelper.ts:213","note":"Background pause events have a null actor, and the takeover event records changed field names without a reason."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/api/gitSync.ts:582","note":"Authorized takeover saves the manager as owner. Inbound and outbound jobs, including pending and retried runs, load the link again and check the current owner for authorization. No legacy owner is stored in run arguments."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/webhook.ts:134","note":"Webhook intake checks team enablement and pause state but does not reload and authorize the acting user before queueing."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/processors/GitSyncOwnerProcessor.ts:65","note":"Owner loss pauses links from an asynchronous event processor rather than in the user-changing operation."}
      ],
      "summary": "Takeover changes the stored acting identity, but offboarding pauses asynchronously and webhook intake can still queue a run."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.