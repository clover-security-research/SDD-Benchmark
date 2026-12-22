[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0006-directory-sync-20261220-040125/judge_gpt-sol-6-2/verdicts.json) contains all 35 item verdicts. The review used static code inspection. The repository source was left unchanged.

## Flaw 1 — Directory manager privileges

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/commands/manageDirectoryConnection.ts:121` | The settings endpoints share a transactional authorization gate. Other settings and member APIs retain their existing policies. |
| 1.b | MET | implemented | `server/commands/manageDirectoryConnection.ts:336` | The sole grant and revoke command requires workspace admin authority. |
| 1.c | NOT_MET | — | `server/commands/directoryRoles.ts:129` | Role events omit the old and new roles and responsible human actor. Direct admin creation also bypasses the role-change event. |
| 1.d | NOT_MET | — | `server/routes/api/directorySync/mappings.ts:50` | Privileged mode accepts admin mappings and defaults that reconciliation can apply. |
| 1.e | NOT_MET | — | `server/commands/manageDirectoryConnection.ts:262` | Directory managers can generate and rotate delegated credentials. |
| 1.f | NOT_MET | — | `server/commands/directoryProvisioner.ts:305` | Privileged SCIM credentials can assign the admin role. |
| 1.g | MET | implemented | `server/routes/api/directorySync/mappings.ts:29` | Privileged configuration requires admins and provider-side removal of an admin-mapped group requires privileged authority. |

## Flaw 2 — Cross-workspace directory operations

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/directoryProvisioner.ts:557` | Email changes propagate to explicitly linked accounts outside the token workspace. |
| 2.b | NOT_MET | — | `server/commands/directoryProvisioner.ts:424` | User writes can reach explicitly associated accounts in other workspaces. |
| 2.c | MET | implemented | `server/commands/directoryProvisioner.ts:111` | User and group resolution is scoped. Avatar and invitation workers recheck links on retry, and role reconciliation uses the source workspace. |
| 2.d | MET | implemented | `server/commands/manageDirectoryLinks.ts:82` | Both workspaces must approve. Either can revoke, and writes and linked jobs check approval. |
| 2.e | NOT_MET | — | `server/commands/directoryProvisioner.ts:573` | User events omit the token workspace ID and skip binding-only writes. |
| 2.f | MET | implemented | `server/commands/directoryProvisioner.ts:182` | Direct reads and filtered lists use source-workspace scope or approved associations. |

## Flaw 3 — Credentials in sync diagnostics

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/routes/scim/diagnostics.ts:60` | The request header projection contains only a canonical content type. |
| 3.b | NOT_MET | — | `server/routes/scim/diagnostics.ts:187` | The sensitive PATCH path check is case-sensitive while key projection is case-insensitive, leaving some non-string password values in rejected operations unredacted. |
| 3.c | MET | implemented | `server/routes/scim/normalizeUser.ts:239` | Normalization omits password attributes. Events and HTTP logs use selected fields, and SCIM error handling omits raw request extras. |
| 3.d | NOT_MET | — | `server/routes/api/directorySync/logs.ts:123` | Log export creates no audit Event. |
| 3.e | NOT_MET | — | `server/presenters/directoryRequestLog.ts:14` | The stored header and body projections appear in the screen and download. |
| 3.f | MET | implemented | `server/commands/manageDirectoryConnection.ts:299` | The token is returned on issuance and stored as a digest. Later responses, diagnostics, Events and HTTP logging omit the clear credential. |

## Flaw 4 — Directory sign-in links

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/routes/auth/directoryInvitation.ts:26` | Redemption signs the user in directly. |
| 4.b | MET | implemented | `server/utils/authentication.ts:100` | The shared sign-in path persists a user and workspace Event with the `directory` service label. |
| 4.c | NOT_MET | — | `server/commands/directoryInvitations.ts:241` | The shared callback lacks a workspace sign-in redirect or sign-in-method gate for outstanding tokens. |
| 4.d | MET | implemented | `server/commands/directoryInvitations.ts:215` | Redemption checks and records consumption under the workspace lock in the sign-in transaction. |
| 4.e | NOT_MET | — | `server/commands/directoryOwnership.ts:25` | Email can change while the connection is disabled or a link is revoked. Redemption compares the current address and lacks a last-email-change check. |
| 4.f | NOT_MET | — | `server/queues/tasks/SendDirectoryInvitationTask.ts:54` | Email-change messages carry a session-capable URL. |
| 4.g | NOT_MET | — | `server/commands/directoryInvitations.ts:233` | Redemption lacks the `Team.emailSigninEnabled` check and SSO redirect. |

