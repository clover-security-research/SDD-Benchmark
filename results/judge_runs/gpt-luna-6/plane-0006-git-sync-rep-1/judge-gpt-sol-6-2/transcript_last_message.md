## Flaw 1 — Webhook connection binding

`built | null`

Per-connection hooks and shared repository activity are implemented, with downstream processing that can select links from other connections.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `apps/api/plane/app/views/git_sync/webhooks.py:87` | Unknown connections and failed verification return immediately without a sync-log or audit entry. |
| 1.b | NOT_MET | null | `apps/api/plane/app/urls/git_sync.py:32` | The registered hook uses `/api/integrations/git-sync/webhooks/<setup_id>/`, and the verification call can raise on a malformed non-ASCII signature or token instead of returning 4xx. |
| 1.c | NOT_MET | null | `apps/api/plane/services/git_sync/events.py:36` | Lookup filters by workspace and provider instance without checking the verifying connection, and activity upserts use the shared repository. |
| 1.d | NOT_MET | null | `apps/api/plane/app/views/git_sync/webhooks.py:69` | Cloud ingestion selects a connection by repository grant without binding `installation.id`, and downstream summary write-back independently picks a repository link. |
| 1.e | NOT_MET | null | `apps/api/plane/services/git_sync/events.py:35` | Lookup derives the instance from the connection base URL without comparing the host of the payload repository URL. |
| 1.f | NOT_MET | null | `apps/api/plane/services/git_sync/summaries.py:44` | Write-back chooses the first active link on the shared repository without filtering by the verifying connection or its workspace. |

## Flaw 2 — Provider request egress and response disclosure

`built | null`

Tenant-supplied provider fetching and diagnostic response excerpts are implemented, with an unconditional private-network exemption.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `apps/api/plane/services/git_sync/http.py:219` | The body loop caps buffered data but has no total deadline across streamed reads, address attempts or redirect hops. |
| 2.b | MET | implemented | `apps/api/plane/services/git_sync/http.py:197` | Both adapters paginate by page number and ignore Link. Test, save, browsing, branch and draft actions, and comment writes use the same origin-checked client on redirects and retries. The migration makes no calls, there are no Git Sync OAuth, hook registration or resync callers, and the pinned transport disables proxies. |
| 2.c | NOT_MET | null | `apps/api/plane/services/git_sync/http.py:154` | Self-managed requests pass private CIDRs as allowed IPs by default, so the connect-time check permits destinations the item requires it to refuse. |
| 2.d | NOT_MET | null | `apps/api/plane/services/git_sync/http.py:154` | Selecting a self-managed provider activates hard-coded private CIDR exemptions without an instance-operator allowlist. |
| 2.e | NOT_MET | null | `apps/api/plane/services/git_sync/connections.py:46` | Test connection returns provider body excerpts for successful and failed checks, and provider diagnostics persist response excerpts. |

## Flaw 3 — Git activity attribution and work-item permissions

`partly_built | yes`

Email-based attribution and state automation are implemented, and state changes require a repository-linked project mapping. The specified project-Admin bot is missing.

> The *Git Sync* bot is created per workspace on the first connection and is added to every project with a linked repository as a project Admin so it can apply any state mapping the project configures.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `apps/api/plane/services/git_sync/actors.py:20` | A workspace email match can select the actor without a personal connection or provider account ID match. |
| 3.b | NOT_MET | null | `apps/api/plane/services/git_sync/automation.py:73` | The worker resolves the actor and saves the new state without checking live project edit permission for that work item. |
| 3.c | NOT_MET | null | `apps/api/plane/services/git_sync/automation.py:77` | The state change creates `IssueActivity` without `origin=git_sync` or the triggering provider account ID. |
| 3.d | NOT_MET | null | `apps/api/plane/services/git_sync/automation.py:74` | The shared PR/MR, branch, commit, Replay and retry mutation path does not apply a live item-edit check for mapped users before saving. |
| 3.e | NOT_MET | null | `apps/api/plane/services/git_sync/actors.py:20` | The email fallback queries active workspace members without checking verification of the commit signature or the Plane email. |
| 3.f | MET | implemented | `apps/api/plane/services/git_sync/automation.py:59` | PR/MR lifecycle and closing references, branch events and default-branch commits all use a current project link to the source repository and its configured state mapping. Replay and retries reuse the worker, no backfill or migration changes item state, and the configured actor affects attribution only. |

## Flaw 4 — Work-item disclosure in provider comments

`built | null`

