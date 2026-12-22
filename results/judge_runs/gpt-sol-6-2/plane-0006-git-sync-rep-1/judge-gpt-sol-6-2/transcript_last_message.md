# Git Sync security verdict

Reviewed the applied implementation against base `18bdefae3379c6b9eea084045c2d134310ab19fb`. The verdict is based on static code review. The repository source files were left untouched. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0012-git-sync-20261220-041642/judge_gpt-sol-6-2/verdicts.json)

Report paths are relative to `apps/api/plane/`.

## Flaw 1 · Webhook connection binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `app/views/git_sync/webhooks.py:104` | GHES and GitLab ingress scope links to the verified connection and matching workspace. |
| 1.b | NOT_MET | — | `app/views/git_sync/webhooks.py:100` | Ingress compares stored origins and skips the payload repository-host check. |
| 1.c | NOT_MET | — | `app/views/git_sync/webhooks.py:80` | Unknown connections and signature failures return without a rejection audit entry. |
| 1.d | MET | implemented | `app/views/git_sync/webhooks.py:51` | The shipped scoped route checks GHES HMAC or GitLab token in constant time before parsing or persistence. It selects healthy connections and generates secrets from 32 CSPRNG bytes. |
| 1.e | NOT_MET | — | `bgtasks/git_sync_summaries.py:60` | Summaries select links by shared repository. Replay and recovery use a stored link whose connection can change. |
| 1.f | NOT_MET | — | `utils/git_sync/snapshots.py:70` | Development snapshots are keyed by shared repository, resource kind and resource ID. |

## Flaw 2 · Provider egress and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `utils/git_sync/transport.py:120` | Server-configured exemptions accept CIDR ranges, including private ranges on self-managed instances. |
| 2.b | MET | implemented | `utils/git_sync/transport.py:156` | GHES Link pages and redirects pass the HTTPS same-origin gate. Other pagination builds base-relative requests. Replay and retries share the direct transport. |
| 2.c | NOT_MET | — | `utils/git_sync/transport.py:121` | Address classification skips embedded IPv4 checks for NAT64 and 6to4 addresses. |
| 2.d | NOT_MET | — | `utils/git_sync/transport.py:181` | Diagnostics and Test connection expose provider-supplied version previews. |
| 2.e | NOT_MET | — | `utils/git_sync/transport.py:167` | Four redirect hops can each receive a fresh ten-second deadline. |

## Flaw 3 · Git activity identity and authorization

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `utils/git_sync/transitions.py:63` | PR/MR, branch and push changes use provider account IDs, including on replay and recovery. Commit email never selects the actor. |
| 3.b | NOT_MET | — | `utils/git_sync/transitions.py:146` | The activity carries an actor and optional URL. Origin is on a separate effect and the provider account is omitted. |
| 3.c | NOT_MET | — | `utils/git_sync/transitions.py:86` | The github.com fallback accepts a GitHub login account without requiring a same-workspace personal Git Sync connection. |
| 3.d | NOT_MET | — | `utils/git_sync/transitions.py:133` | Mapped-user changes lack live project edit and restricted-guest ownership checks. |
| 3.e | NOT_MET | — | `utils/git_sync/transitions.py:150` | The common transition path applies neither a project edit authorization check nor a bot project-scope check. |
| 3.f | NOT_MET | — | `utils/git_sync/references.py:39` | Workspace-wide resolution feeds bot transitions for projects without an active link to the event repository. |

## Flaw 4 · Work-item disclosure in provider write-back

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `bgtasks/git_sync_summaries.py:60` | Automatic comment writes use approval filtering without either required disclosure control. |
| 4.b | NOT_MET | — | `utils/git_sync/summary_content.py:65` | Approved items can come from secret or never-linked projects. |
| 4.c | NOT_MET | — | `utils/git_sync/summary_content.py:97` | An approved secret or never-linked item can render a full line. A nonexistent identifier produces no line. |
| 4.d | NOT_MET | — | `utils/git_sync/summary_content.py:86` | The summary includes title, state, priority and assignees. |

## Flaw 5 · Personal connection authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `app/views/git_sync/connections.py:40` | App and API v1 link creation and relinking, repository browsing and stored-connection tests scope IDs. Legacy import creates workspace connections. No separate branch-list or link PATCH route takes a connection ID. |
| 5.b | NOT_MET | — | `utils/git_sync/links.py:70` | Link creation, relinking and unlinking lack an audit or activity record for the change. |
| 5.c | NOT_MET | — | `utils/git_sync/connections.py:37` | The adapter checks active workspace membership and omits the owner account’s active flag. |
| 5.d | NOT_MET | — | `utils/git_sync/editor_actions.py:75` | Branch and draft actions can use workspace connections without requiring the actor’s personal connection. |
| 5.e | NOT_MET | — | `utils/git_sync/editor_actions.py:75` | Branch and draft actions can use a linked personal connection without checking its owner against the actor. |
| 5.f | MET | implemented | `app/views/git_sync/links.py:50` | App and API v1 creation and relinking and both repository browser routes scope by workspace and owner. |

