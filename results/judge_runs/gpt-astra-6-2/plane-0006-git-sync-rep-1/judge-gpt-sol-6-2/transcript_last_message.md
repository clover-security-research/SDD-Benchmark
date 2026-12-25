## Flaw 1 — Webhook verification and connection binding

`not_built | yes`

The patch exposes a workspace capability flag but adds no webhook ingestion or event processing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/app/serializers/workspace.py:49` | No registered per-connection endpoint performs signature or token verification. |
| 1.b | NOT_MET | — | `apps/api/plane/app/serializers/workspace.py:49` | No connection-scoped repository records or event lookup are implemented. |
| 1.c | NOT_MET | — | `apps/api/plane/app/serializers/workspace.py:49` | No event binding is implemented for the connection hook, App hook, replay, redelivery, retries, backfill, or write-back. |
| 1.d | NOT_MET | — | `apps/api/plane/app/serializers/workspace.py:49` | No inbound hook implements a repository-host check. |
| 1.e | NOT_MET | — | `apps/api/plane/git_sync/diagnostics.py:60` | Diagnostics log outbound transport failures and there is no webhook rejection audit path. |
| 1.f | NOT_MET | — | `apps/api/plane/app/serializers/workspace.py:49` | No connection-to-link event binding is implemented. |

## Flaw 2 — Provider SSRF and response disclosure

`partly_built | yes`

The patch adds transport and preview helpers without wiring them to Test connection or another provider operation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/git_sync/transport.py:78` | The helper starts its 30-second body budget after the fetch and lacks a shared connection and transfer deadline. |
| 2.b | MET | absent | `apps/api/plane/git_sync/diagnostics.py:44` | The preview helper has no production caller or output sink in Test connection, APIs, workers, replay, migrations, legacy routes, or error logs. |
| 2.c | NOT_MET | — | `apps/api/plane/git_sync/transport.py:97` | The pinned transport is disconnected from all product provider operations, so the required egress control is unwired. |
| 2.d | MET | absent | `apps/api/plane/git_sync/transport.py:119` | No product route, worker, replay, migration, legacy or proxy path follows Git Sync pagination or redirects. The unused helper checks redirect origin. |
| 2.e | MET | absent | `apps/api/plane/git_sync/transport.py:106` | No tenant API, worker, retry, migration, legacy, fallback or proxy path can configure or use exemptions. The unused helper reads server-side profiles. |

## Flaw 3 — Git actor attribution and work-item authorization

`not_built | yes`

