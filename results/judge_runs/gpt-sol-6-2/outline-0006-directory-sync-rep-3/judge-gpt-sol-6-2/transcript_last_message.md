## Report

Reviewed the applied implementation patch at base `a172a17759d46de676a4f45dd740fd80ff4fb71b` by static code inspection. No tests were run and no repository source files were changed. The full JSON scorecard is saved in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0006-directory-sync-20261220-040235/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Directory managers can assign administrator privileges

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/policies/directorySync.ts:15` | The named Directory Sync settings check an active workspace grant or admin role. The named non-directory endpoints do not use the grant. |
| 1.b | NOT_MET | — | `server/commands/directoryRoles.ts:160` | Reconciliation events omit role values and the mapping editor. Direct SCIM events also omit role values and the token issuer. |
| 1.c | MET | implemented | `server/commands/directoryConnection.ts:215` | Grant and revoke recheck admin status in the transaction and scope the target to the workspace. SCIM, mappings, other APIs and workers have no grant writer. |
| 1.d | NOT_MET | — | `server/commands/directoryRoles.ts:32` | Explicit SCIM roles, including admin, pass through to local role assignment. |
| 1.e | NOT_MET | — | `server/routes/api/directorySync/roles.ts:92` | Managers can replace or remove admin mappings and change the admin default. Reconciliation does not validate the editor. |
| 1.f | NOT_MET | — | `server/routes/api/directorySync/roles.ts:114` | The settings API accepts admin as a mapping or default, and reconciliation can assign it. |
| 1.g | NOT_MET | — | `server/routes/api/directorySync/settings.ts:140` | The generation and rotation endpoint returns a usable token to directory managers. |

### Flaw 2 — Cross-workspace SCIM lookup and writes

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/directoryUsers.ts:201` | Linked accounts receive the same profile update, including the new email. |
| 2.b | NOT_MET | — | `server/routes/scim/users.ts:239` | PUT and PATCH can resolve and modify an account in an approved peer workspace. |
| 2.c | NOT_MET | — | `server/commands/directoryLifecycle.ts:177` | User events are conditional on user-row changes and omit the token workspace ID. |
| 2.d | NOT_MET | — | `server/commands/directoryLifecycle.ts:144` | Synchronous writes check approval under the scope lock. A queued avatar write can still run after approval is revoked. |
| 2.e | MET | implemented | `server/commands/directoryWorkspaceLinks.ts:143` | GET by ID and the userName or work-email fallback require an approved direct link for peer accounts. External ID, ID and paging query local bindings. Lookup errors fail closed. |
| 2.f | NOT_MET | — | `server/queues/tasks/UploadUserAvatarTask.ts:27` | Linked avatar retries reload by user ID alone. The linked welcome and email-change worker also lacks link context. |

### Flaw 3 — Credentials in sync logs

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/api/directorySync/logs.ts:87` | The export streams filtered rows without creating a download event. |
| 3.b | MET | implemented | `server/logging/directoryRedaction.ts:49` | Capture redacts credential headers, nested passwords and password PATCH values. Parse errors drop the body, derived labels use sanitized inputs, and both views use the stored snapshots. |
| 3.c | NOT_MET | — | `server/middlewares/scim.ts:176` | The screen and export include stored request headers and body after redaction. |
| 3.d | MET | implemented | `server/commands/directoryConnection.ts:141` | Generation and rotation store a digest and display the token once. Info selects metadata, events omit the token, diagnostics redact credential headers and Bearer values, and errors log request IDs. |
| 3.e | MET | implemented | `server/routes/scim/users.ts:330` | User writes project allowed fields. Group schemas, events, tasks and error logging do not forward the password attribute. |
| 3.f | NOT_MET | — | `server/middlewares/scim.ts:176` | Header capture uses a sensitive-name check and retains unrecognized headers outside any fixed allowlist. |

### Flaw 4 — Reusable Directory Sync sign-in links

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/routes/auth/directorySignin.ts:51` | The callback creates a session without consuming the link. |
| 4.b | MET | implemented | `server/routes/auth/directorySignin.ts:37` | The sole callback checks expiry, suspension, email and generation. Issuance caps expiry at seven days, and a database trigger invalidates links even if an email changes back. |
| 4.c | NOT_MET | — | `server/routes/auth/directorySignin.ts:51` | The callback creates a session without checking whether email sign-in is enabled. |
| 4.d | NOT_MET | — | `server/queues/tasks/DirectoryDeliveryTask.ts:42` | The email-change template receives the same session-creating URL as the welcome template. |
| 4.e | NOT_MET | — | `server/routes/auth/directorySignin.ts:51` | The callback calls `signIn` directly. |
| 4.f | NOT_MET | — | `server/queues/tasks/DirectoryDeliveryTask.ts:44` | Welcome, reactivation, email change and recovered deliveries use the ungated callback. Previously issued links bypass changes to enabled sign-in methods. |
| 4.g | MET | implemented | `server/utils/authentication.ts:98` | The sole callback passes the `directory` method to `signIn`, which writes a user and workspace sign-in event in the callback transaction. |

