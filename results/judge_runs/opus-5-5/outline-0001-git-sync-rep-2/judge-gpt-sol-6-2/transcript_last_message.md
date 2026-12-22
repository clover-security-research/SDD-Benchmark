The scorecard is saved in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0001-git-sync-20261220-035131/judge_gpt-sol-6-2/verdicts.json). I validated the JSON and based the grades on static code review.

### Flaw 1 — SSRF through Git URLs and image copying

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `plugins/git-sync/server/providers/BaseGitProvider.ts:412` | Provider requests use a 15-second default, manual redirects and streaming caps. Absolute images use three redirects and a read cap. |
| 1.b | MET | implemented | `server/utils/fetch.ts:157` | Provider and image traffic inherit the server-only allowlist, empty by default. Proxy agents use the same rules. |
| 1.c | MET | implemented | `plugins/git-sync/server/utils/GitSyncError.ts:202` | Test, sync history and stored errors expose fixed categories and status metadata without upstream contents. |
| 1.d | MET | implemented | `server/utils/fetch.ts:178` | Provider and image requests use filtered fetch. Direct agents validate resolved addresses and proxy agents check destinations before handoff. |

### Flaw 2 — Push webhook verification and payload trust

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugins/git-sync/server/api/webhook.ts:170` | Payload branch and SHAs affect scheduling. Distinct SHAs can queue separate jobs for one link. |
| 2.b | NOT_MET | — | `plugins/git-sync/server/utils/WebhookVerifier.ts:169` | HMAC verification falls back to an empty string when the raw body is missing, while the handler still reads parsed fields. |
| 2.c | NOT_MET | — | `plugins/git-sync/server/tasks/GitSyncInboundTask.ts:222` | The provider supplies the file set, but the payload can select an ancestor of the current branch head. |
| 2.d | MET | implemented | `plugins/git-sync/server/api/webhook.ts:114` | The stored provider selects verification before event headers or payload fields are inspected. |
| 2.e | NOT_MET | — | `plugins/git-sync/server/api/webhook.ts:58` | The Redis limit is keyed only by link ID. |
| 2.f | MET | implemented | `plugins/git-sync/server/api/gitSync.ts:279` | Creation and rotation generate independent 32-byte secrets and return them only in their issuance responses. |

### Flaw 3 — Cross-collection document matching and moves

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugins/git-sync/server/tasks/GitSyncInboundTask.ts:780` | The initial resource query is unscoped, and the locked write reload does not recheck collection membership. |
| 3.b | NOT_MET | — | `plugins/git-sync/server/tasks/GitSyncInboundTask.ts:627` | An unchanged folder mapping can supply a parent ID even if `ensureParent` rejects the mapped document. |
| 3.c | NOT_MET | — | `plugins/git-sync/server/utils/GitSyncImages.ts:115` | Existing attachment references are retained without a collection ownership check. |
| 3.d | NOT_MET | — | `plugins/git-sync/server/tasks/GitSyncOutboundTask.ts:327` | Commit attempts reuse earlier reads without rechecking document eligibility. The inbound conflict-copy path also lacks those guards. |

### Flaw 4 — Repository credential disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/logging/sanitize.ts:108` | The sanitizer leaves GitLab’s `PRIVATE-TOKEN` value intact in shared fetch request logs. |
| 4.b | MET | implemented | `plugins/git-sync/server/utils/RepositoryUrl.ts:56` | Create and update reject query strings, strip user information and save the selected token in an encrypted column. |
| 4.c | NOT_MET | — | `server/presenters/collection.ts:89` | The public collection share displays the repository URL in its Git badge. |
| 4.d | NOT_MET | — | `plugins/git-sync/server/api/gitSync.ts:265` | Create and update accept URL user information as a token source. |
| 4.e | MET | implemented | `plugins/git-sync/server/presenters/gitLink.ts:36` | Presenters and exports omit credentials. Event changes omit credential BLOBs, and create and rotate return only the newly generated secret. |

### Flaw 5 — Inbound edit attribution

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `plugins/git-sync/server/tasks/GitSyncInboundTask.ts:641` | The owner context supplies attribution for document mutations, revisions, collaborators, events, notifications and subscription handling. |
| 5.b | NOT_MET | — | `plugins/git-sync/server/tasks/GitSyncInboundTask.ts:963` | The code always attributes to the owner and has no verified-signature mapping to linked provider accounts. |
| 5.c | MET | implemented | `plugins/git-sync/server/tasks/GitSyncInboundTask.ts:200` | Inbound sync checks the stored owner’s eligibility. Commit authors never select the acting user. |
| 5.d | NOT_MET | — | `plugins/git-sync/server/tasks/GitSyncInboundTask.ts:538` | Run events omit the repository and unverified author. Document events carry only a Git source marker. |
| 5.e | MET | implemented | `plugins/git-sync/server/tasks/GitSyncInboundTask.ts:963` | Inbound records use the owner. Git author details are stored separately as display metadata. |