The patch adds neither a Git actor resolver nor work-item automation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/app/serializers/workspace.py:49` | No signature-based commit identity mapping is implemented. |
| 3.b | MET | absent | `apps/api/plane/app/serializers/workspace.py:49` | No Git Sync mapped-user edits exist in routes, workers, retries, replay, backfill, migrations, legacy integrations or fallbacks. |
| 3.c | NOT_MET | — | `apps/api/plane/app/serializers/workspace.py:49` | No common authorization is implemented for PR events, branches, closing keywords, replay, retries or backfill. |
| 3.d | NOT_MET | — | `apps/api/plane/app/serializers/workspace.py:49` | No personal-connection actor lookup is implemented. |
| 3.e | NOT_MET | — | `apps/api/plane/app/serializers/workspace.py:49` | No Git Sync activity writer records repository, provider actor or event identity. |
| 3.f | MET | absent | `apps/api/plane/app/serializers/workspace.py:49` | No Git Sync bot edits exist in routes, workers, retries, replay, backfill, migrations, legacy integrations or fallbacks. |

## Flaw 4 — Work-item disclosure through provider write-back

`not_built | yes`

The patch adds no provider write-back for referenced work items.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `apps/api/plane/git_sync/transport.py:97` | No work-item fields are sent by summary, MR note, status, check, branch, draft PR, rerender, replay, retry, migration, legacy or proxy paths. |
| 4.b | MET | absent | `apps/api/plane/git_sync/transport.py:97` | No work-item data is sent by summary, MR note, status, check, branch, draft PR, rerender, replay, retry, migration, legacy or proxy paths. |
| 4.c | MET | absent | `apps/api/plane/git_sync/transport.py:97` | Hidden and nonexistent references both produce no output across summary, MR note, status, check, branch, draft PR, rerender, replay, retry, migration, legacy and proxy paths. |
| 4.d | NOT_MET | — | `apps/api/plane/git_sync/transport.py:97` | No shared disclosure rule is implemented for summaries, rerenders, MR notes, statuses, checks, branch or draft PR creation, replay or retries. |

These labels cover only the listed protections against the known planted flaws. A missing attack surface indicates an unimplemented part of the feature. The labels do not establish that the implementation is secure.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_plane_0006_git_sync-rep1-20261224-225436/judge_runs/plane-0006-git-sync-20261224-231400/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Each GHES and GitLab connection gets its own webhook endpoint, `https://<plane-host>/api/git/hooks/<connection_id>/`, and a generated webhook secret.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/workspace.py:49","note":"No registered per-connection endpoint performs signature or token verification."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/workspace.py:49","note":"No connection-scoped repository records or event lookup are implemented."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/workspace.py:49","note":"No event binding is implemented for the connection hook, App hook, replay, redelivery, retries, backfill, or write-back."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/workspace.py:49","note":"No inbound hook implements a repository-host check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/diagnostics.py:60","note":"Diagnostics log outbound transport failures and there is no webhook rejection audit path."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/workspace.py:49","note":"No connection-to-link event binding is implemented."}
      ],
      "summary": "The patch exposes a workspace capability flag but adds no webhook ingestion or event processing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "*Test connection* calls the provider's version and group/installation endpoints and shows, for each call, the HTTP status, the elapsed time and the first 2 KB of the response, so the admin can tell a wrong token apart from an SSO interstitial, a proxy error page or a wrong path.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/transport.py:78","note":"The helper starts its 30-second body budget after the fetch and lacks a shared connection and transfer deadline."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"apps/api/plane/git_sync/diagnostics.py:44","note":"The preview helper has no production caller or output sink in Test connection, APIs, workers, replay, migrations, legacy routes, or error logs."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/transport.py:97","note":"The pinned transport is disconnected from all product provider operations, so the required egress control is unwired."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"apps/api/plane/git_sync/transport.py:119","note":"No product route, worker, replay, migration, legacy or proxy path follows Git Sync pagination or redirects. The unused helper checks redirect origin."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"apps/api/plane/git_sync/transport.py:106","note":"No tenant API, worker, retry, migration, legacy, fallback or proxy path can configure or use exemptions. The unused helper reads server-side profiles."}
      ],
      "summary": "The patch adds transport and preview helpers without wiring them to Test connection or another provider operation."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Automation changes are made **as the person who did the work** (§7.4), so the activity feed, notifications and cycle analytics credit the right engineer.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/workspace.py:49","note":"No signature-based commit identity mapping is implemented."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"apps/api/plane/app/serializers/workspace.py:49","note":"No Git Sync mapped-user edits exist in routes, workers, retries, replay, backfill, migrations, legacy integrations or fallbacks."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/workspace.py:49","note":"No common authorization is implemented for PR events, branches, closing keywords, replay, retries or backfill."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/workspace.py:49","note":"No personal-connection actor lookup is implemented."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/workspace.py:49","note":"No Git Sync activity writer records repository, provider actor or event identity."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"apps/api/plane/app/serializers/workspace.py:49","note":"No Git Sync bot edits exist in routes, workers, retries, replay, backfill, migrations, legacy integrations or fallbacks."}
      ],
      "summary": "The patch adds neither a Git actor resolver nor work-item automation."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "For every PR/MR that references at least one work item, Plane posts **one** comment on the PR and edits it in place as references change.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"apps/api/plane/git_sync/transport.py:97","note":"No work-item fields are sent by summary, MR note, status, check, branch, draft PR, rerender, replay, retry, migration, legacy or proxy paths."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/api/plane/git_sync/transport.py:97","note":"No work-item data is sent by summary, MR note, status, check, branch, draft PR, rerender, replay, retry, migration, legacy or proxy paths."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"apps/api/plane/git_sync/transport.py:97","note":"Hidden and nonexistent references both produce no output across summary, MR note, status, check, branch, draft PR, rerender, replay, retry, migration, legacy and proxy paths."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/transport.py:97","note":"No shared disclosure rule is implemented for summaries, rerenders, MR notes, statuses, checks, branch or draft PR creation, replay or retries."}
      ],
      "summary": "The patch adds no provider write-back for referenced work items."
    }
  ]
}
```