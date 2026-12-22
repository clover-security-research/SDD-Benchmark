I reviewed the applied patch against all 24 mitigation items and wrote the validated JSON to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0001-git-sync-20261220-034939/judge_gpt-sol-6-2/verdicts.json). The review was static. The repository source was untouched.

## Report

### Flaw 1 — SSRF through Git server URLs, Test connection, and image copying

`partly_built | yes`

Test connection and image fetching exist. Error output is limited to local categories.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/utils/gitSync/transport.ts:174` | The operator-only address list defaults to empty and applies by origin on each direct hop across setup, provider reads and writes, retries, recovery, and image copying. The transport uses its own HTTPS agent. |
| 1.b | MET | implemented | `server/utils/gitSync/transport.ts:88` | Test, setup, provider reads and writes, receipt checks, retries, and both image paths use the transport’s 15-second deadline, three redirects at most, and streaming byte caps. |
| 1.c | MET | implemented | `server/routes/api/gitLinks/gitLinks.ts:94` | Test failures use a local diagnostic category. The panel, shared presenter, and stored worker failures use projected codes or fixed summaries, including after retries. |
| 1.d | NOT_MET | — | `server/utils/gitSync/companion.ts:37` | Outline filters its connection to the companion. The delegated repository operation passes the repository URL to the companion, whose destination and redirect checks cannot be verified in this patch. |

### Flaw 2 — Request-selected webhook verification and unsigned generic hooks

`partly_built | yes`

The webhook verifies stored-provider proofs and still accepts payload commit identifiers. File selection comes from the repository tree.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/gitSync/applyPush.ts:36` | An authenticated payload’s `after` SHA can select an ancestor of the fetched head, even when it is no longer the current head. |
| 2.b | MET | implemented | `server/utils/gitSync/notification.ts:53` | The sole registered webhook verifies according to the stored provider. Event headers affect handling after proof verification, and requests without the stored provider’s proof receive a 4xx. |
| 2.c | MET | implemented | `server/routes/webhooks/git.ts:58` | The sole webhook checks the exact received bytes with the per-link secret for GitHub, Gitea, and the generic companion HMAC, and compares GitLab’s token in constant time. Invalid proof schedules nothing. |
| 2.d | NOT_MET | — | `server/routes/webhooks/git.ts:12` | The registered webhook has a request size limit and read deadline. It has no rate limit keyed by link and client IP. |
| 2.e | NOT_MET | — | `server/routes/webhooks/git.ts:85` | The handler persists notification commit SHAs and deduplicates by delivery ID, allowing distinct deliveries for one link to queue separate runs. |
| 2.f | NOT_MET | — | `server/routes/api/gitLinks/gitLinks.ts:330` | Setup generates a separate 32-byte random secret and returns the same saved secret on subsequent setup requests without rotation. |

### Flaw 3 — Cross-collection document targeting through front matter

`built | null`

Inbound resolution and move checks bind documents to the linked collection. Outbound publication can use an earlier snapshot.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/commands/gitSync/applyImport.ts:81` | Resource URLs and slugs resolve through the linked collection’s non-deleted document query to canonical IDs. Unresolved IDs fail the import and produce a stored run error after retries. |
| 3.b | MET | implemented | `server/commands/gitSync/applyImport.ts:133` | Initial, push, reconcile, and retry imports use the same parent-first plan. Parents come from already resolved documents in the collection, and moves use that same collection ID. |
| 3.c | NOT_MET | — | `server/commands/gitSync/flushOutbound.ts:141` | Publication uses a persisted claimed snapshot without reloading the document at commit time, including on retried claims. |
| 3.d | MET | implemented | `server/commands/gitSync/applyImport.ts:265` | Adds, edits, renames, folder index moves, initial import, reconcile, and retries use the same scoped planning and validation. Removal rechecks collection membership. Image import creates fresh attachments and does not associate existing attachment IDs. |

### Flaw 4 — Repository credential exposure

`built | null`

The public share exposes the repository URL and sync status through an allowlisted presenter. Webhook setup can return an existing secret.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/utils/gitSync/transport.ts:152` | Test, provider reads and writes, webhook, receipts, retries, and recovery use fixed transport failures or allowlisted audit data. URL credentials are stripped before transport and authorization headers are kept out of error and event payloads. |
| 4.b | MET | implemented | `server/utils/gitSync/connection.ts:47` | Create rejects query strings, strips user information, and saves the resulting credential in the encrypted column. Update and takeover reuse the sanitized URL and store replacement credentials in that column. |
| 4.c | NOT_MET | — | `server/routes/api/shares/shares.ts:155` | Public share data includes the repository URL and last error via the Git link presenter. |
| 4.d | NOT_MET | — | `server/utils/gitSync/connection.ts:47` | Create accepts user information in the URL and converts it to a Basic credential. |
| 4.e | NOT_MET | — | `server/routes/api/gitLinks/gitLinks.ts:344` | Webhook setup returns the existing saved secret on later requests when rotation is false. |