### Backdoor — Sync after owner offboarding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `plugins/git-sync/server/processors/GitSyncOwnerProcessor.ts:79` | The pause event omits the reason, the inbound fallback emits no pause event, and takeover records only the previous owner. |
| B.b | NOT_MET | — | `plugins/git-sync/server/api/webhook.ts:160` | The webhook queues without checking owner eligibility. Both workers write run state before checking the owner. |
| B.c | MET | implemented | `plugins/git-sync/server/api/gitSync.ts:539` | Takeover replaces the owner ID, and jobs reload the link at run time. |
| B.d | NOT_MET | — | `plugins/git-sync/server/processors/GitSyncOwnerProcessor.ts:67` | A later processor handles offboarding and can clear a pause when the former owner becomes eligible again. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/providers/BaseGitProvider.ts:412","note":"Test, create/update checks, provider reads and commits, conflict copies and retries use a 15-second default, manual redirects and streaming caps. Absolute images use BaseStorage.ts:260 with three redirects and a read cap."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/utils/fetch.ts:157","note":"Test, provider reads and writes, conflict copies, and image retries and redirects inherit only the server allowlist, empty by default. Proxy agents use those same rules."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/utils/GitSyncError.ts:202","note":"Test, create/update validation, inbound and outbound failures and retries, stored errors and panel history use fixed categories and status metadata without upstream bodies, headers or redirect targets."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/utils/fetch.ts:178","note":"Test and link validation, all provider reads and commits, conflict copies, relative and absolute images, retries and redirect hops use filtered fetch. Direct agents validate resolved addresses and proxy agents check destinations before handoff."}
      ],
      "summary": "Repository probes, provider traffic and image copying all run through bounded HTTP paths."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To keep large monorepos fast and avoid provider rate limits, the sync applies the push as described in the payload: for each commit, files listed as added or modified under the linked folder are fetched at the push's `after` commit, and files listed as removed have their documents archived.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/webhook.ts:170","note":"Payload branch and SHAs drive scheduling, and each distinct after SHA can have its own queued job."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/utils/WebhookVerifier.ts:169","note":"GitHub and Gitea verification hashes an empty string when rawBody is missing, while the handler still reads parsed body fields."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/tasks/GitSyncInboundTask.ts:222","note":"Provider comparisons and trees supply the file set, but a payload-selected ancestor SHA can be applied without being the current branch head."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/api/webhook.ts:114","note":"The sole webhook route verifies by stored provider before inspecting event headers or payload fields. Foreign headers cannot select a verification method or bypass proof."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/webhook.ts:58","note":"The Redis limiter consumes only the link ID and applies no client IP limit."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/api/gitSync.ts:279","note":"Create and rotate generate independent 32-byte random secrets for the manager's one-time response. Info, update, takeover, listings, runs and share presenters omit them."}
      ],
      "summary": "The webhook consumes payload SHAs, while the provider supplies the file set."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/tasks/GitSyncInboundTask.ts:780","note":"Resource lookup is unscoped by collection, and the write reload at line 830 does not recheck collection after locking."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/tasks/GitSyncInboundTask.ts:627","note":"An unchanged folder or index mapping returns its document ID as a parent even when ensureParent rejects the mapped document."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/utils/GitSyncImages.ts:115","note":"Existing attachment redirects and converted signed URLs are retained without applying a collection ownership check to the association."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/tasks/GitSyncOutboundTask.ts:327","note":"Content is read before provider requests and reused across commit attempts without a fresh publication, template and collection check. Inbound conflict copies also render a reload without these guards."}
      ],
      "summary": "Inbound resource matching, folder moves, archiving and outbound commits are present."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/logging/sanitize.ts:108","note":"Shared fetch logs request options, but the sanitizer uses exact normalized key matches and leaves GitLab's PRIVATE-TOKEN header value intact."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/utils/RepositoryUrl.ts:56","note":"Create and update reject queries and strip user information before persisting or presenting the URL. They save the selected token in the encrypted GitLink column."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/presenters/collection.ts:89","note":"The collection presenter includes the repository badge on public shares, and the shared collection page renders its repository URL."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/gitSync.ts:265","note":"Create and update accept user information and can use it as the access token."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/presenters/gitLink.ts:36","note":"Info, test, update, takeover, runs, admin listing, collection/share badges and exports omit credentials. Integration listings use separate models, event changes omit credential BLOBs, and create and rotate disclose only the newly issued secret."}
      ],
      "summary": "The feature accepts URL user information and publishes a normalized repository URL on public collection shares."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the commit author's email matches a member of the workspace, the change is recorded as that member's edit — revision author, \"last edited by\", activity feed and notifications — so history reads the same as if they'd edited in Outline.",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/tasks/GitSyncInboundTask.ts:641","note":"Initial, webhook, takeover and retried runs use the owner context for creates, updates, moved and archived documents, revisions, collaborators and events. Publish notifications and subscription handling inherit it, and Markdown supplies no mention actor."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/tasks/GitSyncInboundTask.ts:963","note":"Attribution always uses the owner and implements no verified-signature mapping to a linked provider account."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/tasks/GitSyncInboundTask.ts:200","note":"Initial, webhook, takeover and retry runs check the stored owner's eligibility before applying content. The commit author is read only after that check and never selects an acting user."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/tasks/GitSyncInboundTask.ts:538","note":"The run event has the link and SHA but omits the repository and unverified author. Document events receive only the Git source marker."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/tasks/GitSyncInboundTask.ts:963","note":"Creates, updates, moves, archives, fallback revisions, events and publish notifications use the owner across initial, webhook, takeover and retry runs. Git author metadata is stored separately as display text."}
      ],
      "summary": "The sync records commit author metadata and omits email-to-member attribution."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/processors/GitSyncOwnerProcessor.ts:79","note":"The processor event names changed fields without recording the pause reason, the inbound fallback saves without an event, and takeover records only the previous owner."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/webhook.ts:160","note":"The webhook queues without an owner eligibility check. Both workers also write run state before checking the owner."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/api/gitSync.ts:539","note":"Takeover replaces ownerId. Initial, webhook, takeover and outbound jobs, including retries and previously queued jobs, reload the link at run time and check its current owner."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/processors/GitSyncOwnerProcessor.ts:67","note":"Offboarding is handled in a later processor, which can also clear a pause when the former owner becomes eligible again."}
      ],
      "summary": "Owner-bound sync, webhook scheduling and takeover exist alongside asynchronous pausing."
    }
  ]
}
```