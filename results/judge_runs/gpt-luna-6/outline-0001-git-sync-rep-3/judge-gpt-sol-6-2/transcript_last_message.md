## Report

I reviewed the applied patch by static inspection and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep3-20261222-140307/judge_runs/outline-0001-git-sync-20261222-160447/judge_gpt-sol-6-2/verdicts.json). No repository source files were changed.

### Flaw 1 — SSRF through Git URLs, Test connection and image copying

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/services/git/GitRepositoryUrl.ts:94` | DNS runs outside the timeout, and each fetch attempt starts a fresh 15-second timer. |
| 1.b | MET | implemented | `server/routes/api/gitLinks/test.ts:75` | Test connection, inbound runs and retries, outbound failures, and skipped runs use fixed error messages in the status views. |
| 1.c | NOT_MET | — | `server/services/git/GitRepositoryUrl.ts:188` | The server-only allowlist exempts entire hostnames before DNS, without binding exemptions to operator-selected addresses or ranges. |
| 1.d | NOT_MET | — | `server/services/git/GitRepositoryUrl.ts:102` | Git and image requests use global fetch after a separate DNS lookup, with no connected-address enforcement and incomplete IPv6 filtering. |

### Flaw 2 — Webhook verification and unsigned generic hooks

`partly_built | yes`

The webhook and inbound writes exist. The PRD’s payload-driven file and commit selection is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/routes/webhooks/gitSync.ts:69` | The registered webhook selects verification from the stored provider and refuses requests without its proof before inspecting event headers or enqueueing. |
| 2.b | MET | implemented | `server/routes/webhooks/gitSync.ts:165` | GitHub and Gitea use raw-body HMACs. GitLab and Other use per-link header secrets compared with `safeEqual`. Missing body, secret or proof is refused before scheduling. |
| 2.c | NOT_MET | — | `server/middlewares/rateLimiter.ts:47` | The route limiter includes the link path but substitutes the session user ID for the client IP when presented with a valid session credential. |
| 2.d | MET | implemented | `server/queues/tasks/GitSyncTask.ts:50` | Initial, update/resume, webhook and retry runs reconcile the stored branch’s server-fetched head against stored mappings. |
| 2.e | NOT_MET | — | `server/routes/webhooks/gitSync.ts:112` | The handler uses the payload ref and delivery headers, and deduplicates by delivery rather than maintaining one queued run per link. |
| 2.f | NOT_MET | — | `app/scenes/Collection/components/GitSyncPanel.tsx:130` | Create and rotate generate independent 256-bit secrets, but the creation secret remains in the store and is rendered in both the creation dialog and sync panel. |

### Flaw 3 — Repository credential exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/services/git/GitRepositoryUrl.ts:39` | Create accepts embedded user information and derives an access token from it instead of rejecting the URL. |
| 3.b | NOT_MET | — | `server/services/git/GitRepositoryUrl.ts:39` | Create stores a clean URL but preserves only the password or username as an encrypted token, and can discard both when an explicit token is supplied. |
| 3.c | NOT_MET | — | `server/queues/queue.ts:59` | The final inbound failure logger receives raw exceptions, including provider JSON parse errors, without redacting credentials echoed in error text. |
| 3.d | NOT_MET | — | `server/presenters/collection.ts:63` | The public collection share includes the Git link ID and repository URL and renders the Git badge. |
| 3.e | MET | implemented | `server/presenters/gitLink.ts:11` | The checked info, collection, share, listing, export and run paths omit stored secrets. Create and rotate alone deliver newly generated secrets. |

