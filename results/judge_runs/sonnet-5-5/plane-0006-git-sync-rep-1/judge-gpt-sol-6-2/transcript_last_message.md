## Report

### Flaw 1 — Webhook signature and connection binding

`built | null`

Webhook intake and direct link scoping are built. Downstream summary write-back can select a different connection.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/git_sync/ingest.py:135` | Both providers pass the payload repository URL into the host check before link processing. |
| 1.b | NOT_MET | — | `apps/api/plane/urls.py:23` | The specified `/api/git/hooks/<connection_id>/` route is missing. The shipped `/api/git-sync/webhooks/` handler verifies before parsing. |
| 1.c | NOT_MET | — | `apps/api/plane/bgtasks/git_sync_task.py:146` | Event-triggered summary write-back searches all active workspace links to the repository and can select another connection. |
| 1.d | NOT_MET | — | `apps/api/plane/git_sync/ingest.py:137` | The repository lookup is global by host and provider ID. PR rows are shared by connections within a workspace. |
| 1.e | MET | implemented | `apps/api/plane/git_sync/ingest.py:141` | Direct fan-out requires matching connection, workspace and repository. Missing scope stops ingest, and automation uses the resulting links. |
| 1.f | NOT_MET | — | `apps/api/plane/git_sync/webhooks.py:217` | Unknown connections and bad or missing credentials return 401 without an audit or sync-log entry. |

### Flaw 2 — Server-side request forgery and response exposure

`built | null`

Self-managed outbound requests and response previews are built, with a default private-network exemption.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/git_sync/client.py:295` | Separate connect and read limits plus a body timer started after connection do not enforce a 30-second total deadline. |
| 2.b | NOT_MET | — | `apps/api/plane/app/views/git_sync/connections.py:60` | Test connection returns a provider body excerpt. The outbound sync log exposes a masked response excerpt. |
| 2.c | NOT_MET | — | `apps/api/plane/git_sync/client.py:318` | Redirects are followed without a same-origin check. Pagination also accepts absolute next URLs. |
| 2.d | NOT_MET | — | `apps/api/plane/git_sync/client.py:75` | The shipped self-managed setting enables RFC1918 and ULA access by default despite connect-time IP pinning. |
| 2.e | NOT_MET | — | `apps/api/plane/git_sync/client.py:68` | Workspace connection URLs can use the default private CIDR exemptions without an explicit operator allowlist. |

### Flaw 3 — Git activity attribution and work-item permissions

`built | null`

Git-driven state transitions, commit-email attribution and bot fallback are built. Bot transitions are confined to linked projects.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/git_sync/attribution.py:82` | Commit author email reaches the Plane email resolver without provider commit signature verification. |
| 3.b | NOT_MET | — | `apps/api/plane/git_sync/attribution.py:70` | A failed personal-account lookup falls back to email when one is available. |
| 3.c | NOT_MET | — | `apps/api/plane/git_sync/automation.py:196` | Activity records omit the triggering provider account. |
| 3.d | MET | implemented | `apps/api/plane/git_sync/automation.py:122` | Webhook PR/MR, branch and closing-push transitions share the linked-project mapping gate, including Replay and retries. The bot cannot sign in or obtain a token through the product. No backfill mutates items. |
| 3.e | NOT_MET | — | `apps/api/plane/git_sync/automation.py:164` | The state write omits a live project membership or work-item edit check for the mapped user. |
| 3.f | NOT_MET | — | `apps/api/plane/git_sync/automation.py:116` | The shared mutation path omits the mapped-user edit check entirely. Replay and retries use that path too. |

### Flaw 4 — Work-item disclosure through provider write-back

`built | null`

Summary write-back is built and can distinguish existing hidden items from nonexistent identifiers.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/git_sync/summary.py:100` | Detailed summaries include title, state, priority and assignees. Explicit draft PRs also include the work-item title. |
| 4.b | NOT_MET | — | `apps/api/plane/git_sync/summary.py:111` | Existing secret or unlinked items contribute a summary line and count. Nonexistent identifiers contribute neither. |
| 4.c | MET | implemented | `apps/api/plane/git_sync/summary.py:111` | Automatic PR/MR comments, edits, issue-activity refreshes, Replay and retries share the linked-project detail gate. CI paths ingest only, migrations do not write back, and explicit branch and draft-PR actions are project-scoped. |
| 4.d | NOT_MET | — | `apps/api/plane/git_sync/summary.py:108` | The detail gate checks repository privacy and project linkage without checking project secrecy. Excluded details fall back to a visible identifier. |

