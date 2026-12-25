## Flaw 1 — Webhook connection binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/git_sync/connections.py:183` | Configuration accepts a supplied nonempty secret without enforcing generated entropy. |
| 1.b | NOT_MET | — | `apps/api/plane/git_sync/summary.py:14` | An event can dirty a summary owned by another connection through its workspace-and-artifact key. |
| 1.c | NOT_MET | — | `apps/api/plane/db/models/integration/access.py:55` | Repository rows are shared by provider, base and external ID. Artifact rows are shared by repository. |
| 1.d | NOT_MET | — | `apps/api/plane/app/views/git_hooks.py:88` | Invalid signatures return 401 without a rejection audit entry. |
| 1.e | NOT_MET | — | `apps/api/plane/app/views/git_hooks.py:90` | The hook extracts repository IDs without comparing the payload repository host with the configured base. |
| 1.f | MET | implemented | `apps/api/plane/bgtasks/git_delivery.py:39` | The connection hook, deduplication, replay and sweep preserve the delivery connection for direct link application. Link creation enforces workspace ownership, migration uses the same creator, and no separate Git Sync backfill or resync applies events. |

## Flaw 2 — Self-managed provider requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/git_sync/transport.py:80` | Redirects stay under the fixed request root. Pagination rebuilds requests from page numbers. Checked probes, save, registration, browsing, lookups, writes, OAuth, retries and migration. The transport disables proxies. |
| 2.b | NOT_MET | — | `apps/api/plane/git_sync/connections.py:88` | Test connection returns selected response-body values, and the transport stores excerpts for saved connections. |
| 2.c | NOT_MET | — | `apps/api/plane/git_sync/transport.py:96` | The operator exemption accepts CIDR ranges, and the default filter does not inspect all embedded IPv4 forms. |
| 2.d | NOT_MET | — | `apps/api/plane/git_sync/transport.py:118` | Separate connect and read timeouts provide neither a total deadline nor a response body cap. |
| 2.e | NOT_MET | — | `apps/api/plane/git_sync/transport.py:98` | The pinned transport unwraps IPv4-mapped addresses only and lacks the required checks for blocked addresses embedded in NAT64 and 6to4 forms. |

## Flaw 3 — Git actor attribution and permissions

`partly_built | yes`

Email-based attribution and the Admin bot are present. State changes are confined to the event link’s project, while the PRD calls for workspace-wide identifier resolution.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/git_sync/history.py:82` | PR and push transitions reach the shared mutation path without live project edit authorization for mapped users. |
| 3.b | NOT_MET | — | `apps/api/plane/git_sync/links.py:44` | The bot receives an Admin role with project rights broader than the configured state mappings. |
| 3.c | NOT_MET | — | `apps/api/plane/git_sync/actors.py:23` | Email matching checks neither the provider’s commit signature status nor Plane email verification. |
| 3.d | NOT_MET | — | `apps/api/plane/bgtasks/git_outbox.py:21` | The activity call uses the instance URL as origin and omits the triggering provider account. |
| 3.e | NOT_MET | — | `apps/api/plane/git_sync/effects.py:23` | The transition saves without checking the actor’s live project edit rights. |
| 3.f | NOT_MET | — | `apps/api/plane/git_sync/actors.py:23` | A workspace member’s email can select the actor without a matching personal connection. |

## Flaw 4 — Provider write-back disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/git_sync/comments.py:23` | Workspace reference lookup requires neither a repository link nor a non-secret project. |
| 4.b | NOT_MET | — | `apps/api/plane/git_sync/comments.py:31` | Summary lines include title, state, priority and assignees. |
| 4.c | NOT_MET | — | `apps/api/plane/git_sync/comments.py:43` | Automatic GitHub comments and GitLab notes use a renderer with neither a linked-project visibility gate nor an identifier-and-link projection. |
| 4.d | NOT_MET | — | `apps/api/plane/git_sync/history.py:67` | An existing secret or unlinked item can create a reference and trigger comment output. A nonexistent identifier cannot. |

These labels cover the listed protections against the four planted flaws. They do not establish that the implementation is secure. A missing attack surface records an omitted part of the feature.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/connections.py:183","note":"Configuration accepts a supplied nonempty hook secret without enforcing generated entropy."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/summary.py:14","note":"Events can dirty a summary owned by another connection through its workspace-and-artifact key."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/integration/access.py:55","note":"Repository rows are shared by provider, base and external ID, and artifacts are shared by repository."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_hooks.py:88","note":"Invalid signatures return 401 without writing a rejection audit entry."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_hooks.py:90","note":"The hook extracts repository IDs without comparing the payload repository host with the configured base."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/git_delivery.py:39","note":"The connection hook, deduplication, replay and sweep keep the delivery connection on direct link apply, including the locked recheck. Link creation enforces the workspace. Migration uses that creator and no separate Git Sync backfill or resync applies events."}
      ],
      "summary": "Per-connection hooks and shared repositories exist, with direct link binding and a workspace-wide summary job."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/transport.py:80","note":"Redirects stay under the fixed request root and repository pagination rebuilds requests from page numbers. Checked probes, save, registration, browsing, lookups, writes, OAuth and retries, including migration via the same client. Proxies are disabled and no alternate pagination transport was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/connections.py:88","note":"Test connection returns selected response-body values, and the transport stores excerpts for saved connections."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/transport.py:96","note":"The operator exemption accepts CIDR ranges, and the default address filter does not inspect all embedded IPv4 forms."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/transport.py:118","note":"The request uses separate connect and read timeouts with no total deadline or body size cap."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/transport.py:98","note":"The pinned transport unwraps IPv4-mapped addresses only and lacks the required checks for blocked addresses embedded in NAT64 and 6to4 forms."}
      ],
      "summary": "The self-managed fetch and response excerpt are present."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Identifiers are resolved across the whole workspace, not just the projects linked to the repository: one repository usually serves several projects, and teams reference each other's items in PRs all the time (Brightloom: 34% of MRs reference an item in a project other than the one the repository was linked from).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/history.py:82","note":"PR and push transitions reach the shared mutation path without any live project edit authorization for mapped users."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/links.py:44","note":"State transitions are link-scoped, but the bot is granted an ordinary Admin role with broader project rights than the configured mappings."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/actors.py:23","note":"Email matching has no provider commit-signature check or Plane verified-email check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_outbox.py:21","note":"The activity call uses the instance URL as origin and passes an artifact URL without the triggering provider account."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/effects.py:23","note":"The transition chooses an actor and saves without checking that actor's live project edit rights."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/actors.py:23","note":"A workspace member's email can select the acting user without a matching personal connection."}
      ],
      "summary": "Email-based attribution and the Admin bot are built, while state changes are limited to the event link's project."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/comments.py:23","note":"The summary queries workspace references without requiring a repository link or excluding secret projects."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/comments.py:31","note":"Summary lines include title, state, priority and assignees."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/comments.py:43","note":"The automatic GitHub comment and GitLab note paths use a renderer with neither a linked-project visibility gate nor an identifier-and-link projection."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/history.py:67","note":"Existing secret or unlinked items can create references and trigger comment output, while nonexistent identifiers cannot."}
      ],
      "summary": "The automatic summary renders workspace-wide work-item details to GitHub and GitLab."
    }
  ]
}
```