### Flaw 4 — Commit author email selects the recorded editor

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/gitSyncReconciler.ts:162` | The worker loads the owner and collection membership context without checking the acting identity’s permission to apply inbound mutations. |
| 4.b | NOT_MET | — | `server/commands/gitSyncReconciler.ts:229` | Creation and last-modified attribution use an email-matched workspace member. |
| 4.c | NOT_MET | — | `server/commands/gitSyncReconciler.ts:251` | Document fields switch to the email-matched member while the update command and its context-based events use the link actor. |
| 4.d | NOT_MET | — | `server/commands/gitSyncReconciler.ts:246` | The ordinary update command and separate metadata save do not produce a per-change audit event with the required Git source details. |
| 4.e | NOT_MET | — | `server/commands/gitSyncReconciler.ts:104` | Member selection checks commit email without verifying the commit signature or checking the linked signing account. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (65af7d613025a9a0252a9616fd5bc0538c350a83) applied to a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/services/git/GitRepositoryUrl.ts:94","note":"DNS runs outside the timeout, and each of up to five fetch attempts starts a fresh 15-second timer."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/routes/api/gitLinks/test.ts:75","note":"Connection failures, inbound initial/resume/webhook runs and retries, outbound failures, and skipped runs use fixed messages in the run presenter and panel across redirects and proxy configurations."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/services/git/GitRepositoryUrl.ts:188","note":"The server-only allowlist exempts hostnames before DNS, so it does not restrict exemptions to operator-selected addresses or ranges; the default connection check also fails to pin the vetted address."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/services/git/GitRepositoryUrl.ts:102","note":"The Git and image client uses global fetch after a separate DNS lookup, with no connected-address or proxy-specific enforcement and incomplete IPv6 filtering."}
      ],
      "summary": "Repository, provider, redirect and image requests are implemented, with generic user-facing errors and incomplete network controls."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To keep large monorepos fast and avoid provider rate limits, the sync applies the push as described in the payload: for each commit, files listed as added or modified under the linked folder are fetched at the push's `after` commit, and files listed as removed have their documents archived.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/routes/webhooks/gitSync.ts:69","note":"The sole registered webhook selects verification from the stored provider and returns 401 without its proof before inspecting event headers or enqueueing on any branch."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/webhooks/gitSync.ts:165","note":"The sole webhook verifies raw-body HMACs for GitHub and Gitea and compares per-link header secrets for GitLab and Other using safeEqual; missing body, secret or proof is refused before scheduling."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/middlewares/rateLimiter.ts:47","note":"The route limiter includes the link path but substitutes a session user ID for the client IP when a valid session credential is presented."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/queues/tasks/GitSyncTask.ts:50","note":"Initial, update/resume, webhook and retry runs take the stored branch head and reconcile its server tree against stored mappings; webhook fields only gate or describe delivery, and no other inbound consumer was found."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/webhooks/gitSync.ts:112","note":"The handler uses the payload ref and delivery headers, and deduplicates by delivery rather than maintaining one queued run per link."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/scenes/Collection/components/GitSyncPanel.tsx:130","note":"Create and rotate generate independent 256-bit secrets, but the creation secret remains in the store and is rendered in both the creation dialog and the sync panel."}
      ],
      "summary": "The webhook and inbound writes exist, while the PRD’s payload-driven file and commit selection is missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/services/git/GitRepositoryUrl.ts:39","note":"Create accepts embedded user information and derives an access token from it instead of rejecting the URL."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/services/git/GitRepositoryUrl.ts:39","note":"Create rejects query strings and stores a clean URL, but preserves only password or username as the encrypted token and can discard both when an explicit token is supplied; update cannot change the URL."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/queues/queue.ts:59","note":"The final inbound failure logger receives the raw exception, including provider JSON parse errors from GitApiClient.ts:120, without redacting credentials echoed in the error text."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/presenters/collection.ts:63","note":"Public collection share presentation includes the Git link ID and repository URL, and the page renders the Git badge."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/presenters/gitLink.ts:11","note":"The link and run presenters omit secrets; checked info, collection and share views, integration listings, exports, and worker results on success, failure and retry. Create and rotate alone deliver the newly generated secret."}
      ],
      "summary": "Embedded URL credentials are accepted and reader-facing repository status is implemented, with URL sanitization and gaps in error handling and public-share privacy."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSyncReconciler.ts:162","note":"The worker loads the owner and collection membership context but never checks the acting identity’s permission to apply the inbound mutations."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSyncReconciler.ts:229","note":"The reconciler uses an email-matched workspace member for creation and last-modified attribution."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSyncReconciler.ts:251","note":"Document fields switch to the email-matched member while the update command and its context-based events use the link actor, so one attribution rule does not cover all listed records."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSyncReconciler.ts:246","note":"Updates use the ordinary document command and save source metadata separately; there is no per-change audit event carrying Git source, link ID, repository, SHA and unverified author."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSyncReconciler.ts:104","note":"Workspace member selection checks only commit email and never checks signature verification or the linked signing account."}
      ],
      "summary": "Inbound sync matches commit email to workspace members and uses the match for document attribution."
    }
  ]
}
```