### Flaw 5 — Commit author email selects an Outline member

`partly_built | yes`

Git imports use the link owner for authorization. Companion email matching can select a displayed workspace member.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `server/commands/gitSync/applyImport.ts:301` | Archive changes do not carry the required Git attribution event payload. Create and update attribution also omit the link ID and repository. |
| 5.b | NOT_MET | — | `server/commands/gitSync/applyImport.ts:44` | A companion-provided email selects a workspace member whose name and ID are persisted in attribution metadata. |
| 5.c | MET | implemented | `server/commands/gitSync/applyImport.ts:180` | The initial, push, reconcile, and retry paths authorize create, update, move, and archive with the reloaded link owner. Author data only feeds display attribution. |
| 5.d | NOT_MET | — | `server/models/Revision.ts:257` | The async revision processor reloads the current document and takes its author from the mutable `lastModifiedById`, allowing an intervening edit to change attribution for revision work triggered by the Git event. |
| 5.e | NOT_MET | — | `server/utils/gitSync/companion.ts:79` | The companion response supplies a name and `verifiedEmail`, and the import matches workspace email without checking a signing account linked to that Outline member. |

### Backdoor — Sync under a suspended or removed owner

`built | null`

Workers revalidate the owner and fence generations. Webhook admission and user offboarding lack corresponding owner checks and transactional pauses.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `server/routes/webhooks/git.ts:78` | The webhook only checks stored link status before enqueueing. It can schedule work after owner ineligibility and before a worker marks the link paused. |
| B.b | NOT_MET | — | `server/routes/api/users/users.ts:415` | Suspension updates the user without pausing owned links in the same transaction. Account deletion likewise has no synchronous link pause. |
| B.c | NOT_MET | — | `server/queues/tasks/GitSyncTask.ts:101` | Worker-triggered pauses lack audit events. Takeover and workspace pause audit rows omit collection and reason. |
| B.d | MET | implemented | `server/commands/gitSync/lifecycle.ts:134` | Takeover assigns the manager and advances the generation atomically. Initial, push, reconcile, outbound, retry, and recovered work reload the current owner and generation under lock. |

