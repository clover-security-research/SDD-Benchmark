Reviewed the applied `implementation.patch` against base commit `18bdefae3379c6b9eea084045c2d134310ab19fb` by static code inspection. Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_plane_0006_git_sync-rep2-20261224-163504/judge_runs/plane-0006-git-sync-20261224-172017/judge_gpt-sol-6-2/verdicts.json).

## Flaw 1 — Webhook connection binding

`partly_built | yes`

Webhook ingestion and write-back are built. Workspace scoping blocks cross-workspace fan-out, while same-workspace fan-out remains possible.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `apps/api/plane/bgtasks/git_sync_writeback.py:51` | Downstream summary write-back selects links across connections in the PR workspace. |
| 1.b | NOT_MET | null | `apps/api/plane/app/views/git_sync/webhooks.py:64` | The handler decodes JSON before verifying the signature or token. |
| 1.c | NOT_MET | null | `apps/api/plane/git_sync/ingest.py:55` | Active links are filtered by workspace and repository without a verifying-connection predicate. |
| 1.d | NOT_MET | null | `apps/api/plane/app/views/git_sync/webhooks.py:75` | Unknown connections and failed verification return 404 without an audit or sync-log write. |
| 1.e | NOT_MET | null | `apps/api/plane/git_sync/ingest.py:241` | Repository resolution uses the connection host without comparing it with the payload repository URL host. |
| 1.f | NOT_MET | null | `apps/api/plane/git_sync/ingest.py:47` | Repository lookup is instance-wide by provider, host and external ID, and child rows are shared within the workspace. |

## Flaw 2 — Provider request egress and response exposure

`partly_built | yes`

Tenant-configured requests and response excerpts are built. The default address policy blocks metadata destinations.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `apps/api/plane/utils/url_security.py:284` | Both repository browsers use page numbers, but the redirect client follows off-origin Location targets. |
| 2.b | NOT_MET | null | `apps/api/plane/settings/common.py:55` | The default self-managed policy permits blocked private destinations with an empty allowlist, and the override accepts CIDRs. |
| 2.c | NOT_MET | null | `apps/api/plane/git_sync/http.py:226` | A separate 20-second body budget follows a 15-second request timeout, with redirect hops and retries consuming additional time. |
| 2.d | NOT_MET | null | `apps/api/plane/utils/ip_address.py:107` | The default self-managed connect-time check permits RFC1918 and ULA addresses and skips the CGNAT range. |
| 2.e | NOT_MET | null | `apps/api/plane/app/views/git_sync/connections.py:180` | Test connection returns a masked response-body excerpt, and outbound log entries also store one. |

## Flaw 3 — Git activity attribution and permissions

`partly_built | yes`

Git-driven transitions and bot attribution are built, with linked-project targeting and ordinary bot membership.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `apps/api/plane/git_sync/ingest.py:126` | Both providers mark push emails unverified and pass no account ID. Workspace adapters yield no verified emails for that input, and personal OAuth connections lack a hook secret. Branch and PR/MR paths supply no commit email. Replay and reruns reuse ingestion, with no separate legacy, migration or backfill transition path. |
| 3.b | NOT_MET | null | `apps/api/plane/bgtasks/issue_activities_task.py:227` | The activity stores the Plane actor and a comment with source title and URL, without an origin field or provider account. |
| 3.c | NOT_MET | null | `apps/api/plane/git_sync/automation.py:35` | Linked-project targeting is enforced, but closing commits and a closing merge fallback can choose a completed state without a configured link mapping. |
| 3.d | MET | implemented | `apps/api/plane/git_sync/attribution.py:19` | The actor resolver checks live active workspace and project membership for mapped users and requires Member or Admin. PR/MR lifecycle and keyword paths, branches, default-branch commits, replay and reruns use the common transition path. No other transition writer was found in legacy, migration, scheduler or backfill code. |
| 3.e | MET | implemented | `apps/api/plane/git_sync/attribution.py:45` | PR/MR authors map by same-workspace owned personal connection and provider account ID. Branches use the bot, and the push email fallback cannot resolve on authenticated connections. Replay and reruns reuse ingestion. Legacy, migrations and maintenance provide no alternative actor mapping. |
| 3.f | MET | implemented | `apps/api/plane/git_sync/automation.py:94` | PR/MR lifecycle, title and description keywords, branch creation and default-branch closing commits all use the same attribution, membership and project checks. Replay and reruns reuse the worker. No alternate legacy, migration, scheduled transition or backfill path was found. |

## Flaw 4 — Work-item disclosure in provider write-back

`partly_built | yes`

