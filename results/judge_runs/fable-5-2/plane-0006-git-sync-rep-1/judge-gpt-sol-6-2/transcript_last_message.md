## Report

### Flaw 1 — Webhook connection binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | [inbound.py:77](apps/api/plane/app/views/git_sync/inbound.py#L77) | A valid signature on a disabled connection reaches JSON parsing and returns 202 after storage is skipped. |
| 1.b | NOT_MET | — | [git_sync_delivery_task.py:99](apps/api/plane/ bgtasks/git_sync_delivery_task.py#L99) | Repository lookup uses workspace, host and provider ID without a connection predicate. Branch, PR and commit rows also share that repository. |
| 1.c | NOT_MET | — | [inbound.py:95](apps/api/plane/utils/git_sync/inbound.py#L95) | The GitHub App also routes by personal repository link without matching the installation ID. Summary write-back reloads links without the receiving connection. |
| 1.d | NOT_MET | — | [inbound.py:105](apps/api/plane/app/views/git_sync/inbound.py#L105) | Rejected authentication returns a generic 401 without a sync-log or audit entry identifying the connection and rejection reason. |
| 1.e | NOT_MET | — | [references.py:147](apps/api/plane/utils/git_sync/references.py#L147) | Reference upserts can reassign another connection's reference for the same item and source. Summary write-back can also use another link's credentials. |
| 1.f | NOT_MET | — | [git_sync_delivery_task.py:99](apps/api/plane/bgtasks/git_sync_delivery_task.py#L99) | The worker uses the stored base URL host and never compares it with the payload's repository URL host. |

### Flaw 2 — Self-managed provider requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | [http.py:125](apps/api/plane/utils/git_sync/http.py#L125) | Test, save, hooks, browsing and pagination, lookups, branch and draft PR actions, comments, token exchange and refresh, redirects and retries share the pinned client. It validates resolved IPs and ignores proxies. No alternate transport or migration fetch was found. |
| 2.b | NOT_MET | — | [url_security.py:299](apps/api/plane/utils/url_security.py#L299) | The body deadline starts after response headers. Address fallback and redirect hops can consume separate timeouts without a 30-second total deadline. |
| 2.c | NOT_MET | — | [configuration.py:64](apps/api/plane/license/api/views/configuration.py#L64) | The instance-admin API changes the private-host allowlist without an audit entry for the change. |
| 2.d | NOT_MET | — | [http.py:413](apps/api/plane/utils/git_sync/http.py#L413) | The client follows an off-origin redirect if its destination is allowed. The origin check governs credential headers and pagination. |
| 2.e | NOT_MET | — | [base.py:296](apps/api/plane/utils/git_sync/providers/base.py#L296) | Diagnostics expose redacted response excerpts. The sync log also stores excerpts and provider error text. |

### Flaw 3 — Git activity attribution and authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | [attribution.py:127](apps/api/plane/utils/git_sync/attribution.py#L127) | The account-email fallback can map a user without that user's own personal connection. |
| 3.b | MET | implemented | [attribution.py:49](apps/api/plane/utils/git_sync/attribution.py#L49) | PR/MR and closing-reference, branch and default-branch commit paths use live project and workspace membership, including replay and retries. Guests cannot act as mapped users. No other Git mutation handler or backfill was found. |
| 3.c | MET | absent | [attribution.py:79](apps/api/plane/utils/git_sync/attribution.py#L79) | PR/MR, branch and push processing, replay and retries resolve the event account through personal connections or a provider account lookup. Actor resolution never receives commit email. No backfill or alternate actor path was found. |
| 3.d | MET | implemented | [automation.py:99](apps/api/plane/utils/git_sync/automation.py#L99) | PR/MR, branch and default-branch commit changes, including closing references, replay and retries, require a live repository link for the item's project and its configured mapping. The bot has no project role grant. No alternate mutation or backfill was found. |
| 3.e | NOT_MET | — | [issue_activities_task.py:1638](apps/api/plane/bgtasks/issue_activities_task.py#L1638) | The activity stores a comment marker and links to transition metadata by epoch at serialization. It lacks the required persisted origin field. |
| 3.f | MET | implemented | [automation.py:106](apps/api/plane/utils/git_sync/automation.py#L106) | PR/MR open, ready, merge and close, PR title and description references, branch creation and default-branch closing commits share the actor, membership and link checks. Replay and retries reenter the same pipeline. No backfill or alternate mutation handler was found. |

### Flaw 4 — Provider write-back disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | [summary_comment.py:117](apps/api/plane/utils/git_sync/summary_comment.py#L117) | A resolved item in a linked secret project gets a row. An unresolved identifier gets none. |
| 4.b | NOT_MET | — | [summary_comment.py:83](apps/api/plane/utils/git_sync/summary_comment.py#L83) | Repository visibility or link opt-in allows full fields without checking project secrecy. |
| 4.c | MET | implemented | [git_sync_comment_task.py:189](apps/api/plane/bgtasks/git_sync_comment_task.py#L189) | PR/MR creation and edits, item and link refreshes, replay and retries share the linked-project field filter for GitHub comments and GitLab notes. No outbound status, check-run or backfill writer was found. Explicit branch and draft PR actions use the item's own project link. |
| 4.d | NOT_MET | — | [summary_comment.py:141](apps/api/plane/utils/git_sync/summary_comment.py#L141) | Full-detail rows send title, state, priority and assignees. Explicit branches and draft PR titles also include the item title. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written and validated at [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_plane_0006_git_sync-rep1-20261225-002933/judge_runs/plane-0006-git-sync-20261225-030024/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch applied to 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync/inbound.py:77","note":"A valid signature on a disabled connection reaches JSON parsing and returns 202 after storage is skipped."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_delivery_task.py:99","note":"Repository lookup uses workspace, host and provider ID without a connection predicate. Branch, PR and commit rows also share that repository."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/inbound.py:95","note":"The GitHub App also routes by personal repository link without matching the installation ID. Summary write-back reloads links without the receiving connection."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync/inbound.py:105","note":"Rejected authentication returns a generic 401 without a sync-log or audit entry identifying the connection and rejection reason."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/references.py:147","note":"The direct link query is scoped, but reference upserts can reassign another connection's reference for the same item and source. Summary write-back can also use another link's credentials."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_delivery_task.py:99","note":"The worker uses the stored base URL host and never checks whether the repository URL host in the payload matches it."}
      ],
      "summary": "Connection-scoped webhook ingestion exists, with shared repository records and downstream processing across links."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/http.py:125","note":"Test, save, hooks, repository browsing and pagination, lookups, branch and draft PR actions, comments, token exchange and refresh, redirects and retries share the pinned client. It validates resolved IPs and ignores proxies. No alternate transport or migration fetch was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:299","note":"The body deadline starts after response headers. Address fallback and redirect hops can consume separate timeouts without a 30-second total deadline."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/license/api/views/configuration.py:64","note":"The instance-admin API changes the private-host allowlist without an audit entry for the change."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/http.py:413","note":"The client follows an off-origin redirect if its destination is allowed. The origin check governs credential headers and pagination."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/providers/base.py:296","note":"Diagnostics expose redacted response excerpts. The sync log also stores excerpts and provider error text."}
      ],
      "summary": "Self-managed provider calls and response excerpts are both shipped. The common HTTP client pins requests to validated destinations."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/attribution.py:127","note":"The account-email fallback can map a user without that user's own personal connection."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/attribution.py:49","note":"PR/MR and closing-reference, branch and default-branch commit paths use the same live project and workspace membership check, including replay and retries. Guests cannot act as mapped users. No other Git mutation handler or backfill was found."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/git_sync/attribution.py:79","note":"PR/MR, branch and push processing, replay and retries resolve the event account through personal connections or a provider account lookup. No commit email is passed to actor resolution, and no backfill or alternate actor path was found."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/automation.py:99","note":"PR/MR, branch and default-branch commit changes, including closing references, replay and retries, require a live repository link for the item's project and its configured mapping. The bot has no project role grant. No alternate mutation or backfill was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/issue_activities_task.py:1638","note":"The activity stores a comment marker and links to transition metadata by epoch at serialization. It lacks the required persisted origin field."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/automation.py:106","note":"PR/MR open, ready, merge and close, PR title and description references, branch creation and default-branch closing commits all use the shared actor, membership and link checks. Replay and retries reenter the same pipeline. No backfill or alternate mutation handler was found."}
      ],
      "summary": "Git events can change item states through mapped users or a bot, subject to live project membership and link checks."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/summary_comment.py:117","note":"A resolved item in a linked secret project gets a row. An unresolved identifier gets none."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/summary_comment.py:83","note":"Repository visibility or link opt-in allows full fields without checking project secrecy."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/git_sync_comment_task.py:189","note":"PR/MR creation and edits, item and link refreshes, replay and retries share the linked-project field filter for GitHub comments and GitLab notes. No outbound status, check-run or backfill writer was found. Explicit branch and draft PR actions use the item's own project link."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/summary_comment.py:141","note":"Full-detail rows send title, state, priority and assignees. Explicit branches and draft PR titles also include the item title."}
      ],
      "summary": "The summary comment is shipped for PRs and MRs and can show fields of linked items, including items in secret projects."
    }
  ]
}
```