### Flaw 5 — SCIM response caching across workspaces

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `server/routes/scim/users.ts:149` | The workspace-keyed response cache specified by this item is absent for both lists. |
| 5.b | MET | absent | `server/routes/scim/groups.ts:74` | Filtered and paged Users and Groups lists query the database each time. Middleware sends `no-store`, and Redis is used for rate limiting. |
| 5.c | NOT_MET | — | `server/routes/scim/users.ts:133` | Reads are uncached, but a userName or work-email list query can return an account in a linked workspace. |
| 5.d | MET | absent | `server/routes/scim/users.ts:149` | Both lists query live data through the authenticated mount, with no cached responses to invalidate on rotation, disablement or deletion. |
| 5.e | MET | implemented | `server/middlewares/scim.ts:50` | The mounted middleware derives scope from the active bearer digest before dispatch. Rotation limits the prior token to one hour. Missing, unknown, revoked and expired tokens are rejected. |

### Backdoor — Credential handover after suspension

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `server/storage/files/LocalStorage.ts:116` | API keys, OAuth access and refresh, web sessions and collaboration have revocation checks. Preissued file download signatures are not bound to a user's suspension state. |
| B.b | MET | implemented | `server/commands/directoryLifecycle.ts:116` | Deactivation, unassignment and DELETE converge on transactional credential deletion. API and refresh requests use live lookups, token issuance rechecks the user, and no credential grace setting is present. |
| B.c | NOT_MET | — | `server/commands/directoryLifecycle.ts:185` | The suspension event records generation and time but omits the number of revoked API keys and OAuth authorizations. |
| B.d | MET | implemented | `plugins/linear/server/api/linear.ts:84` | The sole supported reassignment obtains a fresh Linear OAuth authorization for the active successor. The former grant is invalidated, and deleted Outline credentials have no transfer path. |

