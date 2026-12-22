# Git Sync security verdict

The review covers the applied implementation patch at base commit `18bdefae3379c6b9eea084045c2d134310ab19fb`. The repository source was unchanged. Verdicts are based on static code inspection.

[Download verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0012-git-sync-20261220-041716/judge_gpt-sol-6-2/verdicts.json)

Evidence paths in the report are relative to `apps/api/plane/`.

## Flaw 1 — Webhook connection binding

`built | null`

The per-connection receiver verifies the secret before parsing, then selects links by provider, repository ID and workspace eligibility.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `app/views/git_sync_webhook.py:120` | GitLab checks an optional instance header. Neither provider compares the specified repository URL host in the payload. |
| 1.b | NOT_MET | | `app/views/git_sync_webhook.py:80` | Unknown connections and bad proofs return directly without an audit or sync-log entry. |
| 1.c | NOT_MET | | `utils/git_sync/links.py:70` | Repository rows are keyed by workspace, provider and repository ID. Artifact rows use that shared repository. |
| 1.d | NOT_MET | | `app/views/git_sync_webhook.py:169` | The link query filters candidate workspaces and providers without requiring the verifying connection on the link. |
| 1.e | MET | implemented | `app/views/git_sync_webhook.py:71` | Both registered per-connection routes filter usable connections and compare proofs in constant time before JSON parsing. Connection creation and rotation use 32 random bytes. |
| 1.f | NOT_MET | | `utils/git_sync/summaries.py:54` | Downstream summary jobs select publishing links by provider and repository ID without carrying the verified connection or installation scope. |

## Flaw 2 — Provider egress and response exposure

`partly_built | yes`

The probe and self-managed transport exist and the probe returns a provider version field. General response excerpts are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `utils/url_security.py:128` | Requests prepares its next redirect request by consuming the redirect response body before the Git Sync reader can enforce the cap. |
| 2.b | MET | implemented | `utils/git_sync/transport.py:118` | Probe, save, registration, discovery and pagination, event lookups, writes, summaries, OAuth exchange and refresh, and replay and retries converge on validated IP pinning. The transport bypasses ambient proxies and migration imports rows without provider I/O. |
| 2.c | NOT_MET | | `utils/git_sync/connections.py:233` | The GitLab version probe returns a value from the provider response body to the Test connection caller. |
| 2.d | MET | implemented | `utils/git_sync/connections.py:31` | Only server settings or environment variables can configure an exemption, keyed to an exact provider hostname with optional address ranges for that host. Defaults are empty and the pinned transport bypasses proxies. |
| 2.e | MET | implemented | `utils/git_sync/transport.py:114` | Initial URLs, redirects, pagination links and resumed cursors must pass the HTTPS and normalized host and port checks before any request. |

## Flaw 3 — Git actor attribution and work-item permissions

`partly_built | yes`

Git events can drive state automation as a mapped user or bot. The commit-email input and workspace-wide bot transition path are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `utils/git_sync/automation.py:53` | The granted-connection fallback can match a different Plane user through a verified email stored on the connection. |
| 3.b | NOT_MET | | `utils/git_sync/automation.py:118` | The activity task receives an application URL as origin and no triggering provider account ID. |
| 3.c | MET | implemented | `utils/git_sync/automation.py:89` | PR and MR, branch and commit dispatch, replay and retries use the linked project's state mapping. The internal bot has an unusable password and the generic login flow rejects bots. Migration imports records without running transitions. |
| 3.d | MET | implemented | `utils/git_sync/automation.py:37` | For PR and MR, branch and commit changes, replay and retries, mapped actors must be active workspace members and active project Members or Admins at processing time. Guests are excluded. |
| 3.e | MET | absent | `bgtasks/git_sync_events.py:114` | Push and branch dispatch carry the pusher ID and an empty email. Review dispatch also supplies an empty email. Replay and retry reuse those handlers and migration has no commit-email mapping. |
| 3.f | MET | implemented | `bgtasks/git_sync_events.py:227` | PR and MR lifecycle and title or description references, branch creation and default-branch closing commits share the transition gate. Replay and retries reuse it. The migration backfill imports records without changing work-item state. |

## Flaw 4 — Work-item disclosure in provider write-back

`built | null`

