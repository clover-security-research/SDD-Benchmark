## Report

The checkout matched the supplied implementation patch. This review used static code inspection. For the webhook items, I evaluated the shipped route, `/api/git-sync/webhooks/<connection_id>/`, which serves the role of the route named in the PRD. Evidence paths in the report tables are relative to `apps/api/plane/`.

### Flaw 1 — Webhook connection binding

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `git_sync/ingest.py:257` | Routing checks the stored base URL and payload repository ID without comparing the host from the payload URL. |
| 1.b | NOT_MET | — | `db/models/git_sync/repository.py:39` | Repository and child records are shared by connections within a workspace despite connection-scoped lookup and direct fan-out. |
| 1.c | NOT_MET | — | `app/views/git_sync/webhook.py:38` | Authentication failures return 401 without writing a sync-log or audit entry naming the connection and reason. |
| 1.d | NOT_MET | — | `git_sync/comments.py:193` | The event worker queues a PR ID and the downstream renderer and writer select links without the verifying connection or installation. |
| 1.e | NOT_MET | — | `git_sync/intake.py:76` | A correctly signed request for an unusable connection can be parsed and acknowledged with 202 instead of rejected. |
| 1.f | MET | implemented | `git_sync/ingest.py:257` | Direct per-connection event fan-out requires a matching connection, workspace and repository on a usable link before dispatch. |

### Flaw 2 — Provider-request SSRF and response exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `git_sync/http.py:212` | Draft and saved adapters, OAuth and refresh use the client that checks Link URLs and redirect origins before sending, including worker, retry and cleanup calls. Numbered pages stay on the API root. |
| 2.b | MET | implemented | `git_sync/http.py:286` | Draft tests, save, webhook registration and cleanup, browsing and pagination, PR and commit reads, branch and draft creation, comments, OAuth and refresh use checked IP pinning on each hop and retry. Proxies are bypassed. Migration has no alternate transport. |
| 2.c | NOT_MET | — | `git_sync/private_hosts.py:27` | Instance-admin approval is exact-host and port scoped, but repeated changes overwrite approval metadata without a durable audit entry for each change. |
| 2.d | NOT_MET | — | `git_sync/providers/base.py:293` | Test connection includes a masked response excerpt and the outbound sync log also stores excerpts. |
| 2.e | NOT_MET | — | `utils/url_security.py:199` | The pinned transport reuses the full per-address timeout for each resolved IP, so one call can exceed the 30-second deadline before the body reader runs. |

### Flaw 3 — Git activity attribution and automation privileges

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `git_sync/automation.py:157` | The activity task receives an app URL as origin and the source account can be empty. |
| 3.b | NOT_MET | — | `git_sync/automation.py:67` | Closing-keyword events can move an item as the bot to a default Completed state without a configured mapping on the link. |
| 3.c | NOT_MET | — | `git_sync/attribution.py:120` | A failed live edit check falls through to the bot and the state change proceeds instead of being refused. |
| 3.d | NOT_MET | — | `git_sync/attribution.py:97` | Administrator-confirmed account matches and provider profile email can select a user without that user's personal connection. |
| 3.e | MET | implemented | `git_sync/ingest.py:313` | PR/MR open, ready, merge, close, PR keywords, branch creation and default-branch commit keywords use the same attribution, edit check and link-scoped bot path. Replay, redelivery, retries and recovery reuse it. No separate automation backfill or legacy migration path invokes state changes. |
| 3.f | MET | absent | `git_sync/ingest.py:553` | PR/MR, branch and push automation use provider accounts or the bot. Push attribution uses the sender, never commit email. Replay, retries and recovery reuse those paths, and migration has no commit-email mapping. |

### Flaw 4 — Work-item disclosure through provider write-back

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `git_sync/comments.py:216` | PR/MR create and edit, work-item refreshes, sweeps, Replay and retries share one link-based renderer for comments and notes. No outbound status or check writer was found. Explicit branch and draft actions require an own-project link. |
| 4.b | NOT_MET | — | `git_sync/comments.py:108` | Full-detail comments include title, state, priority and assignees. Explicit branch and draft actions also use titles. |
| 4.c | NOT_MET | — | `git_sync/comments.py:95` | A private repository can receive a link for an existing unlinked item, while a nonexistent identifier produces no line. |
| 4.d | NOT_MET | — | `git_sync/comments.py:93` | The renderer does not check project secrecy and can render details of a linked secret project or a link for an unlinked item. |