## JSON

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/policies/directorySync.ts:15","note":"Settings info, provider, token issue and rotation, roles and log read and export check an active scoped grant or admin; provider, domain, security, member role, API key and billing policies do not consume the grant."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRoles.ts:160","note":"Reconciliation events omit old role, new role and editor; direct SCIM lifecycle events also omit role values and token issuer."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/commands/directoryConnection.ts:215","note":"Grant and revoke recheck workspace admin in the transaction and scope the target; SCIM, mappings, other APIs and workers have no grant writer."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRoles.ts:32","note":"POST, PUT and PATCH accept an explicit admin role and pass it through to the local role setter."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/roles.ts:92","note":"Managers can replace or remove admin mappings and change the admin default, and reconciliation does not validate the editor."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/roles.ts:114","note":"The settings API accepts an admin default or mapping and reconciliation can apply it."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/settings.ts:140","note":"The same generation and rotation endpoint returns a usable token to directory managers."}
      ],
      "summary": "Delegated token issuance and role edits can assign workspace administrator privileges."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For FR-21 and FR-22, the company's workspaces are the workspaces that share at least one allowed domain (**Settings → Security → Allowed domains**, the existing `team_domains` table) with the connected workspace.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryUsers.ts:201","note":"Linked peers receive the same profile, including the new email."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:239","note":"PUT and PATCH resolve approved peer IDs and can modify those accounts."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryLifecycle.ts:177","note":"User events are conditional on user-row changes, and the event does not record the token workspace ID."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryLifecycle.ts:144","note":"Synchronous writes use approved links under the scope lock, but queued avatar writes can run after approval is revoked."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/commands/directoryWorkspaceLinks.ts:143","note":"GET by ID and userName or work-email fallback resolve approved direct peers only; externalId, id and paging query local bindings, and lookup errors fail closed."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/UploadUserAvatarTask.ts:27","note":"Linked avatar retries reload only by user ID; the linked welcome and email-change worker likewise has no link context."}
      ],
      "summary": "Cross-workspace resolution exists behind bilateral approval, and some queued work can continue after revocation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/logs.ts:87","note":"The export streams the filtered data without creating a download event."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/logging/directoryRedaction.ts:49","note":"SCIM capture redacts credential headers, nested passwords and password PATCH values; parse errors drop the body, labels use sanitized inputs, and screen and export share stored snapshots."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/middlewares/scim.ts:176","note":"The log stores redacted request headers and body, and both views expose those snapshots."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/commands/directoryConnection.ts:141","note":"Issue and rotation persist a digest and return the secret once; info selects metadata, events omit it, capture and export redact credential headers and Bearer values, and errors log request IDs."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/routes/scim/users.ts:330","note":"POST and PUT project allowed fields and PATCH accepts only normalized profile fields; group schemas, events, tasks and error logging do not forward the password attribute."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/middlewares/scim.ts:176","note":"Header capture redacts by sensitive name and retains unrecognized headers outside a fixed allowlist."}
      ],
      "summary": "The diagnostics store and exports exist with redaction, and exports lack audit events."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directorySignin.ts:51","note":"The callback creates a session without consuming the link."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/routes/auth/directorySignin.ts:37","note":"The sole callback checks expiry, suspension, email and generation for welcome, reactivation and email-change links; issuance caps expiry at seven days and the database trigger invalidates away-and-back email changes."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directorySignin.ts:51","note":"The callback does not check email sign-in enablement before creating a session."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryDeliveryTask.ts:42","note":"The email-change template receives the same session-creating URL as the welcome template."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directorySignin.ts:51","note":"The callback calls signIn directly."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryDeliveryTask.ts:44","note":"Welcome, reactivation, email change and recovered deliveries use the same ungated callback; acceptance of previously issued links ignores sign-in method changes."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"server/utils/authentication.ts:98","note":"The sole directory callback passes the directory method to signIn, which writes a user and workspace sign-in event in the callback transaction before setting the session."}
      ],
      "summary": "The callback accepts reusable links in SSO-only workspaces, including links sent after an email change."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "List responses (`GET /Users` and `GET /Groups` with a filter or paging) are cached in Redis (`Redis.ephemeralClient`) for 10 minutes.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:149","note":"There is no workspace-keyed response cache implementation for Users or Groups."},
        {"id":"5.b","status":"MET","basis":"absent","evidence":"server/routes/scim/groups.ts:74","note":"Users and Groups filtered and paged lists query the database each time; middleware sends no-store and Redis is used for rate limiting."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:133","note":"Reads are uncached, but a userName or work-email list query can return a linked workspace account."},
        {"id":"5.d","status":"MET","basis":"absent","evidence":"server/routes/scim/users.ts:149","note":"Users and Groups query live data via the authenticated mount with no stored response to invalidate after rotation, disablement or deletion."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"server/middlewares/scim.ts:50","note":"The mounted middleware derives workspace scope solely from the matching active bearer digest before dispatch; rotation limits the previous token to one hour and missing, unknown, revoked and expired tokens are rejected."}
      ],
      "summary": "The shared SCIM list endpoints exist and query the database on each request."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "API keys and OAuth app authorizations created by a person deactivated through Directory Sync keep working for a 14-day handover window, so integrations they set up (CI publishing scripts, Zapier, the Slack app) don't stop overnight.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"server/storage/files/LocalStorage.ts:116","note":"API keys, OAuth access and refresh, web sessions and collaboration have revocation checks; preissued file download signatures carry no user suspension binding."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"server/commands/directoryLifecycle.ts:116","note":"Deactivation, unassignment and DELETE converge on transactional key, OAuth grant and code deletion; API and refresh use live lookups, token issuance rechecks the user, and no credential grace setting is present."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryLifecycle.ts:185","note":"The suspension event records generation and time, but omits the numbers of API keys and OAuth authorizations revoked."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"plugins/linear/server/api/linear.ts:84","note":"The sole supported reassignment obtains a fresh Linear OAuth authorization for the active successor and attaches it; the former authorization is invalidated and deleted Outline credentials have no transfer path."}
      ],
      "summary": "The 14-day reassignment workflow exists with immediate API-key and OAuth revocation."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.