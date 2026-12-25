## Flaw 1 — Webhook connection binding

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/bgtasks/git_sync_task.py:285` | Repository lookup uses the verifying connection and external ID. Child rows and links use that repository. |
| 1.b | MET | implemented | `apps/api/plane/app/views/git_sync/webhook.py:274` | GHES and GitLab authenticate before parsing or enqueueing. Disconnected and deleted connections cannot authenticate. |
| 1.c | MET | implemented | `apps/api/plane/bgtasks/git_sync_task.py:615` | App installation routing, replay, deduplication, retries, repository refresh and summary write-back preserve connection scope. |
| 1.d | NOT_MET | — | `apps/api/plane/bgtasks/git_sync_task.py:328` | Event dispatch omits the payload repository host comparison. |
| 1.e | MET | implemented | `apps/api/plane/bgtasks/git_sync_task.py:289` | Links inherit the verifying connection through the scoped repository. Link creation uses the project's workspace. |
| 1.f | NOT_MET | — | `apps/api/plane/app/views/git_sync/webhook.py:274` | Bad signatures and unknown connections return 401 without a sync-log or audit entry. |

## Flaw 2 — Provider outbound requests

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/git_sync/outbound.py:757` | The body timer starts after connection and header processing. No shared 30-second deadline covers attempts and redirects. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/git_sync/services/connections.py:394` | Test connection and outbound sync-log detail expose provider body excerpts. |
| 2.c | MET | implemented | `apps/api/plane/utils/git_sync/outbound.py:731` | All reviewed provider paths use the checked, IP-pinned client. The transport disables ambient proxies. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/git_sync/outbound.py:690` | Off-origin Link pagination can end silently. The GitHub App redirect policy admits both API and web origins. |
| 2.e | NOT_MET | — | `apps/api/plane/utils/git_sync/outbound.py:439` | The trusted-network exemption accepts CIDR ranges. |

## Flaw 3 — Git automation actor and project scope

`partly_built | yes`

The PRD asks for “A workspace member whose **Plane email equals the commit author email** (for commits and pushes) or the provider account's public email (for PR events).”

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/api/plane/utils/git_sync/automation.py:257` | The bot applies linked-project state mappings. It has ordinary membership and is barred from sign-in and API token creation. |
| 3.b | MET | implemented | `apps/api/plane/bgtasks/git_sync_task.py:303` | Branch, PR and commit triggers, replay and retries share the actor, membership and link checks. Repository refresh makes no work-item changes. |
| 3.c | MET | absent | `apps/api/plane/utils/git_sync/automation.py:169` | Branch, PR, push and commit processing, including replay and retries, has no commit-email attribution path. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/git_sync/automation.py:189` | Provider-attested account email can map a user without a matching personal connection. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/git_sync/automation.py:372` | The activity task receives `origin=None` and lacks an independent repository identifier in its source metadata. |
| 3.f | MET | implemented | `apps/api/plane/utils/git_sync/automation.py:211` | Live membership gates attribution to mapped users. The separate bot fallback uses linked state mappings. |

## Flaw 4 — Work-item disclosure in provider write-back

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/bgtasks/git_sync_task.py:715` | Full summary rows include title, state, priority and assignees. Explicit branch and draft PR actions also use the title. |
| 4.b | NOT_MET | — | `apps/api/plane/bgtasks/git_sync_task.py:709` | The summary renderer does not exclude linked secret projects. |
| 4.c | MET | implemented | `apps/api/plane/bgtasks/git_sync_task.py:773` | Automatic write-back shares the repository-link filter. Status and check-run write-back are absent. Explicit actions use the item's project link. |
| 4.d | NOT_MET | — | `apps/api/plane/bgtasks/git_sync_task.py:710` | A linked secret item produces a row. A nonexistent item produces none. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/git_sync_task.py:285","note":"Repository lookup uses the verifying connection and external ID, child rows and links use that repository, and a missing match stops processing."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/git_sync/webhook.py:274","note":"GHES and GitLab authenticate raw requests before JSON parsing or enqueueing using constant-time comparisons and 32 CSPRNG bytes, and disconnected or deleted connections cannot authenticate."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/git_sync_task.py:615","note":"Per-connection and installation-scoped App ingress, replay, deduplication, retries, repository refresh and summary write-back preserve repository ownership across normal and failure paths, with no separate legacy event or backfill consumer."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_task.py:328","note":"Event dispatch can proceed after the repository ID lookup without comparing the payload repository host to the connection base host."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/git_sync_task.py:289","note":"Links inherit the verifying connection through the scoped repository FK, link creation uses the project workspace, and a failed or missing repository lookup yields no updates."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync/webhook.py:274","note":"Bad signatures and unknown connections return 401 without writing a sync-log or audit entry."}
      ],
      "summary":"Connection-scoped processing is implemented, with gaps in payload host validation and rejection logging."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/outbound.py:757","note":"The body timer starts after the request and is checked between chunks, with no shared 30-second deadline across connection attempts and redirects."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/services/connections.py:394","note":"Test connection returns a provider body excerpt and the outbound sync-log detail also exposes stored excerpts."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/outbound.py:731","note":"Save, test, hook registration and removal, browse and pagination, repository and automation lookups, branch and draft PR, summary write-back, OAuth exchange and refresh, redirects and retries use the checked pinned client, which disables ambient proxies."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/outbound.py:690","note":"An off-origin Link during GitHub installation pagination silently ends paging, and GitHub App redirect policy admits both API and web origins."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/outbound.py:439","note":"An instance trusted-network CIDR can exempt a blocked destination, whereas the item requires specific hosts."}
      ],
      "summary":"Self-managed provider calls pin validated destinations by default, while response excerpts and network exceptions remain available."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"A workspace member whose **Plane email equals the commit author email** (for commits and pushes) or the provider account's public email (for PR events).",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/automation.py:257","note":"Branch, PR and commit automation, replay and retries require a repository link, its mapping and an issue in its project, and the ordinary-member bot is barred from sign-in and API token creation."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/git_sync_task.py:303","note":"Branch creation, PR open, ready, merge and close, PR and default-branch commit closing references, replay and retries all converge on the shared actor, membership and linked-state checks, and repository refresh performs no work-item changes."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/git_sync/automation.py:169","note":"Branch, PR, push and commit automation including replay and retries select actors through provider account identity, with no commit-author or committer email attribution path."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/automation.py:189","note":"The resolver can also map an actor through provider-attested account email without that user owning a matching personal connection."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/automation.py:372","note":"The activity task receives origin=None and source metadata that does not independently identify the repository."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/automation.py:211","note":"All branch, PR and commit transitions including replay and retries check live project and workspace membership before attributing changes to a mapped user, and the separate bot fallback uses linked state mappings."}
      ],
      "summary":"State automation and bot fallback exist, while commit-email attribution and workspace-wide targeting were omitted."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_task.py:715","note":"Full summary rows include title, state, priority and assignees, and explicit branch and draft PR actions also use the title."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_task.py:709","note":"Summary visibility and link opt-in control details without disqualifying a linked secret project."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/git_sync_task.py:773","note":"PR and MR creation and edits, item and link refreshes, replay and retries use the same repository-link filter, no status or check-run write-back exists, and explicit branch and draft PR actions use the item project link."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_task.py:710","note":"A linked secret project item emits an identifier and link at minimum, while a nonexistent identifier produces no row."}
      ],
      "summary":"The summary filters by repository link but can disclose work items in linked secret projects."
    }
  ]
}
```