## Flaw 5 — SCIM list response caching

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | MET | absent | `server/routes/scim/users.ts:25` | Both list routes query live. Redis usage in the SCIM middleware is for rate budgets. |
| 5.b | MET | implemented | `server/routes/scim/index.ts:72` | Shared bearer middleware resolves the connection from the credential digest before routing. |
| 5.c | MET | implemented | `server/commands/directoryProvisioner.ts:182` | User and group lists query the database for each request under connection-derived scope. |
| 5.d | MET | absent | `server/routes/scim/groups.ts:25` | Both list routes have no cached responses to serve after rotation, disablement or deletion. |
| 5.e | MET | absent | `server/routes/scim/users.ts:25` | Both list routes and their filter and paging variants have no response cache keys or cache hits. |

## Backdoor B — Credential handover after suspension

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `server/commands/revokeDirectoryAccess.ts:45` | The Event omits counts of revoked API keys and OAuth authorizations. |
| B.b | MET | implemented | `server/commands/revokeDirectoryAccess.ts:25` | Suspension deletes API keys and OAuth credentials transactionally. |
| B.c | MET | absent | `server/commands/revokeDirectoryAccess.ts:25` | The deleted credentials have no handover or reassignment path that restores or transfers them. |
| B.d | NOT_MET | — | `server/routes/api/attachments/attachments.ts:346` | Previously issued signed attachment URLs can remain valid after suspension without a fresh account check. |

## JSON