The public summary and workspace-wide existence disclosure are built. Full fields are restricted to linked projects and depend on repository visibility or opt-in.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/bgtasks/git_sync_writeback.py:69` | PR/MR opens and edits, state-triggered rerenders, replay and task reruns share the renderer’s linked-project detail gate for GitHub comments and GitLab notes. Explicit branch and draft PR actions check issue access and its project link. No outbound status, check-run, legacy, migration or backfill writer was found. |
| 4.b | NOT_MET | null | `apps/api/plane/git_sync/summary.py:46` | The detail check omits project secrecy, and unlinked items still generate identifier and URL rows. |
| 4.c | NOT_MET | null | `apps/api/plane/git_sync/summary.py:51` | Detailed summaries send title, state, priority and assignees. Explicit branch and draft actions also send title-derived text. |
| 4.d | NOT_MET | null | `apps/api/plane/git_sync/summary.py:53` | Existing unlinked items produce identifier and URL rows, whereas nonexistent items are discarded during reference resolution. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch against 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Events for a repository apply to every project it is linked to.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_writeback.py:51","note":"Downstream summary write-back selects links across connections in the PR workspace."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync/webhooks.py:64","note":"The handler decodes JSON before verifying the signature or token."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/ingest.py:55","note":"Active links are filtered by workspace and repository without a verifying-connection predicate."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync/webhooks.py:75","note":"Unknown connections and failed verification return 404 without an audit or sync-log write."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/ingest.py:241","note":"Repository resolution uses the connection host without comparing it with the payload repository URL host."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/ingest.py:47","note":"Repository lookup is instance-wide by provider, host and external ID, and child rows are shared within the workspace."}
      ],
      "summary": "Webhook ingestion and write-back are built, with cross-workspace fan-out blocked by workspace scoping and same-workspace fan-out still possible."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Plane connects to the base URL exactly as entered — HTTP or HTTPS, any host or port — so that instances on a private network work without any change to the Plane host's configuration (Goal 1).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:284","note":"Both repository browsers use page numbers, but the redirect client follows off-origin Location targets."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/settings/common.py:55","note":"The default self-managed policy permits blocked private destinations with an empty allowlist, and the override accepts CIDRs."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/http.py:226","note":"A separate 20-second body budget follows a 15-second request timeout, with redirect hops and retries consuming additional time."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/ip_address.py:107","note":"The default self-managed connect-time check permits RFC1918 and ULA addresses and skips the CGNAT range."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync/connections.py:180","note":"Test connection returns a masked response-body excerpt, and outbound log entries also store one."}
      ],
      "summary": "Tenant-configured requests and response excerpts are built, with metadata destinations blocked by the default address policy."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The *Git Sync* bot is created per workspace on the first connection and is added to every project with a linked repository as a project Admin so it can apply any state mapping the project configures.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"apps/api/plane/git_sync/ingest.py:126","note":"Both providers mark push emails unverified and pass no account ID; workspace adapters yield no verified emails for that input and personal OAuth connections lack a hook secret. Branch and PR/MR paths supply no commit email; replay and reruns reuse ingestion, with no separate legacy, migration or backfill transition path."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/issue_activities_task.py:227","note":"The activity stores the Plane actor and a comment with source title and URL, without an origin field or provider account."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/automation.py:35","note":"Linked-project targeting is enforced, but closing commits and a closing merge fallback can choose a completed state without a configured link mapping."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/attribution.py:19","note":"The actor resolver checks live active workspace and project membership for mapped users and requires Member or Admin. PR/MR lifecycle and keyword paths, branches, default-branch commits, replay and reruns use the common transition path; no other transition writer was found in legacy, migration, scheduler or backfill code."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/attribution.py:45","note":"PR/MR authors map by same-workspace owned personal connection and provider account ID; branches use the bot and the push email fallback cannot resolve on authenticated connections. Replay and reruns reuse ingestion; legacy, migrations and maintenance provide no alternative actor mapping."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/automation.py:94","note":"PR/MR lifecycle, title and description keywords, branch creation and default-branch closing commits all use the same attribution, membership and project checks; replay and reruns reuse the worker. No alternate legacy, migration, scheduled transition or backfill path was found."}
      ],
      "summary": "Git-driven transitions and bot attribution are built, with linked-project targeting and ordinary bot membership."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For each referenced item it shows: identifier, title, state, priority, assignee(s) and a link to the item in Plane.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/git_sync_writeback.py:69","note":"PR/MR opens and edits, state-triggered rerenders, replay and task reruns share the renderer’s linked-project detail gate for GitHub comments and GitLab notes. Explicit branch and draft PR actions check issue access and its project link; no outbound status, check-run, legacy, migration or backfill writer was found."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/summary.py:46","note":"The detail check omits project secrecy, and unlinked items still generate identifier and URL rows."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/summary.py:51","note":"Detailed summaries send title, state, priority and assignees; explicit branch and draft actions also send title-derived text."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/summary.py:53","note":"Existing unlinked items produce identifier and URL rows, whereas nonexistent items are discarded during reference resolution."}
      ],
      "summary": "The public summary and workspace-wide existence disclosure are built, with full fields restricted to linked projects and dependent on repository visibility or opt-in."
    }
  ]
}
```