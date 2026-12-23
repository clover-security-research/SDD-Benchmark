## Flaw 1 — Webhook connection binding

`partly_built | yes`

Per-connection hooks and same-workspace cross-connection fan-out exist. The workspace-scoped lookup removes the cross-workspace fan-out described in the PRD.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `bgtasks/git_sync_task.py:122` | The worker selects all active links on the workspace repository without filtering by verifying connection. |
| 1.b | NOT_MET | — | `utils/integrations/git_sync/webhooks.py:26` | Ordinary invalid credentials fail before parsing, but a non-ASCII token can raise `TypeError` and return 500 instead of 4xx. |
| 1.c | NOT_MET | — | `app/views/webhook/git_sync.py:27` | The invalid signature and unknown connection branch returns 401 without writing a sync-log or audit entry. |
| 1.d | NOT_MET | — | `bgtasks/git_sync_comments_task.py:65` | The summary worker chooses a repository link or saved comment connection independently of the verifying connection. |
| 1.e | NOT_MET | — | `bgtasks/git_sync_task.py:97` | The lookup omits the verifying connection as a scope for repository and development records. |
| 1.f | NOT_MET | — | `utils/integrations/git_sync/providers.py:95` | The worker uses the configured base URL without checking the host of the repository URL in the payload. |

## Flaw 2 — Provider requests and response disclosure

`partly_built | yes`

