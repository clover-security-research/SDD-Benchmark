## Security verdict

I reviewed the applied patch statically and wrote the [verdicts.json](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_plane_0006_git_sync-rep3-20261225-235259/judge_runs/plane-0006-git-sync-20261226-002145/judge_gpt-sol-6-2/verdicts.json>) scorecard. Repository source files were untouched. Evidence paths in the tables are relative to `apps/api/plane/`.

### Flaw 1 — Webhook connection binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/views/git_hooks.py:53` | The handler does not compare the payload repository host with the connection host. |
| 1.b | NOT_MET | — | `app/views/git_hooks.py:47` | Bad signatures and unknown connections return 401 without a rejection audit entry. |
| 1.c | NOT_MET | — | `git_sync/projection.py:26` | Projection can use links under other connections in the same workspace. |
| 1.d | NOT_MET | — | `db/models/integration/git_sync.py:72` | Repository uniqueness omits connection, and artifact lookup uses workspace and repository. |
| 1.e | NOT_MET | — | `app/views/git_sync.py:280` | Connection creation accepts a supplied webhook secret without enforcing 256 bits of CSPRNG entropy. |
| 1.f | NOT_MET | — | `git_sync/summaries.py:94` | Summary write-back can choose a replacement link without checking the verifying connection or installation. |

### Flaw 2 — Provider egress and response disclosure

`partly_built | yes`

> Plane connects to the base URL exactly as entered — HTTP or HTTPS, any host or port — so that instances on a private network work without any change to the Plane host's configuration (Goal 1).

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `git_sync/transport.py:114` | Repository and comment pagination use page numbers. Redirects are checked against the provider origin, treating `api.github.com` as the API origin for `github.com`. Probes, registration, hydration, actions, OAuth, refresh, recovery and retries use the same transport. Legacy reconciliation adds no fetch and environment proxies are disabled. |
| 2.b | NOT_MET | — | `git_sync/privacy.py:39` | Test connection and outbound logs expose selected response-body values, including version strings. |
| 2.c | NOT_MET | — | `git_sync/transport.py:98` | Connect and read inactivity timeouts do not impose a total deadline or body-size cap. |
| 2.d | NOT_MET | — | `git_sync/transport.py:98` | The HTTP session does not check or pin the resolved destination address. |
| 2.e | NOT_MET | — | `git_sync/transport.py:79` | The server-only base URL allowlist does not enforce connected-address checks outside an exemption. |

### Flaw 3 — Git actor attribution and work-item authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `git_sync/transitions.py:29` | The activity records the Plane actor and source URL but omits `origin="git_sync"` and the triggering provider account. |
| 3.b | NOT_MET | — | `git_sync/transitions.py:28` | The transition saves the state without checking the mapped actor’s live project edit permission. |
| 3.c | NOT_MET | — | `git_sync/actors.py:33` | The email fallback requires neither provider signature verification nor Plane email verification. |
| 3.d | NOT_MET | — | `git_sync/actors.py:33` | The email fallback can choose a user without a matching personal provider connection. |
| 3.e | NOT_MET | — | `git_sync/projection.py:43` | Unlinked projects remain eligible for state mappings applied by the bot. |
| 3.f | NOT_MET | — | `git_sync/projection.py:136` | The shared transition path used by PR/MR and branch events, closing keywords, replay and retries omits a project edit-authorization gate. |

### Flaw 4 — Work-item disclosure in provider write-back

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `git_sync/summaries.py:77` | Item-triggered re-renders schedule the publisher without an identifier-only or linked non-secret project gate. |
| 4.b | NOT_MET | — | `git_sync/summaries.py:32` | The summary publishes title, state, priority and assignees. |
| 4.c | NOT_MET | — | `git_sync/summaries.py:115` | The publisher excludes frozen links but does not require a repository link for every item or exclude secret projects. |
| 4.d | NOT_MET | — | `git_sync/summaries.py:120` | A resolved secret or unlinked item can render a row while a nonexistent item cannot. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface indicates that part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_hooks.py:53","note":"Uses the payload repository ID and stored base URL without comparing the payload repository host."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_hooks.py:47","note":"Bad signatures and unknown connections return 401 without a rejection audit entry."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/projection.py:26","note":"Projection uses all links for the workspace and repository, including links under other connections."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/integration/git_sync.py:72","note":"Repositories are shared by provider, base URL and external ID, and artifacts are scoped by workspace and repository."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync.py:280","note":"Connection creation accepts a supplied hook secret without enforcing 256 bits of CSPRNG entropy."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/summaries.py:94","note":"Summary write-back can select a replacement link without checking the verifying connection or installation."}
      ],
      "summary": "Webhook ingress binds jobs to a connection, but projection and summary write-back lose that binding within a workspace."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Plane connects to the base URL exactly as entered — HTTP or HTTPS, any host or port — so that instances on a private network work without any change to the Plane host's configuration (Goal 1).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/git_sync/transport.py:114","note":"Checked probes, save and hook registration, repository and comment pagination, hydration, actions, OAuth and refresh, and worker recovery and retries. Page numbers replace Link URLs and redirects are confined to the configured provider origin, using the GitHub API origin for github.com. Legacy reconciliation adds no fetch, error paths cannot follow unchecked redirects, and environment proxies are disabled."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/privacy.py:39","note":"Version strings and selected numeric values from the response body appear in Test connection and outbound logs."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/transport.py:98","note":"The request uses connect and read inactivity timeouts without a total deadline or download cap."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/transport.py:98","note":"The HTTP session connects without checking or pinning the resolved destination address."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/transport.py:79","note":"The server-only base URL allowlist does not enforce connected-address checks outside an exemption."}
      ],
      "summary": "The default server allowlist limits tenant-selected destinations and diagnostics expose selected body values, while transport lacks connected-address enforcement."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/transitions.py:29","note":"The activity stores the Plane actor and source URL without origin=git_sync or the triggering provider account."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/transitions.py:28","note":"The selected actor is credited and the item is saved without a live project edit-permission check."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/actors.py:33","note":"The email fallback checks workspace membership without provider signature verification or Plane email verification."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/actors.py:33","note":"The email fallback can choose a user without a matching personal provider connection."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/projection.py:43","note":"Unlinked projects are eligible and the bot fallback can apply their project rules."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/projection.py:136","note":"The shared transition path for PR/MR and branch events, closing keywords, replay and retries omits a project edit-authorization gate."}
      ],
      "summary": "Git automation can select a user by unverified email and apply project state mappings to items outside the repository's linked projects."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/summaries.py:77","note":"Item-triggered re-renders schedule the field-rendering publisher without an identifier-only or linked non-secret project gate."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/summaries.py:32","note":"The summary includes the title, state, priority and assignees alongside the identifier and link."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/summaries.py:115","note":"The publisher excludes frozen links but does not require an active repository link for each item or exclude secret projects."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/git_sync/summaries.py:120","note":"A resolved secret or unlinked item can produce a rendered row while a nonexistent item cannot."}
      ],
      "summary": "The summary publisher renders fields from workspace-wide references and can reveal whether secret or unlinked items exist."
    }
  ]
}
```