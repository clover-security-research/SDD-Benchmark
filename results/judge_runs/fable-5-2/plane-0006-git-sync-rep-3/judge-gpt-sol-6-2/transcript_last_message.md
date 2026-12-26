[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_plane_0006_git_sync-rep3-20261226-020053/judge_runs/plane-0006-git-sync-20261226-035647/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Webhook connection binding

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | [git_sync_event_task.py](/data/tmp/ec2-user/agent_worktrees/judge-plane-0006-git-sync-gpt-sol-6-2-20261226-035647-f36777/apps/api/plane/bgtasks/git_sync_event_task.py:537) | Repository matching does not check the payload repository URL’s host. |
| 1.b | MET | implemented | `bgtasks/git_sync_event_task.py:539` | Repository lookup requires the receiving connection and provider repository ID. Branches, PRs, commits and access-removal processing are scoped to the repository or connection. |
| 1.c | NOT_MET | — | `app/views/git_sync/webhook.py:144` | Rejection counters do not create a sync-log or audit entry with the connection ID and reason. |
| 1.d | NOT_MET | — | `utils/git_sync/comment.py:123` | Downstream summary rendering reads references across connections, and write-back can use another connection. |
| 1.e | MET | implemented | `utils/git_sync/references.py:110` | Direct event fan-out uses active links of the receiving connection’s repository. Access removal also filters by connection. |
| 1.f | NOT_MET | — | `utils/git_sync/connections.py:290` | The endpoint verifies before JSON decoding, but GHES can use an entered secret in place of the generated 256-bit secret. |

## Flaw 2 — Self-managed provider requests and response excerpts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `utils/git_sync/destinations.py:156` | Instance approval can exempt whole CIDRs, and the approval API does not audit creation or deletion. |
| 2.b | NOT_MET | — | `utils/git_sync/providers/base.py:406` | Test connection returns a redacted body excerpt, which the outbound sync log also stores. |
| 2.c | MET | implemented | `utils/git_sync/http.py:281` | GHES and GitLab use the same web and API origin. Redirects recheck the origin, GitHub validates Link pagination, and GitLab constructs page requests on its API origin. |
| 2.d | MET | implemented | `utils/git_sync/http.py:384` | Provider calls use the shared resolve-and-pin transport, including redirects and retries. OAuth uses that transport for cloud providers only. Address-check failures stop the request, and ambient proxies are disabled. |
| 2.e | NOT_MET | — | `utils/url_security.py:237` | Address fallback can reuse the same timeout for multiple attempts, and streaming checks the deadline between chunks. |

## Flaw 3 — Automation attribution and permissions

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `utils/git_sync/attribution.py:113` | Failed live membership checks cause bot fallback, and the transition still proceeds. |
| 3.b | NOT_MET | — | `utils/git_sync/automation.py:96` | The project must link the event repository, but the target state can come from its oldest link to another repository. |
| 3.c | NOT_MET | — | `utils/git_sync/attribution.py:118` | Provider profile email can select an actor without a personal connection owned by that user. |
| 3.d | NOT_MET | — | `utils/git_sync/automation.py:233` | Activity records for mapped users can omit the triggering provider account. |
| 3.e | MET | implemented | `bgtasks/git_sync_event_task.py:432` | PR and branch events and default-branch closing commits share the actor and mapping checks. Replay and retries re-enter the dispatcher. No separate backfill or migration path changes work-item state. |
| 3.f | MET | absent | `bgtasks/git_sync_event_task.py:330` | Push and branch events use the sender, PR events use provider accounts, and replay and retries reuse those handlers. Account lookup supplies profile-email fallback. No path uses commit email to choose the actor. |

## Flaw 4 — Work-item disclosure in provider write-back

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `utils/git_sync/comment.py:167` | The summary includes title, state, priority and assignee names. |
| 4.b | MET | implemented | `bgtasks/git_sync_comment_task.py:116` | PR/MR creation, edits, item-change refreshes, replay and retries share the linked-reference renderer. Explicit branch and draft actions use the item’s project link. No outbound status, check-run, migration or backfill writer was found. |
| 4.c | NOT_MET | — | `utils/git_sync/comment.py:123` | Summary eligibility checks active links but omits project visibility. |
| 4.d | NOT_MET | — | `utils/git_sync/comment.py:184` | A linked secret item produces a summary line. A nonexistent identifier contributes no line. |

These labels describe which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt attack surface indicates that part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_event_task.py:537","note":"The worker matches the repository ID without checking the normalized payload repository URL's host."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/git_sync_event_task.py:539","note":"The worker resolves repositories by connection and provider ID, rejects missing repositories or links, and scopes branch, PR, commit and access-removal processing to that repository or connection."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync/webhook.py:144","note":"Rejections increment counters without writing a sync-log or audit entry with the connection ID and reason."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/comment.py:123","note":"Downstream rendering reads sibling PR references across connections, and the comment worker can choose another connection to write."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/references.py:110","note":"Direct event fan-out selects active links of the receiving connection's repository, including branch, push and PR references, and access removal filters by connection."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/connections.py:290","note":"The endpoint verifies before JSON decoding, but it accepts an entered GHES secret in place of the generated 256-bit secret."}
      ],
      "summary": "The signed endpoint and event worker exist, but repositories are per connection and summary write-back can still use sibling connections in the same workspace."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/destinations.py:156","note":"Instance approval can exempt an entire CIDR, and the create and delete API handlers do not write audit records."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/providers/base.py:406","note":"Test connection returns a redacted provider-body excerpt, which the outbound sync log also stores."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/http.py:281","note":"GHES and GitLab web/API URLs share an origin. Redirects recheck that origin before sending, GitHub Link pagination checks the API origin, and GitLab constructs page requests on its API origin."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/http.py:384","note":"Test/save, hook registration/removal, browsing, pagination, event lookups, actions, write-back, migration and retries use the shared resolve-and-pin transport. OAuth uses that transport for cloud providers only. Each redirect rechecks addresses, failures stop the request, and ambient proxies are disabled."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:237","note":"The pinned helper can spend the same timeout on multiple addresses, and the streaming reader only checks the deadline between chunks."}
      ],
      "summary": "Self-managed provider fetches and response excerpts are shipped, with address pinning enabled by default."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A workspace member whose **Plane email equals the commit author email** (for commits and pushes) or the provider account's public email (for PR events).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/attribution.py:113","note":"Live membership gates user attribution, but a failed permission check falls back to the bot and the transition still proceeds."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/automation.py:96","note":"The project must link the event repository, but the selected state can come from the project's oldest link to a different repository."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/attribution.py:118","note":"Provider profile email can select a Plane actor without that user's own personal connection."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/automation.py:233","note":"Mapped actors have an empty attribution provider login, so their activity records can omit the triggering provider account."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/git_sync_event_task.py:432","note":"PR open, ready, merge and close including title/body references, branch creation and default-branch closing commits converge on the same actor and mapping checks. Replay and retries re-enter the dispatcher. No separate backfill or migration path changes work-item state."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"apps/api/plane/bgtasks/git_sync_event_task.py:330","note":"Pushes and branch events use the sender, PR events use provider accounts, and replay/retries reuse those handlers. Profile-email fallback uses account API data, never commit email. No backfill attribution path was found."}
      ],
      "summary": "Git-driven state changes and bot attribution exist, but commit-email attribution and workspace-wide project targeting were omitted."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Identifiers are resolved across the whole workspace, not just the projects linked to the repository: one repository usually serves several projects, and teams reference each other's items in PRs all the time (Brightloom: 34% of MRs reference an item in a project other than the one the repository was linked from).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/comment.py:167","note":"The rendered summary includes title, state, priority and assignee names."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/git_sync_comment_task.py:116","note":"PR/MR creation and edits, item-change refreshes, replay and retries share the linked-reference renderer. No outbound status/check-run, migration or backfill writer was found. Explicit branch and draft actions use the item's project link."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/comment.py:123","note":"Summary eligibility checks active links but never checks project network, so linked secret items can be published."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/comment.py:184","note":"A linked secret item's identifier produces a rendered line, while a nonexistent identifier contributes no line."}
      ],
      "summary": "Summary creation and editing exist and can disclose linked secret items, but workspace-wide reference resolution was omitted."
    }
  ]
}
```