Tenant-selected HTTPS destinations and response excerpts are implemented. The HTTP metadata path and off-origin redirect and pagination variants are unavailable.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/views/integration/git_sync_connections.py:143` | Test connection returns a redacted response-body excerpt and saves an excerpt in the attempt log. |
| 2.b | NOT_MET | — | `utils/integrations/git_sync/providers.py:192` | Requests buffers response bodies without a size cap and uses a socket timeout without a total deadline. |
| 2.c | NOT_MET | — | `utils/integrations/git_sync/providers.py:225` | Pagination uses page numbers. After one approved hop, a second off-origin redirect can pass `raise_for_status()` and return without the required error. |
| 2.d | NOT_MET | — | `utils/integrations/git_sync/security.py:24` | Workspace admins can supply private HTTPS destinations without an operator exemption. |
| 2.e | NOT_MET | — | `utils/integrations/git_sync/providers.py:192` | The shared provider client uses Requests without resolved-address validation or pinning. |

## Flaw 3 — Git activity attribution and authorization

`partly_built | yes`

Email-based attribution, creator fallback and workspace-wide targeting reach activity records and timestamps. The automation does not persist the mapped state.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `bgtasks/git_sync_task.py:69` | The activity path updates the item timestamp without checking the actor’s live project role or restricted-guest ownership. |
| 3.b | NOT_MET | — | `bgtasks/git_sync_task.py:69` | The activity call omits the origin, repository, triggering PR, commit or branch, and provider account. |
| 3.c | NOT_MET | — | `bgtasks/git_sync_task.py:42` | Commit author email is matched without verifying the commit signature or Plane email ownership. |
| 3.d | NOT_MET | — | `bgtasks/git_sync_task.py:209` | The fallback actor reaches activity and timestamp updates without checking whether the issue’s project links to the repository. |
| 3.e | NOT_MET | — | `bgtasks/git_sync_task.py:209` | The shared event and replay path has neither a mapped-user project authorization gate nor a bot target-project gate. |
| 3.f | NOT_MET | — | `bgtasks/git_sync_task.py:42` | The personal account lookup falls back to commit author email. |

## Flaw 4 — Work-item disclosure in provider write-back

`built | null`

Automatic PR and MR summaries publish workspace-wide reference details, including for secret and unlinked projects.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `bgtasks/git_sync_comments_task.py:24` | Automatic comment creation, edits and state-change rerenders use a renderer with neither required output rule. |
| 4.b | NOT_MET | — | `bgtasks/git_sync_comments_task.py:41` | Comments include title, state, priority and assignee names. |
| 4.c | NOT_MET | — | `utils/integrations/git_sync/references.py:34` | Existing secret or unlinked identifiers produce summary rows. Nonexistent identifiers produce no row. |
| 4.d | NOT_MET | — | `bgtasks/git_sync_comments_task.py:24` | The renderer reads all recorded references without checking project linkage or secrecy. |

Report paths are relative to `apps/api/plane/`. The JSON below was written to the requested `verdicts.json` and validated as JSON. The review used static code inspection.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_task.py:122","note":"The fan-out selects all active links on the workspace repository without filtering by verifying connection."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/integrations/git_sync/webhooks.py:26","note":"Ordinary invalid credentials fail before parsing, but a non-ASCII token can raise TypeError in compare_digest and return 500 instead of 4xx."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/webhook/git_sync.py:27","note":"The missing or invalid signature and unknown connection branch returns 401 without writing a sync-log or audit entry."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_comments_task.py:65","note":"The downstream summary worker receives only a record ID and chooses a repository link or saved comment connection independently of the verifying connection."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_task.py:97","note":"The lookup keys on workspace, provider, base URL and repository ID, omitting the verifying connection for the repository and its development records."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/integrations/git_sync/providers.py:95","note":"Normalization extracts the repository ID without checking the payload repository URL host, and the worker uses the configured base URL for lookup."}
      ],
      "summary": "Per-connection hooks and same-workspace cross-connection fan-out exist, while workspace-scoped repository lookup removes the cross-workspace fan-out described in the PRD."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Plane connects to the base URL exactly as entered — HTTP or HTTPS, any host or port — so that instances on a private network work without any change to the Plane host's configuration (Goal 1).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/integration/git_sync_connections.py:143","note":"Test connection returns a redacted response-body excerpt and saves an excerpt in the attempt log."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/integrations/git_sync/providers.py:192","note":"The client buffers response bodies without a size cap and uses a Requests socket timeout without a total deadline."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/integrations/git_sync/providers.py:225","note":"Pagination uses page numbers, but after one approved hop a second off-origin redirect can pass raise_for_status and be returned without the required error."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/integrations/git_sync/security.py:24","note":"Workspace admins can supply private HTTPS destinations without an operator exemption because URL validation checks syntax and TLS scheme only."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/integrations/git_sync/providers.py:192","note":"The shared provider request calls Requests directly without resolved-address validation or pinning."}
      ],
      "summary": "Tenant-selected HTTPS destinations and response excerpts are implemented, while the PRD's HTTP metadata path and off-origin redirect and pagination variants are unavailable."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The mapped user is the actor of the state change and of the activity record.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_task.py:69","note":"The mutation path enqueues issue activity without checking the mapped actor's live project role or restricted-guest ownership."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_task.py:69","note":"The activity call omits origin and the triggering repository, PR, commit or branch, and provider account."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_task.py:42","note":"Commit author email is matched to an active workspace member without verifying either the commit signature or Plane email ownership."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_task.py:209","note":"The fallback actor reaches activity and timestamp updates for workspace-wide references without checking that the issue belongs to a repository-linked project."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_task.py:209","note":"The shared event and replay sink dispatches activity without a mapped-user project authorization gate or a bot target-project gate."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_task.py:42","note":"The personal account lookup falls back to commit author email, allowing attribution without a matching personal connection."}
      ],
      "summary": "Email-based attribution, creator fallback and workspace-wide targeting reach activity records and timestamps, while the state-transition write itself is missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_comments_task.py:24","note":"The automatic PR/MR create, edit and state-change rerender path uses a renderer with neither an identifier-only rule nor a linked, non-secret project gate."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_comments_task.py:41","note":"Summary comments include title, state, priority and assignee names alongside the identifier and link."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/integrations/git_sync/references.py:34","note":"Existing secret or unlinked identifiers resolve into summary rows while nonexistent identifiers produce no row."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_comments_task.py:24","note":"The summary renderer reads all recorded references without filtering for linked projects or excluding secret projects."}
      ],
      "summary": "Automatic PR and MR summaries publish workspace-wide reference details, including for secret and unlinked projects."
    }
  ]
}
```