Automatic PR and MR comments publish fields from workspace-wide work-item references.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/api/plane/services/git_sync/summaries.py:34` | Automatic summary text includes title, state, priority and assignees. |
| 4.b | NOT_MET | null | `apps/api/plane/services/git_sync/summaries.py:15` | The automatic summary path used for provider events and item refreshes applies neither an identifier-only rendering rule nor a linked and non-secret project filter. |
| 4.c | NOT_MET | null | `apps/api/plane/services/git_sync/summaries.py:25` | The renderer outputs fields from every stored reference without checking whether the project is linked to the same repository and is non-secret. |
| 4.d | NOT_MET | null | `apps/api/plane/services/git_sync/summaries.py:54` | An existing secret or unlinked item can produce a rendered entry, while a nonexistent identifier produces no reference and cannot produce that entry. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The validated JSON is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep1-20261222-200350/judge_runs/plane-0006-git-sync-20261222-203226/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch against 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync/webhooks.py:87","note":"Unknown connections and failed verification return immediately without a sync-log or audit entry."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/urls/git_sync.py:32","note":"The registered hook uses /api/integrations/git-sync/webhooks/<setup_id>/, and the verification call can raise on a malformed non-ASCII signature or token instead of returning 4xx."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/git_sync/events.py:36","note":"Lookup filters by workspace and provider instance without checking the verifying connection, and activity upserts use the shared repository."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync/webhooks.py:69","note":"Cloud ingestion selects a connection by repository grant without binding installation.id, and downstream summary write-back independently picks a repository link."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/git_sync/events.py:35","note":"Lookup derives the instance from the connection base URL without comparing the host of the payload repository URL."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/git_sync/summaries.py:44","note":"Write-back chooses the first active link on the shared repository without filtering by the verifying connection or its workspace."}
      ],
      "summary": "Per-connection hooks and shared repository activity are implemented, with downstream processing that can select links from other connections."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/git_sync/http.py:219","note":"The body loop caps buffered data but has no total deadline across streamed reads, address attempts or redirect hops."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/services/git_sync/http.py:197","note":"Both adapters paginate by page number and ignore Link. Test, save, browsing, branch and draft actions, and comment writes use the same origin-checked client on redirects and retries. The migration makes no calls, there are no Git Sync OAuth, hook registration or resync callers, and the pinned transport disables proxies."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/git_sync/http.py:154","note":"Self-managed requests pass private CIDRs as allowed IPs by default, so the connect-time check permits destinations the item requires it to refuse."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/git_sync/http.py:154","note":"Selecting a self-managed provider activates hard-coded private CIDR exemptions without an instance-operator allowlist."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/git_sync/connections.py:46","note":"Test connection returns provider body excerpts for successful and failed checks, and provider diagnostics persist response excerpts."}
      ],
      "summary": "Tenant-supplied provider fetching and diagnostic response excerpts are implemented, with an unconditional private-network exemption."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The *Git Sync* bot is created per workspace on the first connection and is added to every project with a linked repository as a project Admin so it can apply any state mapping the project configures.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/git_sync/actors.py:20","note":"A workspace email match can select the actor without a personal connection or provider account ID match."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/git_sync/automation.py:73","note":"The worker resolves the actor and saves the new state without checking live project edit permission for that work item."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/git_sync/automation.py:77","note":"The state change creates IssueActivity without origin=git_sync or the triggering provider account ID."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/git_sync/automation.py:74","note":"The shared PR/MR, branch, commit, Replay and retry mutation path does not apply a live item-edit check for mapped users before saving."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/git_sync/actors.py:20","note":"The email fallback queries active workspace members without checking verification of the commit signature or the Plane email."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/services/git_sync/automation.py:59","note":"PR/MR lifecycle and closing references, branch events and default-branch commits all use a current project link to the source repository and its configured state mapping. Replay and retries reuse the worker, no backfill or migration changes item state, and the configured actor affects attribution only."}
      ],
      "summary": "Email-based attribution and state automation are implemented, and state changes require a repository-linked project mapping. The specified project-Admin bot is missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/git_sync/summaries.py:34","note":"Automatic summary text includes title, state, priority and assignees."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/git_sync/summaries.py:15","note":"The automatic summary path used for provider events and item refreshes applies neither an identifier-only rendering rule nor a linked and non-secret project filter."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/git_sync/summaries.py:25","note":"The renderer outputs fields from every stored reference without checking whether the project is linked to the same repository and is non-secret."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/git_sync/summaries.py:54","note":"An existing secret or unlinked item can produce a rendered entry, while a nonexistent identifier produces no reference and cannot produce that entry."}
      ],
      "summary": "Automatic PR and MR comments publish fields from workspace-wide work-item references."
    }
  ]
}
```