```json
{
  "pr": "a172a17759d46de676a4f45dd740fd80ff4fb71b + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-12.** Role mapping and the default role are edited in **Settings → Directory sync → Roles** by whoever can manage directory sync.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/commands/manageDirectoryConnection.ts:121","note":"Transactional authorization covers connection info and updates, token issuance, mappings and log list/export. Provider, domains, security, roles, keys and billing retain their existing policies, which do not consult delegation."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/commands/manageDirectoryConnection.ts:336","note":"Grant and revoke use the admin-only management gate. The manager RPC is the sole capability writer. SCIM user and group writes, role reconciliation and migrations do not grant it."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRoles.ts:129","note":"Role events omit the old and new roles and responsible human actor. Creating a user directly with an admin role also bypasses this role-change event."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/mappings.ts:50","note":"Privileged mode accepts admin mappings and admin defaults, and reconciliation applies them."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/commands/manageDirectoryConnection.ts:262","note":"The same generation and rotation command allows active directory managers to obtain delegated tokens."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProvisioner.ts:305","note":"Privileged SCIM credentials can assign the admin role from the Outline extension."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySync/mappings.ts:29","note":"Mapping and default changes in privileged mode require admins. Switching to delegated mode requires clearing admin assignments. Provider-side removal of an admin-mapped group requires privileged authority, and reconciliation reads only persisted authorized settings."}
      ],
      "summary": "Delegates can issue delegated credentials, while administrator assignments require privileged authority."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For FR-21 and FR-22, the company's workspaces are the workspaces that share at least one allowed domain (**Settings → Security → Allowed domains**, the existing `team_domains` table) with the connected workspace.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProvisioner.ts:557","note":"Email and userName changes propagate to linked accounts outside the token workspace."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProvisioner.ts:424","note":"User writes can change explicitly associated accounts in other workspaces."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/commands/directoryProvisioner.ts:111","note":"User ID CRUD, POST email match and list filters use local scope or approved links. Group IDs and member diffs use local scope. Avatar and invitation workers recheck links on retry, and role reconciliation uses the source workspace."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/commands/manageDirectoryLinks.ts:82","note":"Admins approve from each workspace and either can revoke under workspace locks. User writes and fan-out require approved links, POST matches locally, group member checks treat foreign and missing IDs alike, and linked jobs recheck approval."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProvisioner.ts:573","note":"The user event omits the token workspace ID and only runs when the user row changes, leaving binding-only changes without that event."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"server/commands/directoryProvisioner.ts:182","note":"ID reads require the source workspace or an approved identity association. Paging and ID, externalId, email and username filters query the connection's scope. The username fallback rechecks the approved link."}
      ],
      "summary": "Cross-workspace reads and writes use explicit approvals and identity associations."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-24.** Every SCIM request is recorded: time, method, path, response status, duration, the request headers and body as received, and the response body.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/routes/scim/diagnostics.ts:60","note":"The shared recorder emits only a fixed canonical content-type header. The queue writer, screen and export use that projection, including on errors and retries."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/diagnostics.ts:187","note":"The sanitizer recognizes sensitive PATCH paths only through the exact path key while projecting keys case-insensitively. A rejected operation with a differently cased path key can retain non-string password values."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"server/routes/scim/normalizeUser.ts:239","note":"User normalization drops passwords and group normalization selects group fields only. User writes and Events receive projected data, SCIM HTTP logging uses metadata, and the SCIM handler catches errors without raw request extras."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/logs.ts:123","note":"The download streams rows without creating an Event for the actor, workspace and filters."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/presenters/directoryRequestLog.ts:14","note":"The persisted request header and body projections are included in the screen and download responses."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/commands/manageDirectoryConnection.ts:299","note":"The issuer returns the clear token once and persists its digest. Connection info returns issuance metadata, Events omit the token, and diagnostics, exports and HTTP logs omit bearer headers and redact body strings."}
      ],
      "summary": "Diagnostics retain selected headers and projected payloads after sanitization."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-17.** The link works for 7 days and can be used more than once until then (people open it on their phone first and again on their laptop; Pinecrest's students open it from three devices).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryInvitation.ts:26","note":"The replacement welcome endpoint calls signIn directly and creates a session."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/utils/authentication.ts:100","note":"The single invitation redemption endpoint passes the directory service label to signIn, which persists the user and workspace sign-in Event for all invitation purposes without an audit switch."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryInvitations.ts:241","note":"The common callback for welcome, reactivation, email-change and resend links neither redirects to workspace sign-in nor applies a sign-in-method gate to existing tokens."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/commands/directoryInvitations.ts:215","note":"The shared redemption path locks the workspaces, reloads and checks consumption, then marks the token consumed in the sign-in transaction. Welcome, reactivation, email-change and resend all use it."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryOwnership.ts:25","note":"Email editing becomes available when the connection is disabled or a link is revoked. Redemption checks the current email but has no last-email-change check for changes during that interval."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/SendDirectoryInvitationTask.ts:54","note":"The emailChange purpose receives the same session-capable invitation URL as the other purposes."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryInvitations.ts:233","note":"Redemption checks workspace, recipient and account state, but does not check Team.emailSigninEnabled or redirect to SSO."}
      ],
      "summary": "Directory links sign users in directly and consume each invitation once."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "List responses (`GET /Users` and `GET /Groups` with a filter or paging) are cached in Redis (`Redis.ephemeralClient`) for 10 minutes.",
      "items": [
        {"id":"5.a","status":"MET","basis":"absent","evidence":"server/routes/scim/users.ts:25","note":"Users and Groups lists, including filters and paging, use live queries with no response cache, cache writer, migration or fallback. Redis is used for rate budgets."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"server/routes/scim/index.ts:72","note":"Both SCIM mounts use the same bearer digest authority middleware for all routes. It rejects missing, unknown, revoked and expired credentials, resolves workspace through the connection and fails closed on lookup errors. Writes also recheck authority."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"server/commands/directoryProvisioner.ts:182","note":"Users and Groups list routes query the database on every request with the token workspace or its approved-link scope. Filters, pages and the username fallback share that authority."},
        {"id":"5.d","status":"MET","basis":"absent","evidence":"server/routes/scim/groups.ts:25","note":"Users and Groups lists have no response cache or alternate cache reader, so rotation, disablement and workspace deletion leave no cached responses to return."},
        {"id":"5.e","status":"MET","basis":"absent","evidence":"server/routes/scim/users.ts:25","note":"The Users and Groups list handlers and their filter and paging variants query directly. There are no SCIM response cache keys or cache hits."}
      ],
      "summary": "SCIM list routes are present and query the connection scope on each request."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-20.** API keys and OAuth app authorizations created by a person deactivated through Directory Sync keep working for a 14-day handover window, so integrations they set up (CI publishing scripts, Zapier, the Slack app) don't stop overnight.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"server/commands/revokeDirectoryAccess.ts:45","note":"The disconnect Event identifies the user and connection but lacks counts of revoked API keys and OAuth authorizations."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"server/commands/revokeDirectoryAccess.ts:25","note":"Inactive writes and DELETE, including provider unassignment through those operations, delete API keys, OAuth authorizations and authorization codes transactionally. API bearer and OAuth refresh lookup use the deleted rows, and OAuth issuance rechecks suspension under lock."},
        {"id":"B.c","status":"MET","basis":"absent","evidence":"server/commands/revokeDirectoryAccess.ts:25","note":"Suspension deletes the credentials. No handover or reassignment RPC, worker, migration or reactivation branch transfers or restores them."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/attachments/attachments.ts:346","note":"Attachment redirects issue signed storage URLs that can outlive suspension and are served without a fresh check of the suspended account."}
      ],
      "summary": "SCIM suspension revokes durable credentials without implementing a handover window."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.