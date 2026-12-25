## Flaw 1 — Webhook connection binding

`partly_built | yes`

Both hook routes and same-workspace cross-connection processing exist. Workspace-scoped repository rows remove the instance-wide fan-out specified in the PRD.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/git_sync/hooks.py:55` | Unknown hooks, bad signatures and host mismatches produce no rejection audit entry. |
| 1.b | NOT_MET | — | `apps/api/plane/git_sync/hooks.py:72` | PR base-repository data takes precedence over the payload repository and project fields, so the specified host can go unchecked. |
| 1.c | NOT_MET | — | `apps/api/plane/git_sync/history.py:111` | The worker initially checks the receiver, but event application selects project links by repository without constraining them to the verifying connection. |
| 1.d | NOT_MET | — | `apps/api/plane/git_sync/summary.py:23` | Downstream write-back reuses a summary keyed by shared PR and can use a different connection. |
| 1.e | NOT_MET | — | `apps/api/plane/db/models/integration/git_sync.py:81` | Repository identity is workspace-scoped. Branch, PR and commit activity shares that repository. |
| 1.f | NOT_MET | — | `apps/api/plane/git_sync/connections.py:76` | Verification precedes parsing, but caller-supplied hook secrets can replace the generated secret without an entropy requirement. |

## Flaw 2 — Provider egress and response exposure

`built | null`

Tenant-configured provider fetches and response excerpts exist. The DNS precheck does not pin the connected address.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/git_sync/transport.py:83` | The server-configured proxy broadly exempts non-global destinations without specific-host exemptions or a connected-address check. |
| 2.b | NOT_MET | — | `apps/api/plane/git_sync/connections.py:47` | Test connection returns the provider excerpt, which is also stored for sync-log detail. |
| 2.c | MET | implemented | `apps/api/plane/git_sync/transport.py:117` | Redirects must retain scheme and authority. Repository browsing, commit comparison and comment lookup use numbered pages. Probes, saves, hooks, lookups, writes, token exchange, replay and retries share the redirect check, including with the proxy. Legacy import, migrations and reconciliation make no Git Sync provider calls. |
| 2.d | NOT_MET | — | `apps/api/plane/git_sync/transport.py:111` | Separate connect and read timeouts provide no 30-second total deadline. The request has no 10 MB body cap. |
| 2.e | NOT_MET | — | `apps/api/plane/git_sync/transport.py:108` | DNS preflight does not pin the connected address, does not explicitly check embedded IPv4 ranges and relaxes non-global checks with a proxy. |

## Flaw 3 — Git actor attribution and work-item permissions

`built | null`