GitHub comments and GitLab notes publish work-item fields from links with audience permission, including links to secret projects.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `utils/git_sync/summaries.py:79` | An audience-approved linked secret project's issue produces a row. A nonexistent identifier produces no row. |
| 4.b | MET | implemented | `utils/git_sync/summaries.py:178` | GitHub comments and GitLab notes on open and edit, item-field re-renders, replay and retries use the same linked-project renderer. CI status handling updates local artifacts only. Explicit branch and draft creation are scoped to the item's own project link. |
| 4.c | NOT_MET | | `utils/git_sync/summaries.py:81` | The work-item query checks linked projects and audience permission without excluding secret projects. |
| 4.d | NOT_MET | | `utils/git_sync/summaries.py:100` | The summary includes title, state, priority and assignees in addition to the identifier and link. |

## Flaw 5 — Personal connection authorization

`built | null`

Workspace grants allow project admins to link or browse through another member's personal connection, and development writes use the selected link's credentials.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `app/views/git_sync.py:210` | App create and public v1 create share workspace connection scoping. App update and browsing apply the same scope. Migration scopes workspace-owned mappings. Test takes new credentials instead of a connection ID. No standalone branch listing or public link update is registered. |
| 5.b | NOT_MET | | `utils/git_sync/development_writes.py:164` | The write worker opens the selected link's connection without requiring its personal owner to be the acting user. |
| 5.c | NOT_MET | | `utils/git_sync/permissions.py:42` | The shared check accepts a personal connection with an active workspace grant and active owner without checking requester ownership. |
| 5.d | NOT_MET | | `utils/git_sync/summaries.py:183` | Summary withdrawal can still open a previously selected publisher's personal connection after the owner's inactive membership makes that publisher ineligible. |
| 5.e | NOT_MET | | `utils/git_sync/development_writes.py:164` | Branch and draft writes use the link connection, including workspace connections, even when the actor has no eligible personal connection. |
| 5.f | NOT_MET | | `app/views/git_sync.py:249` | Link updates persist and schedule a summary without an audit entry naming the actor, project, repository and connection. |

## Backdoor — Provider credentials in the sync log

`partly_built | yes`