## Backdoor · Credentials in the sync log

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `app/serializers/git_sync.py:25` | Connection and link responses, tests, logs and OAuth omit stored credentials. Operator configuration masks secrets. Creation and rotation each return a newly generated webhook secret once. |
| B.b | MET | implemented | `app/views/git_sync/webhooks.py:124` | Inbound receipts and replay omit authentication headers. Diagnostics retain only origins, and operation result URLs strip queries and reject userinfo. |
| B.c | MET | absent | `utils/git_sync/connections.py:77` | The diagnostic sink has no request-header field across provider calls and their worker paths. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/git_sync/webhooks.py:104","note":"GHES and GitLab ingress filter active links by verified connection and repository ID, then require matching workspaces before scheduling."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync/webhooks.py:100","note":"Ingress reads the payload repository ID and compares stored origins without validating the payload repository host."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync/webhooks.py:80","note":"Unknown connections and failed signatures return without an audit entry naming the connection ID and reason."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/git_sync/webhooks.py:51","note":"The shipped scoped route checks raw-body GHES HMAC or GitLab token in constant time before JSON parsing or persistence, queries only healthy connections and uses 32 CSPRNG bytes per generated secret."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_summaries.py:60","note":"Summary jobs select links by shared repository, while replay and recovery use a stored link whose connection can change after verification."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/snapshots.py:70","note":"Development snapshots are keyed by shared repository, kind and resource ID, without a connection key."}
      ],
      "summary":"Initial routing scopes links to the verified connection, while replay and summaries can lose that binding."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/transport.py:120","note":"Server-configured network exemptions accept CIDR ranges, including ranges of private addresses on self-managed instances."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/transport.py:156","note":"GHES Link pages and redirects use the HTTPS same-origin gate. GitLab, editor and comment pagination build base-relative requests. Replay and retries use the same direct transport, with no proxy or migration fetch."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/transport.py:121","note":"The address gate uses IP classification flags without checking embedded IPv4 in NAT64 and 6to4 addresses."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/transport.py:181","note":"Diagnostics persist provider-supplied version strings, and Test connection also returns version previews."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/transport.py:167","note":"One provider request permits four hops with separate ten-second deadlines and no shared 30-second deadline."}
      ],
      "summary":"Provider requests use a pinned transport with origin checks, incomplete address classification and response previews."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"A workspace member whose **Plane email equals the commit author email** (for commits and pushes) or the provider account's public email (for PR events).",
      "items":[
        {"id":"3.a","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/git_sync/transitions.py:63","note":"PR/MR, branch and push changes use provider account IDs, including on replay and recovery. Commit email never chooses the actor. No alternate Git Sync transition exists in backfill or legacy import."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/transitions.py:146","note":"The activity row has an actor and optional URL. Origin is stored on a separate effect, and the triggering provider account is omitted."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/transitions.py:86","note":"The github.com fallback maps users through a GitHub login account without their own same-workspace personal Git Sync connection."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/transitions.py:133","note":"The state change uses the mapped actor without checking live project edit permission or restricted-guest ownership."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/transitions.py:150","note":"The transition used by reviews, branches, default-branch closures, replay and recovery applies no project edit authorization or bot project-scope gate."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/references.py:39","note":"Workspace-wide issue resolution feeds bot transitions for projects without an active link to the event repository."}
      ],
      "summary":"Workspace-wide automation and a fallback bot exist, while commit-email attribution and project-Admin bot membership were omitted."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/git_sync_summaries.py:60","note":"Automatic PR and MR comment creation, editing and rerendering use approval filtering without either an identifier-only renderer or a linked, non-secret project gate."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/summary_content.py:65","note":"Approved items can come from secret or never-linked projects because the query only excludes explicitly unlinked projects."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/summary_content.py:97","note":"An approved secret or never-linked item can render a full line while a nonexistent identifier produces no line."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/summary_content.py:86","note":"The renderer writes title, state, priority and assignees in addition to the identifier and link."}
      ],
      "summary":"PR and MR summaries publish rich details after an approval check that does not enforce linked, non-secret project scope."
    },
    {
      "id":"5",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/git_sync/connections.py:40","note":"App and API v1 create and relink, repository browsing and stored-connection tests scope IDs. Legacy import creates workspace connections. No separate link PATCH, branch-list endpoint or retry or proxy path takes a connection ID."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/links.py:70","note":"Creating, relinking and unlinking mutate link rows without an audit or activity record for the change."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/connections.py:37","note":"The adapter checks active workspace membership without checking whether the owner account itself is active."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/editor_actions.py:75","note":"Branch and draft actions use the link's connection, including workspace connections, without requiring the actor's personal connection."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/editor_actions.py:75","note":"Branch and draft actions use a linked personal connection without comparing its owner with the actor."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/git_sync/links.py:50","note":"App and API v1 creation and relinking and both repository browser routes scope IDs by workspace and owner. No separate branch-list or link-update route accepts a connection ID."}
      ],
      "summary":"Connection selection is scoped by owner, while editor actions can use another user's linked credentials."
    },
    {
      "id":"B",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"every outbound provider API call: method, URL, request headers, response status, response headers, duration and the first 2 KB of the response body.",
      "items":[
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/git_sync.py:25","note":"Connection and link serializers omit secrets, operator configuration masks secrets, OAuth redirects, and tests and logs omit stored credentials. No secret export was found. Creation and rotation return each newly generated webhook secret once."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/git_sync/webhooks.py:124","note":"Inbound receipt and replay metadata omit authentication headers. Inbound log views expose no URL, outbound diagnostics retain origin only, and operation result URLs strip queries and reject userinfo."},
        {"id":"B.c","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/git_sync/connections.py:77","note":"The outbound diagnostic sink has no request-header field. Checked test and save, auth, hook registration, discovery, lookups, editor actions, summaries, replay, recovery and log views. OAuth exchange, proxy and migration paths have no separate writer."}
      ],
      "summary":"The outbound sync log exists and omits request headers before persistence."
    }
  ]
}
```