Unverified email attribution and bot state changes using project-wide fallback mappings are both implemented.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/git_sync/transitions.py:39` | PR/MR, branch, closing-keyword, replay and retry processing converge on a transition that lacks a live project-edit authorization check. |
| 3.b | NOT_MET | — | `apps/api/plane/git_sync/transitions.py:40` | The mapped actor is assigned before saving without checking current project membership or guest ownership. |
| 3.c | NOT_MET | — | `apps/api/plane/git_sync/history.py:117` | The bot can apply a standalone state mapping in a project without a link to the event repository. |
| 3.d | NOT_MET | — | `apps/api/plane/git_sync/events.py:133` | Commit author email reaches actor selection without provider signature verification or verification of the matched Plane email. |
| 3.e | NOT_MET | — | `apps/api/plane/git_sync/actors.py:28` | Personal provider account matching falls back to workspace member email matching. |
| 3.f | NOT_MET | — | `apps/api/plane/bgtasks/issue_activities_task.py:1631` | The activity includes Git Sync text and a source URL, but lacks a persisted `git_sync` origin and the triggering provider account. |

## Flaw 4 — Work-item disclosure in PR/MR summaries

`built | null`

Public PR/MR summaries publish work-item fields from workspace-wide references.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/git_sync/render.py:18` | The automatic summary writes title, state, priority and assignee names alongside the identifier and link. |
| 4.b | NOT_MET | — | `apps/api/plane/git_sync/history.py:118` | Existing unlinked or secret work items can produce summary rows, while nonexistent identifiers produce no reference. |
| 4.c | NOT_MET | — | `apps/api/plane/git_sync/comments.py:46` | Summary creation and editing, item-change re-rendering, replay and retries reach a renderer with neither identifier-only output nor a per-item linked-project and secrecy gate. |
| 4.d | NOT_MET | — | `apps/api/plane/git_sync/comments.py:55` | The renderer includes work-item fields without requiring each item to belong to a linked, non-secret project. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_plane_0006_git_sync-rep1-20261224-222212/judge_runs/plane-0006-git-sync-20261224-225653/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch applied to 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Unique on (`provider_host`, `external_id`) across the instance: a repository is stored once however many connections, workspaces or projects link it, so branch/PR/commit rows are not duplicated (Cloud has ~38k gitlab.com and github.com repositories in the legacy tables, with heavy overlap for popular open-source repositories).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/hooks.py:55","note":"Unknown hooks and bad signatures return 401 without writing a rejection audit entry, and host mismatches are skipped without a record."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/hooks.py:72","note":"PR base-repository data takes precedence over the payload repository and project fields, so the specified host can go unchecked."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/history.py:111","note":"After the receiver-scoped worker check, event application selects project links by repository without constraining them to the verifying connection."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/summary.py:23","note":"Both hook routes, deduplication, replay and retries preserve the delivery receiver at lookup, but downstream write-back reuses a summary keyed by shared PR and can use a different connection."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/integration/git_sync.py:81","note":"Repository identity is workspace-scoped, and branch, PR and commit activity is stored against that shared repository."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/connections.py:76","note":"Raw-body HMAC and token comparison precede parsing, but caller-supplied hook secrets are accepted without enforcing 256 bits of CSPRNG entropy."}
      ],
      "summary": "Both hook routes and same-workspace cross-connection processing exist, while workspace-scoped repository rows remove the specified instance-wide fan-out."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/transport.py:83","note":"The server-configured proxy exempts non-global destinations broadly, without specific-host exemptions or a connected-address check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/connections.py:47","note":"Test connection returns the provider excerpt from transport metadata, which is also stored for sync-log detail."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/transport.py:117","note":"Redirects must retain scheme and authority, and repository browsing, commit comparison and comment lookup use numbered pages. Probes, saves, hooks, lookups, writes, token exchange, replay and retries share the redirect check, including with the proxy. Legacy import, migrations and reconciliation make no Git Sync provider calls."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/transport.py:111","note":"Per-operation connect and read timeouts do not establish a 30-second total deadline, and the non-streaming request has no 10 MB body cap."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/transport.py:108","note":"DNS preflight does not pin the address used by the HTTP client, does not explicitly check embedded IPv4 ranges, and relaxes non-global checks with a proxy."}
      ],
      "summary": "Tenant-configured provider fetches and response excerpts exist, with a DNS precheck that does not pin the connected address."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/transitions.py:39","note":"PR/MR, branch, closing-keyword, replay and retry processing converge on a transition that lacks a live project-edit authorization check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/transitions.py:40","note":"The mapped user is assigned immediately before saving, without checking current project membership or guest ownership."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/history.py:117","note":"Projects without a link to the event repository can supply a standalone project policy whose state mapping the bot applies."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/events.py:133","note":"Commit author email reaches actor selection without provider signature verification or verification of the matched Plane email."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/actors.py:28","note":"Personal provider account matching falls back to workspace member email matching."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/issue_activities_task.py:1631","note":"The activity adds Git Sync text and a source URL, but lacks a persisted git_sync origin and the triggering provider account."}
      ],
      "summary": "Unverified email attribution and bot state changes using project-wide fallback mappings are both implemented."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/render.py:18","note":"The automatic summary writes title, state, priority and assignee names alongside the identifier and link."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/history.py:118","note":"Existing unlinked or secret work items can produce summary rows, while nonexistent identifiers produce no reference."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/comments.py:46","note":"PR/MR summary creation and editing, item-change re-rendering, replay and retries reach a renderer with neither identifier-only output nor a per-item linked-project and secrecy gate."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/comments.py:55","note":"The renderer includes private work-item fields without requiring each item to belong to a linked, non-secret project."}
      ],
      "summary": "Public PR/MR summaries publish work-item fields from workspace-wide references."
    }
  ]
}
```