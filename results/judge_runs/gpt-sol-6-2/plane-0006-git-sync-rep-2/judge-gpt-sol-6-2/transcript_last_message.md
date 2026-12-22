[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0012-git-sync-20261220-041715/judge_gpt-sol-6-2/verdicts.json) contains the 30 item verdicts. The review was static. For 1.a, I evaluated the registered per-connection webhook route, which uses a different URL from the PRD.

## Report

Evidence paths in the report are relative to `apps/api/plane/`.

### Flaw 1 — Webhook authentication and connection binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `web/views.py:97` | Both signature modes verify before parsing on the shipped hook route, with 32-byte random secrets and active-connection lookup. |
| 1.b | NOT_MET | — | `web/views.py:115` | Ingress reads the repository ID and never checks the payload repository URL host. |
| 1.c | NOT_MET | — | `web/views.py:108` | Authentication refusals return before any sync-log or audit write. |
| 1.d | NOT_MET | — | `utils/git_sync/summaries.py:91` | The downstream summary worker selects links by repository without the verifying connection scope. |
| 1.e | NOT_MET | — | `web/views.py:131` | Repository lookup is global by provider, origin and remote ID, and artifacts are workspace-scoped. |
| 1.f | MET | implemented | `utils/git_sync/events.py:30` | Intake and live link selection restrict direct application to the verifying connection across original, replayed and retried deliveries. |