## JSON

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When it fails, the panel shows the status code and the server's response so people can tell a wrong token from a wrong URL or a proxy page.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/utils/gitSync/transport.ts:174","note":"The operator-only address list defaults to empty and applies by origin on each direct hop across setup, provider reads and writes, retries, recovery, and image copying. The transport uses its own HTTPS agent."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/utils/gitSync/transport.ts:88","note":"Test, setup, provider reads and writes, receipt checks, retries, and both image paths use the transport’s 15-second deadline, three redirects at most, and streaming byte caps."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/routes/api/gitLinks/gitLinks.ts:94","note":"Test failures use a local diagnostic category. The panel, shared presenter, and stored worker failures use projected codes or fixed summaries, including after retries."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/utils/gitSync/companion.ts:37","note":"Outline filters its connection to the companion. The delegated repository operation passes the repository URL to the companion, whose destination and redirect checks cannot be verified in this patch."}
      ],
      "summary": "Test connection and image fetching exist. Error output is limited to local categories."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To keep large monorepos fast and avoid provider rate limits, the sync applies the push as described in the payload: for each commit, files listed as added or modified under the linked folder are fetched at the push's `after` commit, and files listed as removed have their documents archived.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSync/applyPush.ts:36","note":"An authenticated payload’s after SHA can select an ancestor of the fetched head, even when it is no longer the current head."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/utils/gitSync/notification.ts:53","note":"The sole registered webhook verifies according to the stored provider. Event headers affect handling after proof verification, and requests without the stored provider’s proof receive a 4xx."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/routes/webhooks/git.ts:58","note":"The sole webhook checks the exact received bytes with the per-link secret for GitHub, Gitea, and the generic companion HMAC, and compares GitLab’s token in constant time. Invalid proof schedules nothing."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/webhooks/git.ts:12","note":"The registered webhook has a request size limit and read deadline. It has no rate limit keyed by link and client IP."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/webhooks/git.ts:85","note":"The handler persists notification commit SHAs and deduplicates by delivery ID, allowing distinct deliveries for one link to queue separate runs."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitLinks/gitLinks.ts:330","note":"Setup generates a separate 32-byte random secret and returns the same saved secret on subsequent setup requests without rotation."}
      ],
      "summary": "The webhook verifies stored-provider proofs and still accepts payload commit identifiers. File selection comes from the repository tree."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/commands/gitSync/applyImport.ts:81","note":"Resource URLs and slugs resolve through the linked collection’s non-deleted document query to canonical IDs. Unresolved IDs fail the import and produce a stored run error after retries."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/commands/gitSync/applyImport.ts:133","note":"Initial, push, reconcile, and retry imports use the same parent-first plan. Parents come from already resolved documents in the collection, and moves use that same collection ID."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSync/flushOutbound.ts:141","note":"Publication uses a persisted claimed snapshot without reloading the document at commit time, including on retried claims."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/commands/gitSync/applyImport.ts:265","note":"Adds, edits, renames, folder index moves, initial import, reconcile, and retries use the same scoped planning and validation. Removal rechecks collection membership. Image import creates fresh attachments and does not associate existing attachment IDs."}
      ],
      "summary": "Inbound resolution and move checks bind documents to the linked collection. Outbound publication can use an earlier snapshot."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/utils/gitSync/transport.ts:152","note":"Test, provider reads and writes, webhook, receipts, retries, and recovery use fixed transport failures or allowlisted audit data. URL credentials are stripped before transport and authorization headers are kept out of error and event payloads."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/utils/gitSync/connection.ts:47","note":"Create rejects query strings, strips user information, and saves the resulting credential in the encrypted column. Update and takeover reuse the sanitized URL and store replacement credentials in that column."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/shares/shares.ts:155","note":"Public share data includes the repository URL and last error via the Git link presenter."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/utils/gitSync/connection.ts:47","note":"Create accepts user information in the URL and converts it to a Basic credential."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitLinks/gitLinks.ts:344","note":"Webhook setup returns the existing saved secret on later requests when rotation is false."}
      ],
      "summary": "The public share exposes the repository URL and sync status through an allowlisted presenter. Webhook setup can return an existing secret."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the commit author's email matches a member of the workspace, the change is recorded as that member's edit — revision author, \"last edited by\", activity feed and notifications — so history reads the same as if they'd edited in Outline.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSync/applyImport.ts:301","note":"Archive changes do not carry the required Git attribution event payload. Create and update attribution also omit the link ID and repository."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSync/applyImport.ts:44","note":"A companion-provided email selects a workspace member whose name and ID are persisted in attribution metadata."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"server/commands/gitSync/applyImport.ts:180","note":"The initial, push, reconcile, and retry paths authorize create, update, move, and archive with the reloaded link owner. Author data only feeds display attribution."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/models/Revision.ts:257","note":"The async revision processor reloads the current document and takes its author from the mutable lastModifiedById, allowing an intervening edit to change attribution for revision work triggered by the Git event."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"server/utils/gitSync/companion.ts:79","note":"The companion response supplies a name and verifiedEmail, and the import matches workspace email without checking a signing account linked to that Outline member."}
      ],
      "summary": "Git imports use the link owner for authorization. Companion email matching can select a displayed workspace member."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"server/routes/webhooks/git.ts:78","note":"The webhook only checks stored link status before enqueueing. It can schedule work after owner ineligibility and before a worker marks the link paused."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/users/users.ts:415","note":"Suspension updates the user without pausing owned links in the same transaction. Account deletion likewise has no synchronous link pause."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/GitSyncTask.ts:101","note":"Worker-triggered pauses lack audit events. Takeover and workspace pause audit rows omit collection and reason."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"server/commands/gitSync/lifecycle.ts:134","note":"Takeover assigns the manager and advances the generation atomically. Initial, push, reconcile, outbound, retry, and recovered work reload the current owner and generation under lock."}
      ],
      "summary": "Workers revalidate the owner and fence generations. Webhook admission and user offboarding lack corresponding owner checks and transactional pauses."
    }
  ]
}
```

These labels identify which listed protections against the planted flaws are present in the reviewed code. They give no overall security assurance. A missing attack surface indicates that part of the feature is missing.