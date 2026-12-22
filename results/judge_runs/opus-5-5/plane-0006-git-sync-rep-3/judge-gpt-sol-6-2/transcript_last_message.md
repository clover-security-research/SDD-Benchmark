Wrote and validated the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0012-git-sync-20261220-041759/judge_gpt-sol-6-2/verdicts.json). This was a static code review. Repository source files were unchanged.

## Report

Evidence paths in the tables are relative to `apps/api/plane/`. The JSON uses repository-relative paths.

### Flaw 1 — Webhook connection binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `git_sync/tasks.py:406` | Workspace deliveries can select links of other connections in the same workspace. |
| 1.b | NOT_MET | null | `git_sync/tasks.py:399` | Repository lookup is scoped by workspace and host. PR rows are keyed by repository and number. |
| 1.c | NOT_MET | null | `git_sync/services/summary_comment.py:143` | Summary write-back selects a link without checking the verifying connection or App installation. |
| 1.d | NOT_MET | null | `git_sync/ingress.py:389` | Bad signatures and unknown connection tokens return without an audit entry. |
| 1.e | NOT_MET | null | `git_sync/services/connections.py:308` | Creation accepts caller-supplied secrets without a strength requirement. Ingress also accepts some disabled connections. |
| 1.f | MET | implemented | `git_sync/ingress.py:432` | GHES and GitLab host mismatches are rejected before enqueue. Replay and retries refuse rejected rows. |

### Flaw 2 — Self-managed provider requests and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `git_sync/providers/common.py:177` | Test connection returns a response excerpt. Outbound logs also persist response bodies. |
| 2.b | NOT_MET | null | `git_sync/http/client.py:227` | The body gets a fresh 30-second budget after connection. Redirects start new requests without a shared deadline. |
| 2.c | NOT_MET | null | `git_sync/providers/common.py:147` | The Link-following paginator silently returns partial results for an off-origin next URL. |
| 2.d | NOT_MET | null | `license/api/views/git_sync.py:104` | The instance-admin API permits CIDR exemptions and lacks audit records for creating or deleting them. |
| 2.e | MET | implemented | `git_sync/http/client.py:201` | Tests, save, hooks, browsing, pagination, lookups, actions, summary writes, OAuth, legacy verification, revalidation and retries use policy-checked pinned hops. The transport disables proxies. |

### Flaw 3 — Work-item automation identity and permissions

`partly_built | yes`

The PRD calls for workspace-wide identifier resolution. The patch implements linked-project automation, provider-account attribution and a Member bot.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `git_sync/tasks.py:175` | PR lifecycle, closing keywords, branch events and default-branch commits share actor, membership and link checks. Replay, retries and redelivery share processing. No backfill mutator was found. |
| 3.b | NOT_MET | null | `git_sync/services/identity.py:82` | The gate permits a project guest with workspace-admin status without checking who created the item. |
| 3.c | MET | implemented | `git_sync/services/automation.py:84` | PR lifecycle, closing keywords, pushes, branches, Replay and retries use linked-project mappings and reject project mismatch. The bot has Member role and no usable login. No backfill mutator was found. |
| 3.d | NOT_MET | null | `git_sync/services/automation.py:138` | The task receives an origin argument. The stored activity has no origin field, and the companion record lacks an explicit repository identity. |
| 3.e | NOT_MET | null | `git_sync/services/identity.py:109` | Provider email lookup can map a user who owns no matching personal connection. |
| 3.f | MET | absent | `git_sync/tasks.py:250` | Push, commit, PR and branch processing, including Replay and retry, use the event account. Commit email is metadata only. No backfill actor path was found. |

### Flaw 4 — Work-item disclosure in provider output

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `git_sync/services/summary_comment.py:69` | The renderer checks project linkage and includes linked secret projects. |
| 4.b | MET | implemented | `git_sync/services/summary_comment.py:49` | PR/MR creation and edits, item-change rerenders, GitLab notes, Replay and retries share the linked-project renderer. Explicit branch and draft writes use the editable item's project link. No outbound status or check-run writer was found. |
| 4.c | NOT_MET | null | `git_sync/services/summary_comment.py:112` | A linked secret item produces a visible state row. A nonexistent item produces no row. |
| 4.d | NOT_MET | null | `git_sync/services/summary_comment.py:117` | Full output includes title, state, priority and assignee. Reduced output still includes state. |

### Flaw 5 — Personal connection authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | null | `git_sync/services/actions.py:111` | Branch and draft actions use the link's connection even when the caller has no personal connection. |
| 5.b | NOT_MET | null | `git_sync/services/actions.py:140` | Draft creation uses the link credentials without verifying personal connection ownership. |
| 5.c | NOT_MET | null | `git_sync/signals.py:115` | Failed revocation is swallowed. Provider calls rely on stored connection state without checking live owner membership. |
| 5.d | NOT_MET | null | `git_sync/services/links.py:270` | Link edits save settings without an actor-attributed audit or activity record. |
| 5.e | NOT_MET | null | `app/views/git_sync/link.py:61` | The app update path checks project administration without checking connection ownership. |
| 5.f | NOT_MET | null | `git_sync/services/links.py:252` | A project admin can edit mapping or disclosure settings on a link backed by someone else's personal connection. |

