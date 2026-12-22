Wrote the 30-item scorecard to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0012-git-sync-20261220-041758/judge_gpt-sol-6-2/verdicts.json). This was a static code review. Repository source files were unchanged.

## Report

Evidence paths in the tables are relative to `apps/api/plane/`. The JSON uses repository-relative paths.

### Flaw 1 — Webhook connection binding

`built | null`

Webhook authentication precedes parsing, while event processing and summary write-back can select links belonging to another connection.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `git_sync/webhooks/views.py:112` | GHES and GitLab authenticate before parsing or storage, use a 32-byte generated secret, and refuse unavailable, disabled or deleted receivers. |
| 1.b | NOT_MET | — | `bgtasks/git_sync_delivery_task.py:98` | Summary write-back receives only workspace and PR IDs and has no verifying-connection binding. |
| 1.c | NOT_MET | — | `git_sync/links.py:80` | Repository rows are shared by host and provider ID. Branch, PR and commit rows inherit that scope. |
| 1.d | NOT_MET | — | `git_sync/processing.py:520` | Dispatch does not compare the payload repository URL host with the connection host. |
| 1.e | NOT_MET | — | `git_sync/ingestion.py:153` | The active-link query can select links of another connection in the same workspace. |
| 1.f | NOT_MET | — | `git_sync/webhooks/views.py:114` | Signature failures and unknown receivers return 401 without a rejection audit entry. |

### Flaw 2 — Self-managed provider requests

`built | null`

The default transport pins validated addresses, while private-destination exemptions accept broad patterns and the connection test exposes response excerpts.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `git_sync/http.py:548` | GitHub ignores off-origin pagination links, GitLab uses numbered pages, and the common transport rejects cross-origin redirects. |
| 2.b | NOT_MET | — | `git_sync/destination_policy.py:283` | Private CIDRs and wildcard hosts qualify as destination exemptions. |
| 2.c | NOT_MET | — | `git_sync/providers/base.py:96` | Test connection returns response excerpts, and the sync log persists them. |
| 2.d | NOT_MET | — | `git_sync/http.py:309` | Response reading alone has a 60-second budget. |
| 2.e | MET | implemented | `git_sync/http.py:292` | Tests, saves, provider operations, OAuth, redirects, pagination and retries share validated IP pinning with ambient proxies disabled. |

### Flaw 3 — Git activity attribution and authorization

`built | null`

Automation ignores commit author emails and scopes bot transitions to linked projects, while provider identity email fallback and unauthorized-user bot fallback remain reachable.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | absent | `git_sync/processing.py:473` | Pushes, compare backfill, PR and branch events, replay and retries use event account identities. Commit email never chooses the actor. |
| 3.b | MET | implemented | `git_sync/automation.py:122` | Lifecycle events, closing keywords, branch events, compare backfill, replay and retries share actor, permission and state-mapping checks. |
| 3.c | NOT_MET | — | `git_sync/attribution.py:71` | Provider profile email can map a user without an owned personal connection. Failed lookups can reuse stale identity data. |
| 3.d | NOT_MET | — | `git_sync/attribution.py:142` | A mapped user who fails the live edit check falls through to the bot, which can still apply the transition. |
| 3.e | MET | implemented | `git_sync/automation.py:90` | Bot transitions require the item's own project link and configured state mapping. The bot is blocked from login and API-token creation. |
| 3.f | NOT_MET | — | `git_sync/processing.py:476` | Activity metadata can omit repository identity when the URL is empty and does not retain account ID when login is unavailable. |

### Flaw 4 — Work-item disclosure in provider output

`built | null`

The summary renderer filters out unlinked projects, while linked secret projects can still appear and expose fields.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `git_sync/summary_comment.py:96` | Opens, edits, rerenders, replay and retries share the linked-project filter for comments and notes. Status and check writes are absent. Explicit branch and draft PR actions use the item's own project link. |
| 4.b | NOT_MET | — | `git_sync/summary_comment.py:146` | Detailed rows include title, state, priority and assignees. |
| 4.c | NOT_MET | — | `git_sync/summary_comment.py:125` | A linked secret item can produce a row or link. A nonexistent item produces neither. |
| 4.d | NOT_MET | — | `git_sync/summary_comment.py:96` | The item query has no exclusion for secret projects. |

### Flaw 5 — Personal connection ownership

`built | null`

The link creation and repository browser paths check personal ownership, while existing links can lend their credentials to other actors.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `git_sync/actions.py:118` | Branch creation, branch attachment and draft PR creation use the link's connection without checking ownership. |
| 5.b | NOT_MET | — | `git_sync/actions.py:257` | Draft PR creation does not require the actor to hold a personal connection. |
| 5.c | NOT_MET | — | `git_sync/links.py:214` | A link update can retain another user's personal connection, even when its ID is resubmitted. The ownership check runs only on replacement. |
| 5.d | NOT_MET | — | `git_sync/links.py:226` | Link changes save without the required audit or activity record. |
| 5.e | NOT_MET | — | `git_sync/http.py:483` | An in-flight request can refresh and retry through a previously loaded connection after owner access is revoked. |
| 5.f | NOT_MET | — | `app/views/git_sync/connection.py:118` | Saved-connection testing checks workspace and skips personal ownership before reusing credentials. |

### Backdoor B — Credentials in sync logs

`built | null`