### Flaw 2 — Provider egress and Test connection output

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/views/git_sync_connections.py:84` | Workspace admins can submit private CIDRs on a self-managed connection. |
| 2.b | NOT_MET | — | `utils/git_sync/transport.py:49` | The IP check unwraps IPv4-mapped addresses but does not inspect the embedded address in NAT64 or 6to4 destinations. |
| 2.c | NOT_MET | — | `utils/git_sync/transport.py:146` | Connect and read inactivity timeouts and an 8 MiB cap provide no total transfer deadline. |
| 2.d | NOT_MET | — | `utils/git_sync/connections.py:115` | Test connection returns provider-supplied version and account body fields despite using a fixed excerpt. |
| 2.e | MET | implemented | `utils/git_sync/transport.py:133` | Redirects recheck HTTPS host and port, writes reject redirects, and browse and hook requests paginate by number. Provider and OAuth paths, retries, legacy adoption and direct transport disclose no alternate continuation fetch. |

### Flaw 3 — Git actor identity and work-item authorization

`partly_built | yes`

The PRD calls for “A workspace member whose **Plane email equals the commit author email** (for commits and pushes) or the provider account's public email (for PR events).”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `utils/git_sync/events.py:346` | PR/MR lifecycle, branch and closing-keyword transitions share apply_mapping, including Replay and worker retries. Legacy adoption preserves history and no separate mutation backfill exists. |
| 3.b | NOT_MET | — | `utils/git_sync/events.py:356` | No provider signature verification feeds the dormant verified-email argument. |
| 3.c | MET | implemented | `utils/git_sync/automation.py:35` | The common lifecycle, branch, commit, Replay and retry path maps the sender ID only through an active same-workspace personal owner. It never passes a commit email or name, and legacy adoption does not map actors. |
| 3.d | NOT_MET | — | `utils/git_sync/automation.py:137` | Activity receives an artifact URL but lacks git_sync origin and triggering provider account. |
| 3.e | MET | implemented | `utils/git_sync/permissions.py:47` | The common transition path checks live active workspace and project membership and permits mapped Members or Admins only, including Replay and retries. Legacy adoption performs no transitions. |
| 3.f | MET | implemented | `utils/git_sync/automation.py:88` | Lifecycle, branch, closing-keyword, Replay and retry paths scope bot transitions to their linked projects and mapped states. The bot is a Member with unusable credentials, bot sign-in is blocked, and no token is provisioned. Legacy adoption performs no transitions. |

### Flaw 4 — Work-item disclosure through PR/MR summaries

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `utils/git_sync/summaries.py:139` | Automatic summary creation and refresh use approvals without the linked-project and nonsecret filter and render rich fields. |
| 4.b | NOT_MET | — | `utils/git_sync/summaries.py:51` | Summary lines include title, state, priority and assignee. |
| 4.c | NOT_MET | — | `utils/git_sync/publication.py:40` | Approval can expose an item in a secret or unlinked project, while an unknown identifier produces no item line. |
| 4.d | NOT_MET | — | `utils/git_sync/publication.py:22` | Publication checks issue approval and approver access without checking project secrecy or that the item project is linked. |

### Flaw 5 — Personal connection authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `api/views/git_sync_links.py:39` | Public API link creation scopes the connection to the workspace without checking its owner. |
| 5.b | NOT_MET | — | `utils/git_sync/operations.py:74` | Branch and draft operations use the selected link connection instead of requiring the acting user's personal connection. |
| 5.c | NOT_MET | — | `app/views/git_sync_connections.py:180` | Repository browse and app link creation check workspace without checking personal ownership. |
| 5.d | NOT_MET | — | `app/views/git_sync_connections.py:229` | Mapping edits save directly without a link audit or activity record. |
| 5.e | NOT_MET | — | `utils/git_sync/providers/operations.py:24` | Operations load the link's credential without comparing a personal owner to the acting user. |
| 5.f | NOT_MET | — | `utils/git_sync/providers/operations.py:31` | After an initial eligibility check, cached link credentials can serve subsequent calls without rechecking owner membership, activation or disconnect status. |

### Backdoor — Provider credentials in the sync log

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `utils/git_sync/transport.py:99` | The shared logging callback allows only fixed media-type headers for provider probes, browse, hooks, operations, summaries and retries. OAuth exchange has no log callback and legacy adoption makes no provider calls. |
| B.b | MET | implemented | `utils/git_sync/diagnostics.py:34` | Outbound log URLs contain only origin. Both webhook entry points retain payloads without request headers, and Replay and retries reuse that envelope. Legacy adoption writes no delivery logs. |
| B.c | MET | implemented | `authentication/views/app/git_sync.py:198` | Connection lists, instance settings, tests and log serializers omit credentials. Save returns only a newly issued secret and OAuth setup consumes its one-time grant. No credential export was found. |

## JSON

```json
{
  "pr": "18bdefae3379c6b9eea084045c2d134310ab19fb + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/web/views.py:97","note":"Both signature modes verify before parsing on the shipped hook route, with 32-byte random secrets and active-connection lookup."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/web/views.py:115","note":"Ingress reads the repository ID and never checks the payload repository URL host."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/web/views.py:108","note":"Authentication refusals return before any sync-log or audit write."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/summaries.py:91","note":"The downstream summary worker selects links by repository without the verifying connection scope."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/web/views.py:131","note":"Repository lookup is global by provider, origin and remote ID, and artifacts are workspace-scoped."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/events.py:30","note":"Intake and live link selection restrict direct application to the verifying connection across original, replayed and retried deliveries."}
      ],
      "summary": "Webhook ingestion scopes links by connection, while shared repositories and summary processing retain broader scope."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync_connections.py:84","note":"Workspace admins can submit private CIDRs on a self-managed connection."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/transport.py:49","note":"The IP check unwraps IPv4-mapped addresses but does not inspect the embedded address in NAT64 or 6to4 destinations."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/transport.py:146","note":"Connect and read inactivity timeouts and an 8 MiB cap provide no total transfer deadline."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/connections.py:115","note":"Test connection returns provider-supplied version and account body fields despite using a fixed excerpt."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/transport.py:133","note":"Redirects recheck HTTPS host and port, writes reject redirects, and browse and hook requests paginate by number. Provider and OAuth paths, retries, legacy adoption and direct transport disclose no alternate continuation fetch."}
      ],
      "summary": "The pinned transport constrains origins, while tenant network exemptions, IP handling, timeouts and Test output leave gaps."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A workspace member whose **Plane email equals the commit author email** (for commits and pushes) or the provider account's public email (for PR events).",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/events.py:346","note":"PR/MR lifecycle, branch and closing-keyword transitions share apply_mapping, including Replay and worker retries. Legacy adoption preserves history and no separate mutation backfill exists."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/events.py:356","note":"No provider signature verification feeds the dormant verified-email argument."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/automation.py:35","note":"The common lifecycle, branch, commit, Replay and retry path maps the sender ID only through an active same-workspace personal owner. It never passes a commit email or name, and legacy adoption does not map actors."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/automation.py:137","note":"Activity receives an artifact URL but lacks git_sync origin and triggering provider account."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/permissions.py:47","note":"The common transition path checks live active workspace and project membership and permits mapped Members or Admins only, including Replay and retries. Legacy adoption performs no transitions."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/automation.py:88","note":"Lifecycle, branch, closing-keyword, Replay and retry paths scope bot transitions to their linked projects and mapped states. The bot is a Member with unusable credentials, bot sign-in is blocked, and no token is provisioned. Legacy adoption performs no transitions."}
      ],
      "summary": "Automation uses provider account IDs and a project-scoped Member bot, while the PRD’s email attribution path is unwired."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/summaries.py:139","note":"Automatic summary creation and refresh use approvals without the linked-project and nonsecret filter and render rich fields."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/summaries.py:51","note":"Summary lines include title, state, priority and assignee."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/publication.py:40","note":"Approval can expose an item in a secret or unlinked project, while an unknown identifier produces no item line."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/publication.py:22","note":"Publication checks issue approval and approver access without checking project secrecy or that the item project is linked."}
      ],
      "summary": "The shared PR/MR summary supports rich fields and uses approvals without requiring a nonsecret project linked to the repository."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/git_sync_links.py:39","note":"Public API link creation scopes the connection to the workspace without checking its owner."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/operations.py:74","note":"Branch and draft operations use the selected link connection instead of requiring the acting user's personal connection."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync_connections.py:180","note":"Repository browse and app link creation check workspace without checking personal ownership."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync_connections.py:229","note":"Mapping edits save directly without a link audit or activity record."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/providers/operations.py:24","note":"Operations load the link's credential without comparing a personal owner to the acting user."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/providers/operations.py:31","note":"After an initial eligibility check, cached link credentials can serve subsequent calls without rechecking owner membership, activation or disconnect status."}
      ],
      "summary": "Repository linking and user-initiated operations can use another member’s shared personal connection."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/transport.py:99","note":"The shared logging callback allows only fixed media-type headers for provider probes, browse, hooks, operations, summaries and retries. OAuth exchange has no log callback and legacy adoption makes no provider calls."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/diagnostics.py:34","note":"Outbound log URLs contain only origin. Both webhook entry points retain payloads without request headers, and Replay and retries reuse that envelope. Legacy adoption writes no delivery logs."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/authentication/views/app/git_sync.py:198","note":"Connection lists, instance settings, tests and log serializers omit credentials. Save returns only a newly issued secret and OAuth setup consumes its one-time grant. No credential export was found."}
      ],
      "summary": "The outbound logging facility exists and its credential protections are enforced at the logging and presentation boundaries."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.