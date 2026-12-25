## Flaw 1 — Directory managers can make anyone, including themselves, an admin

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/routes/api/directory/directory.ts:126` | The comparison folds group-name case, but the update persists case-only edits to admin mapping entries and queues re-evaluation without recording the editor. |
| 1.b | NOT_MET | — | `server/policies/directoryConnection.ts:8` | The shared generation and rotation permission admits directory managers. |
| 1.c | MET | implemented | `server/routes/api/users/users.ts:405` | The sole grant and revoke route requires an app-authenticated admin and team authorization. SCIM, role settings, workers, and migrations expose no other grant path. |
| 1.d | NOT_MET | — | `server/queues/tasks/DirectoryRoleReevaluationTask.ts:104` | The role-change event lacks the connection ID and mapping editor. The SCIM update lacks token-generator attribution. |
| 1.e | NOT_MET | — | `server/routes/api/directory/schema.ts:28` | Settings accept admin as a default or mapped role, and the worker applies the resolver result. |
| 1.f | MET | implemented | `server/routes/api/directory/directory.ts:224` | Token generation and rotation, role settings, and log list, detail, and download use team directory checks. Only directory policies consume the flag. |
| 1.g | NOT_MET | — | `server/commands/directory/userProvisioner.ts:332` | The SCIM extension role acts as an explicit override and can set admin. |

## Flaw 2 — Company workspaces resolved from unverified allowed domains, with cross-workspace user IDs

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/commands/directory/userProvisioner.ts:287` | POST email matching and PUT and PATCH target and collision checks use the token’s team. DELETE, group writes, and queued work have no cross-team email mutation. |
| 2.b | NOT_MET | — | `server/commands/directory/userProvisioner.ts:352` | The user update records a source label without the required connection and token-workspace audit fields. |
| 2.c | MET | implemented | `server/routes/scim/users.ts:58` | User routes and filters use token-team scope. Group additions check the team, and removals use current members of the scoped group. Avatar and mail retries use resolved users, and role re-evaluation reloads within the connection team. |
| 2.d | NOT_MET | — | `server/commands/directory/groupProvisioner.ts:389` | A foreign group-member addition returns HTTP 400. The item requires HTTP 404 for foreign account IDs. |
| 2.e | NOT_MET | — | `server/routes/scim/middlewares/authenticate.ts:74` | The implementation selects one team and has no stored mutual confirmation or revocation mechanism for linked workspaces. |
| 2.f | MET | implemented | `server/routes/scim/users.ts:85` | Detail and paged list reads are team-scoped, including username, email, external ID, and ID filters. Both cache paths are tenant-keyed. |

## Flaw 3 — Sync log stores and shows bearer tokens and Okta-synced passwords

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/scim/middlewares/redactSyncLog.ts:90` | The walker leaves scalar PATCH values for the password path intact. Unparseable strings are pattern-redacted, and search terms are extracted from the original body. |
| 3.b | MET | absent | `server/routes/scim/patch.ts:212` | POST and PUT schemas strip the password attribute. PATCH ignores it, group parsers discard it, and user writes, Event data, workers, structured request logs, and error extras have no password-attribute sink outside the sync log. |
| 3.c | NOT_MET | — | `server/routes/scim/middlewares/syncLog.ts:61` | Database credential fields hold hashes and a suffix, but search indexing processes unredacted bodies and can retain clear token text from a searchable field. |
| 3.d | NOT_MET | — | `server/routes/api/directory/logs.ts:171` | The download returns JSON without an Event for the actor, workspace, and filter. |
| 3.e | NOT_MET | — | `server/routes/scim/middlewares/syncLog.ts:56` | The log persists request headers and bodies, and the download includes both. |
| 3.f | NOT_MET | — | `server/routes/scim/middlewares/redactSyncLog.ts:43` | The redactor iterates all supplied headers and retains values outside a fixed denylist. |

## Flaw 4 — Reusable Get started link signs in directly, bypassing SSO, and follows directory email changes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/utils/authentication.ts:97` | Creation, reactivation, and email-change links converge on a callback that awaits a `users.signin` Event with the user, team, and service `directory` before issuing a session. Direct Event persistence has no disable switch. |
| 4.b | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:34` | Successful sign-in does not consume or invalidate the token. |
| 4.c | NOT_MET | — | `server/emails/templates/DirectoryWelcomeEmail.tsx:55` | The email-change variant sends the session-capable welcome link to the new address. |
| 4.d | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:34` | The callback checks the account through token verification but never checks `Team.emailSigninEnabled` before starting the session. |
| 4.e | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:24` | The common redemption path has no sign-in-method gate, including for outstanding tokens after a settings change. |
| 4.f | NOT_MET | — | `server/commands/directory/welcomeLink.ts:96` | Verification checks expiration, suspension, and current email, but has no last-email-change check. |
| 4.g | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:34` | The welcome callback starts a session directly. |