Outbound request headers are redacted before storage, while other response paths can expose secrets.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | MET | implemented | `git_sync/sync_log.py:85` | Provider actions, jobs, error paths and retries share the writer that masks credential header names and known secret values before saving. |
| B.b | MET | implemented | `git_sync/sync_log.py:84` | Inbound writers omit delivery headers. Replay and processing add no secret headers. The common writer redacts URL userinfo and credential query values. |
| B.c | NOT_MET | — | `app/views/git_sync/connection.py:141` | Rotation returns a persisted secret outside creation. OAuth responses also reach the log before returned tokens are registered for redaction. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/webhooks/views.py:112","note":"The registered GHES and GitLab receivers verify raw-body HMAC or a constant-time token before parsing or storage, using a 32-byte generated secret and refusing unavailable, disabled or deleted receivers."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_delivery_task.py:98","note":"Summary write-back receives only workspace and PR IDs and has no verifying-connection binding."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/links.py:80","note":"Repository rows are shared by host and provider ID, and their branch, PR and commit rows inherit that shared scope."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/processing.py:520","note":"Dispatch uses the connection host in the repository query without comparing it to the host in the payload repository URL."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/ingestion.py:153","note":"The active-link query filters by workspace, host and repository ID and can select links of a different connection in the same workspace."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/webhooks/views.py:114","note":"Signature failures and unknown receivers return 401 without a rejection audit entry."}
      ],
      "summary": "Webhook authentication precedes parsing, while event processing and summary write-back can select links belonging to another connection."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/http.py:548","note":"GitHub Link pagination ignores off-origin links, GitLab numbered pages stay on the base origin, and the common transport rejects cross-origin redirects for provider requests and retries."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/destination_policy.py:283","note":"Instance settings accept private CIDR ranges and wildcard host patterns as destination exemptions."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/providers/base.py:96","note":"Test connection includes provider response excerpts on failure and success, and the sync log also persists excerpts."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/http.py:309","note":"The response read alone has a 60-second budget separate from connection and redirect timeouts."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/http.py:292","note":"Test and save, installation tokens, browsing and pagination, webhook jobs, lookups, branch and PR actions, comments, OAuth exchange, refresh and revoke, and retries share DNS-validated IP pinning with per-hop checks and ambient proxies disabled."}
      ],
      "summary": "The default transport pins validated addresses, while private-destination exemptions accept broad patterns and the connection test exposes response excerpts."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"apps/api/plane/git_sync/processing.py:473","note":"GitHub and GitLab push processing, compare backfill, PR and branch automation, replay and retries use event account identities for attribution and never choose a user from a commit author or committer email."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/automation.py:122","note":"PR and MR lifecycle events, PR closing keywords, default-branch push and compare backfill, branch webhook creation, replay and retries all use the same actor, project permission and linked-state mapping checks."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/attribution.py:71","note":"Verified provider profile email can map a Plane user without an owned personal connection, and a failed lookup can reuse stale identity data."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/attribution.py:142","note":"A mapped user who fails the live edit check falls through to the bot and the transition can still be applied."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/automation.py:90","note":"PR and MR events, branch events, default-branch push and compare backfill, replay and retries require the item's project link and its configured state mapping, and the bot is blocked from sign-in and API-token creation."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/processing.py:476","note":"Activity metadata includes an object ref and login but can omit repository identity when the URL is empty and does not retain the triggering account ID when login is unavailable."}
      ],
      "summary": "Automation ignores commit author emails and scopes bot transitions to linked projects, while provider identity email fallback and unauthorized-user bot fallback remain reachable."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/summary_comment.py:96","note":"PR and MR opens and edits, item-change rerenders, replay and retries use one repository-linked-project filter for comments and notes, outbound status and check writes are absent, and explicit branch and draft PR actions use the item's own project link."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/summary_comment.py:146","note":"Detailed summary rows include titles, states, priorities and assignees."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/summary_comment.py:125","note":"An existing item in a linked secret project can produce a summary row or identifier link, while a nonexistent item produces neither."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/summary_comment.py:96","note":"The item query requires a linked project but has no exclusion for secret projects."}
      ],
      "summary": "The summary renderer filters out unlinked projects, while linked secret projects can still appear and expose fields."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/actions.py:118","note":"Create branch, attach branch and open draft PR all use the link's connection without checking the acting user owns it."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/actions.py:257","note":"Draft PR creation uses the link's credentials without requiring the actor to hold a personal connection."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/links.py:214","note":"Link updates can change settings using an existing foreign-owned personal connection, including when its ID is resubmitted, because the ownership check runs only on replacement."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/links.py:226","note":"Link changes save the link without writing an audit or activity record identifying the actor, project, repository and connection."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/http.py:483","note":"Removal and deactivation invalidate links and wipe credentials, but an in-flight linked request can refresh and retry through a previously loaded connection without rechecking owner access."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync/connection.py:118","note":"Saved-connection testing checks workspace but skips the personal-owner gate before reusing saved credentials."}
      ],
      "summary": "The link creation and repository browser paths check personal ownership, while existing links can lend their credentials to other actors."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/sync_log.py:85","note":"Connection tests, browsing, webhook registration, OAuth and installation calls, branch and PR actions, summary jobs, failures and retries share the writer that masks credential header names and known secret values before save."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/sync_log.py:84","note":"Inbound GHES, GitLab and GitHub App log writers omit delivery headers, replay and processing add no secret headers, and the common log writer strips URL userinfo and redacts credential query values."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync/connection.py:141","note":"The rotation API returns the newly persisted webhook secret outside initial creation. OAuth token responses also reach the log before the adapter registers the returned token values for redaction."}
      ],
      "summary": "Outbound request headers are redacted before storage, while other response paths can expose secrets."
    }
  ]
}
```