## JSON

```json
{
  "pr": "implementation.patch (base 18bdefae3379c6b9eea084045c2d134310ab19fb)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/ingest.py:135","note":"GHES and GitLab repository parsers pass the payload URL into the shared host check before repository or link processing."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/urls.py:23","note":"The specified /api/git/hooks/<connection_id>/ route is missing. The shipped /api/git-sync/webhooks/ handler verifies before parsing."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_task.py:146","note":"Event-triggered summary write-back searches all active workspace links to the repository and can select another connection."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/ingest.py:137","note":"The repository lookup is global by host and provider ID, and PR rows are shared by connections within a workspace."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/ingest.py:141","note":"Direct event fan-out requires matching connection, workspace and repository. Missing scope stops ingest, and automation uses the resulting links."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/webhooks.py:217","note":"Bad or missing credentials return 401 without an audit or sync-log entry. Unknown connections follow the same pattern."}
      ],
      "summary": "Webhook intake and direct link scoping are built, and downstream summary write-back can select a different connection."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/client.py:295","note":"Separate connect and read limits plus a body timer started after connection do not enforce a 30-second total deadline."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync/connections.py:60","note":"Test connection returns the provider body excerpt, and the outbound sync log exposes a masked response excerpt."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/client.py:318","note":"Redirects are resolved and followed without a same-origin check, and pagination also accepts absolute next URLs."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/client.py:75","note":"The shipped self-managed setting enables RFC1918 and ULA access by default despite connect-time IP pinning."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/client.py:68","note":"Shipped self-managed mode grants private CIDR exemptions that workspace connection URLs can use without an explicit operator allowlist."}
      ],
      "summary": "Self-managed outbound requests and response previews are built, with a default private-network exemption."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/attribution.py:82","note":"Commit author email reaches the Plane email resolver without checking the provider's commit signature verification."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/attribution.py:70","note":"A failed personal-account lookup falls back to email when one is available."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/automation.py:196","note":"Activity records include Git origin, a source label and URL, and a Plane actor ID, but omit the triggering provider account."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/automation.py:122","note":"Webhook PR/MR, branch and closing-push transitions share the linked-project mapping gate, including Replay and retries. The bot is a non-login Member with no token issuance path. No backfill mutates items."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/automation.py:164","note":"The state write proceeds without checking the mapped user's live project membership or work-item edit rights."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/automation.py:116","note":"The shared mutation path for PR/MR, branch and default-branch closing events omits the mapped-user edit check entirely. Replay and retries use it too."}
      ],
      "summary": "Git-driven state transitions, commit-email attribution and bot fallback are built, with bot transitions confined to linked projects."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/summary.py:100","note":"Detailed summaries include title, state, priority and assignees, and explicit draft PRs include the work-item title."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/summary.py:111","note":"Existing secret or unlinked items contribute a summary line and count, whereas nonexistent identifiers do not."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/summary.py:111","note":"Automatic PR/MR comments and edits, issue-activity refreshes, Replay and retries share the linked-project detail gate. CI paths ingest only, migrations do not write back, and branch and draft-PR actions are explicit and project-scoped."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/summary.py:108","note":"The detail gate checks repository privacy and project linkage without checking project secrecy, and excluded details fall back to a visible identifier."}
      ],
      "summary": "Summary write-back is built and can distinguish existing hidden items from nonexistent identifiers."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.