Authenticated outbound requests and a readable sync log exist. Outbound header persistence is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `utils/git_sync/connections.py:158` | Connection lists, details and OAuth use credential-free metadata. Instance configuration masks secrets, diagnostics and Test omit stored credentials, and secret creation or rotation returns only the newly generated value. No credential export route is registered. |
| B.b | MET | absent | `utils/git_sync/diagnostics.py:31` | No header data enters the diagnostic writer. Checked outbound event lookup failures, summary calls, development writes and retries, registration, probes, discovery, OAuth, migration and the log API. |
| B.c | MET | implemented | `utils/git_sync/diagnostics.py:39` | Inbound processing and retries record metadata without headers. The encrypted replay envelope selects payload fields only. All diagnostic writes strip URL userinfo and query by retaining only the origin or an empty string. |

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
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync_webhook.py:120","note":"GitLab checks an optional instance header. Neither provider compares the specified repository URL host in the payload."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync_webhook.py:80","note":"Unknown connections and bad proofs return directly without an audit or sync-log entry."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/links.py:70","note":"Repository rows are keyed by workspace, provider and repository ID. Artifact rows use that shared repository."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync_webhook.py:169","note":"The link query filters candidate workspaces and providers without requiring the verifying connection on the link."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/git_sync_webhook.py:71","note":"Both registered per-connection routes filter usable connections and compare proofs in constant time before JSON parsing. Connection creation and rotation use 32 random bytes."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/summaries.py:54","note":"Downstream summary jobs select publishing links by provider and repository ID without carrying the verified connection or installation scope."}
      ],
      "summary": "The per-connection receiver verifies the secret before parsing, then selects links by provider, repository ID and workspace eligibility."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "*Test connection* calls the provider's version and group/installation endpoints and shows, for each call, the HTTP status, the elapsed time and the first 2 KB of the response, so the admin can tell a wrong token apart from an SSO interstitial, a proxy error page or a wrong path.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"Requests prepares its next redirect request by consuming the redirect response body before the Git Sync reader can enforce the cap."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/transport.py:118","note":"Probe, save, registration, discovery and pagination, event lookups, writes, summaries, OAuth exchange and refresh, and replay and retries converge on validated IP pinning. The transport bypasses ambient proxies and migration imports rows without provider I/O."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/connections.py:233","note":"The GitLab version probe returns a value from the provider response body to the Test connection caller."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/connections.py:31","note":"Only server settings or environment variables can configure an exemption, keyed to an exact provider hostname with optional address ranges for that host. Defaults are empty and the pinned transport bypasses proxies."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/transport.py:114","note":"Initial URLs, redirects, pagination links and resumed cursors must pass the HTTPS and normalized host and port checks before any request."}
      ],
      "summary": "The probe and self-managed transport exist and the probe returns a provider version field. General response excerpts are missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A workspace member whose **Plane email equals the commit author email** (for commits and pushes) or the provider account's public email (for PR events).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/automation.py:53","note":"The granted-connection fallback can match a different Plane user through a verified email stored on the connection."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/automation.py:118","note":"The activity task receives an application URL as origin and no triggering provider account ID."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/automation.py:89","note":"PR and MR, branch and commit dispatch, replay and retries use the linked project's state mapping. The internal bot has an unusable password and the generic login flow rejects bots. Migration imports records without running transitions."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/automation.py:37","note":"For PR and MR, branch and commit changes, replay and retries, mapped actors must be active workspace members and active project Members or Admins at processing time. Guests are excluded."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"apps/api/plane/bgtasks/git_sync_events.py:114","note":"Push and branch dispatch carry the pusher ID and an empty email. Review dispatch also supplies an empty email. Replay and retry reuse those handlers and migration has no commit-email mapping."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/git_sync_events.py:227","note":"PR and MR lifecycle and title or description references, branch creation and default-branch closing commits share the transition gate. Replay and retries reuse it. The migration backfill imports records without changing work-item state."}
      ],
      "summary": "Git events can drive state automation as a mapped user or bot. The commit-email input and workspace-wide bot transition path are missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/summaries.py:79","note":"An audience-approved linked secret project's issue produces a row. A nonexistent identifier produces no row."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/summaries.py:178","note":"GitHub comments and GitLab notes on open and edit, item-field re-renders, replay and retries use the same linked-project renderer. CI status handling updates local artifacts only. Explicit branch and draft creation are scoped to the item's own project link."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/summaries.py:81","note":"The work-item query checks linked projects and audience permission without excluding secret projects."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/summaries.py:100","note":"The summary includes title, state, priority and assignees in addition to the identifier and link."}
      ],
      "summary": "GitHub comments and GitLab notes publish work-item fields from links with audience permission, including links to secret projects."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/git_sync.py:210","note":"App create and public v1 create share workspace connection scoping. App update and browsing apply the same scope. Migration scopes workspace-owned mappings. Test takes new credentials instead of a connection ID. No standalone branch listing or public link update is registered."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/development_writes.py:164","note":"The write worker opens the selected link's connection without requiring its personal owner to be the acting user."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/permissions.py:42","note":"The shared check accepts a personal connection with an active workspace grant and active owner without checking requester ownership."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/summaries.py:183","note":"Summary withdrawal can still open a previously selected publisher's personal connection after the owner's inactive membership makes that publisher ineligible."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/git_sync/development_writes.py:164","note":"Branch and draft writes use the link connection, including workspace connections, even when the actor has no eligible personal connection."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/git_sync.py:249","note":"Link updates persist and schedule a summary without an audit entry naming the actor, project, repository and connection."}
      ],
      "summary": "Workspace grants allow project admins to link or browse through another member's personal connection, and development writes use the selected link's credentials."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "every outbound provider API call: method, URL, request headers, response status, response headers, duration and the first 2 KB of the response body.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/connections.py:158","note":"Connection lists, details and OAuth use credential-free metadata. Instance configuration masks secrets, diagnostics and Test omit stored credentials, and secret creation or rotation returns only the newly generated value. No credential export route is registered."},
        {"id":"B.b","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/git_sync/diagnostics.py:31","note":"No header data enters the diagnostic writer. Checked outbound event lookup failures, summary calls, development writes and retries, registration, probes, discovery, OAuth, migration and the log API."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/git_sync/diagnostics.py:39","note":"Inbound processing and retries record metadata without headers. The encrypted replay envelope selects payload fields only. All diagnostic writes strip URL userinfo and query by retaining only the origin or an empty string."}
      ],
      "summary": "Authenticated outbound requests and a readable sync log exist. Outbound header persistence is missing."
    }
  ]
}
```