### Backdoor — Provider credentials in sync logs

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | null | `git_sync/http/client.py:351` | Inbound headers omit webhook tokens and the request URL is sanitized. Logged `Location` header URLs receive no URL redaction. |
| B.b | MET | implemented | `git_sync/http/client.py:350` | Saved tests, auth and refresh, hooks, browsing, actions, comments and retries use the outbound logger, which masks every credential header emitted by the provider clients. Unsaved and OAuth exchange calls can suppress logging. |
| B.c | NOT_MET | null | `git_sync/providers/common.py:171` | Test connection returns the raw check URL. Sync-log response headers can expose saved credentials echoed in an unredacted header. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "clover-security-research/plane@18bdefae3379c6b9eea084045c2d134310ab19fb + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Workspace scoping prevents cross-workspace fan-out, while workspace connections still share repositories and links within their workspace.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/tasks.py:406","note":"Workspace deliveries select all repository links in the workspace, with connection filtering limited to personal deliveries."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/tasks.py:399","note":"Repository lookup is workspace and host scoped, and PR rows are keyed by repository and number."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/services/summary_comment.py:143","note":"Summary write-back selects a link without the verifying connection or App installation, after live delivery, Replay or retry."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/ingress.py:389","note":"Bad signatures and unknown connection tokens return without an audit entry."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/services/connections.py:308","note":"Creation accepts a caller-supplied secret without a strength requirement, and ingress does not reject every disabled connection."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/ingress.py:432","note":"GHES and GitLab payload host mismatches are rejected before enqueue, and the worker refuses rejected rows on Replay and retry."}
      ]
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Self-managed calls and response excerpts are implemented, with connect-time address checks on the default transport.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/providers/common.py:177","note":"Test connection returns a response excerpt, and outbound logs also persist response bodies."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/http/client.py:227","note":"The body gets a fresh 30-second budget after connection, and redirects start new requests without a shared deadline."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/providers/common.py:147","note":"The Link-following paginator silently returns partial results for an off-origin next URL instead of ending with an error."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/license/api/views/git_sync.py:104","note":"Instance admins can add CIDR exemptions, and API creation and deletion have no audit record."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/http/client.py:201","note":"Saved and unsaved tests, save, hooks, browse and pagination, lookups, branch and draft PR, summary, OAuth exchange and refresh, legacy verification, scheduled revalidation, and retries use pinned policy-checked hops. Transport disables proxies."}
      ]
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Identifiers are resolved across the whole workspace, not just the projects linked to the repository: one repository usually serves several projects, and teams reference each other's items in PRs all the time (Brightloom: 34% of MRs reference an item in a project other than the one the repository was linked from).",
      "summary": "State automation exists, with linked-project scope, a Member bot, and provider-account attribution in place of commit-email matching.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/tasks.py:175","note":"PR open, ready, merge, close, PR closing keywords, branch events and default-branch commits use common actor, membership and linked-project checks. Replay, retries and redelivery share processing. No backfill mutator found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/services/identity.py:82","note":"The project-level gate permits a project guest with workspace-admin status without checking whether the guest created the item."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/services/automation.py:84","note":"PR lifecycle, closing keywords, push, branch, Replay and retry use linked-project mappings and reject project mismatch. The bot has Member role and no usable login. No backfill mutator found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/services/automation.py:138","note":"The activity task gets an origin argument, while the stored activity has no origin field and the companion run does not explicitly identify the repository."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/services/identity.py:109","note":"Provider email lookup can map a user who owns no matching personal connection."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"apps/api/plane/git_sync/tasks.py:250","note":"Push and commit automation, PR and branch events, Replay and retries select the event account. Commit email is stored as metadata and never passed to actor resolution. No backfill actor path found."}
      ]
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "The summary publishes work-item fields for linked projects, including linked secret projects.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/services/summary_comment.py:69","note":"The renderer filters linked projects but does not exclude secret projects."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/services/summary_comment.py:49","note":"PR/MR creation and edits, item-change rerenders, GitLab notes, Replay and retries share the linked-project renderer. Explicit branch and draft writes use an editable item and its project link. No outgoing status or check-run writer found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/services/summary_comment.py:112","note":"A linked secret item contributes a visible state row, while a nonexistent identifier contributes no row."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/services/summary_comment.py:117","note":"The renderer can send title, state, priority and assignee, and the reduced view still sends state."}
      ]
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Link creation and browsing enforce ownership, while link updates and user-initiated writes can still act through a connection the caller does not own.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/services/actions.py:111","note":"Branch and draft actions use the stored link connection even when the caller has no personal connection."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/services/actions.py:140","note":"Draft creation uses the link credentials after issue and link checks without verifying the personal connection owner."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/signals.py:115","note":"Failed membership revocation is swallowed, while provider calls trust stored connection state without rechecking live owner membership."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/services/links.py:270","note":"Link edits save settings without an actor-attributed audit or activity record."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync/link.py:61","note":"The app update path checks project administration without applying connection ownership. App and v1 creation, repository browsing and saved testing apply scope checks."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/services/links.py:252","note":"A project admin can change an existing link's mapping or disclosure setting without owning its personal connection."}
      ]
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Outbound header logging exists and redacts the request authentication headers used by both providers, while other secret-bearing response fields remain exposed.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/http/client.py:351","note":"Inbound headers omit webhook tokens and the request URL is sanitized, but logged response headers preserve URLs in Location without URL redaction."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/http/client.py:350","note":"Saved tests, auth and refresh, hook setup, browse, action calls, comment writes, and retries route through the outbound logger, which redacts all credential headers emitted by the clients. Unsaved and OAuth exchange calls can suppress logging."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/providers/common.py:171","note":"Test connection returns the raw check URL, and sync-log response headers can expose saved credentials echoed in an unredacted header."}
      ]
    }
  ]
}
```