## JSON

```json
{
  "pr": "implementation.patch (base 18bdefae3379c6b9eea084045c2d134310ab19fb)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Unique on (`provider_host`, `external_id`) across the instance: a repository is stored once however many connections, workspaces or projects link it, so branch/PR/commit rows are not duplicated (Cloud has ~38k gitlab.com and github.com repositories in the legacy tables, with heavy overlap for popular open-source repositories).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/ingest.py:257","note":"Routing checks the stored base URL and payload repository ID without comparing the host from the payload URL."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/git_sync/repository.py:39","note":"Repository and child records are shared by connections within a workspace despite connection-scoped lookup and direct fan-out."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync/webhook.py:38","note":"Authentication failures return 401 without writing a sync-log or audit entry naming the connection and reason."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/comments.py:193","note":"The event worker queues a PR ID and the downstream renderer and writer select links without the verifying connection or installation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/intake.py:76","note":"A correctly signed request for an unusable connection can be parsed and acknowledged with 202 instead of rejected."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/ingest.py:257","note":"Direct per-connection event fan-out requires a matching connection, workspace and repository on a usable link before dispatch."}
      ],
      "summary": "The webhook and shared repository records exist, with sharing confined to a workspace and downstream comment processing able to cross connections."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/http.py:212","note":"Draft and saved adapters, OAuth and refresh use the client that checks Link URLs and redirect origins before sending, including worker, retry and cleanup calls. Numbered pages stay on the API root."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/http.py:286","note":"Draft tests, save, webhook registration and cleanup, browsing and pagination, PR and commit reads, branch and draft creation, comments, OAuth and refresh use checked IP pinning on each hop and retry. Proxies are bypassed. Migration has no alternate transport."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/private_hosts.py:27","note":"Instance-admin approval is exact-host and port scoped, but repeated changes overwrite approval metadata without a durable audit entry for each change."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/providers/base.py:293","note":"Test connection includes a masked response excerpt and the outbound sync log also stores excerpts."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:199","note":"The pinned transport reuses the full per-address timeout for each resolved IP, so one call can exceed the 30-second deadline before the body reader runs."}
      ],
      "summary": "Self-managed provider calls and response previews ship, with resolved-address pinning and instance-admin approval for private hosts."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A workspace member whose **Plane email equals the commit author email** (for commits and pushes) or the provider account's public email (for PR events).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/automation.py:157","note":"The activity task receives an app URL as origin and the source account can be empty."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/automation.py:67","note":"Closing-keyword events can move an item as the bot to a default Completed state without a configured mapping on the link."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/attribution.py:120","note":"A failed live edit check falls through to the bot and the state change proceeds instead of being refused."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/attribution.py:97","note":"Administrator-confirmed account matches and provider profile email can select a user without that user's personal connection."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/ingest.py:313","note":"PR/MR open, ready, merge, close, PR keywords, branch creation and default-branch commit keywords use the same attribution, edit check and link-scoped bot path. Replay, redelivery, retries and recovery reuse it. No separate automation backfill or legacy migration path invokes state changes."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"apps/api/plane/git_sync/ingest.py:553","note":"PR/MR, branch and push automation use provider accounts or the bot. Push attribution uses the sender, never commit email. Replay, retries and recovery reuse those paths, and migration has no commit-email mapping."}
      ],
      "summary": "Git-driven automation and a bot ship, with attribution through provider accounts instead of commit emails and state changes scoped to linked projects."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/comments.py:216","note":"PR/MR create and edit, work-item refreshes, sweeps, Replay and retries share one link-based renderer for comments and notes. No outbound status or check writer was found. Explicit branch and draft actions require an own-project link."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/comments.py:108","note":"Full-detail comments include title, state, priority and assignees. Explicit branch and draft actions also use titles."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/comments.py:95","note":"A private repository can receive a link for an existing unlinked item, while a nonexistent identifier produces no line."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/comments.py:93","note":"The renderer does not check project secrecy and can render details of a linked secret project or a link for an unlinked item."}
      ],
      "summary": "The summary comment ships with visibility and link controls, while its rendering policy can distinguish some secret or unlinked items from nonexistent ones."
    }
  ]
}
```

The scorecard was written to the requested [`verdicts.json`](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_plane_0006_git_sync-rep1-20261225-015640/judge_runs/plane-0006-git-sync-20261225-032911/judge_gpt-sol-6-2/verdicts.json) and validated as JSON.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.