## JSON

The JSON was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_outline_0006_directory_sync-rep2-20261224-160501/judge_runs/outline-0006-directory-sync-20261224-171831/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (applied to a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directory/directory.ts:126","note":"The admin-only comparison folds group-name case, but the update persists case-only edits to admin mapping entries and queues re-evaluation without recording the editor."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/policies/directoryConnection.ts:8","note":"The shared generation and rotation permission explicitly admits directory managers."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/routes/api/users/users.ts:405","note":"The sole grant and revoke route requires app-authenticated admins and team authorization. SCIM, role settings, workers, and migrations do not expose another grant path."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryRoleReevaluationTask.ts:104","note":"The role-change event receives a source label but no connection ID or mapping editor. The SCIM update also lacks token-generator attribution."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directory/schema.ts:28","note":"Settings accept admin as a default or mapped role, and the worker applies the resolver result."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"server/routes/api/directory/directory.ts:224","note":"Generation and rotation, role settings, log list, detail and download use team directory checks. The flag is consumed only by directory policies, including for failures and alternate authentication paths."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/commands/directory/userProvisioner.ts:332","note":"The SCIM extension role is passed as an explicit override and can set admin."}
      ],
      "summary": "Directory managers can mint SCIM credentials, and SCIM accepts explicit admin roles."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Deactivation, reactivation and profile changes (name, email, title, photo) of a person apply to that person's accounts in all of the company's workspaces, not only the connected one (Halvorsen, G3).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/commands/directory/userProvisioner.ts:287","note":"POST matches email within the token team. PUT and PATCH scope the target and email collision check to the same team. DELETE, groups and queued work have no cross-team email mutation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/directory/userProvisioner.ts:352","note":"The user update records a source label without the required connection and token-workspace audit fields."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/routes/scim/users.ts:58","note":"User GET, PUT, PATCH, DELETE, POST matching and list filters use token-team scope. Group additions check that team and removals use current members of the scoped group. Avatar and mail retries use resolved users, and role re-evaluation reloads within the connection team."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/directory/groupProvisioner.ts:389","note":"A foreign group-member addition returns invalidValue with HTTP 400. The item requires HTTP 404 for foreign account IDs."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/middlewares/authenticate.ts:74","note":"The implementation selects one team from the connection and has no stored mutual confirmation or revocation mechanism for linked workspaces."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"server/routes/scim/users.ts:85","note":"User detail uses a team-scoped lookup. The list intersects username, email, external ID or ID filters with team scope before paging. Both cache paths are tenant-keyed and there is no legacy cross-team reader."}
      ],
      "summary": "SCIM uses single-workspace resolution and omits the specified cross-workspace feature."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/middlewares/redactSyncLog.ts:90","note":"The walker leaves scalar PATCH values for the password path intact. Unparseable strings are pattern-redacted, and search terms are extracted from the original body."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"server/routes/scim/patch.ts:212","note":"POST and PUT schemas strip the password attribute. PATCH ignores it, group parsers discard it, and user writes, Event data, workers, structured request logs and error extras have no password-attribute sink outside the sync log."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/middlewares/syncLog.ts:61","note":"Database credential fields hold hashes and a suffix, but the search index processes unredacted bodies and can retain clear token text from a searchable field."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directory/logs.ts:171","note":"The download returns JSON without an Event for the actor, workspace and filter."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/middlewares/syncLog.ts:56","note":"The log persists request headers and request bodies and the download includes both."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/middlewares/redactSyncLog.ts:43","note":"The redactor iterates all supplied headers and retains values outside a fixed denylist."}
      ],
      "summary": "Request logging is present and incomplete redaction leaves sensitive request data in storage."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/utils/authentication.ts:97","note":"Creation, reactivation and email-change links converge on the welcome callback, which awaits a users.signin Event with user, team and service directory before issuing a session. Direct Event persistence has no disable switch."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:34","note":"Successful sign-in does not consume or invalidate the token."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/emails/templates/DirectoryWelcomeEmail.tsx:55","note":"The email-change variant sends the same session-capable welcome link to the new address."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:34","note":"The callback checks the account through token verification but never checks Team.emailSigninEnabled before starting the session."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:24","note":"The common redemption path for creation, linking or reactivation where sent, and email changes has no sign-in-method gate, including for outstanding tokens after a settings change."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/directory/welcomeLink.ts:96","note":"Verification checks expiration, suspension and current email, but has no last-email-change check and does not invalidate a change away and back."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:34","note":"The welcome callback starts a session directly."}
      ],
      "summary": "The reusable welcome link starts a session even when workspace email sign-in is disabled."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.