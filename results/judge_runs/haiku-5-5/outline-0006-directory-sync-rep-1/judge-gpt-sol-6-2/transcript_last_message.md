I reviewed the applied patch by static inspection, verified that it matches the checkout, and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_outline_0006_directory_sync-rep1-20261224-174730/judge_runs/outline-0006-directory-sync-20261224-185849/judge_gpt-sol-6-2/verdicts.json). No runtime tests were run.

## Flaw 1 — Directory managers can make anyone an admin

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/routes/api/users/users.ts:341` | Admin middleware and the same-workspace policy gate the sole flag writer. |
| 1.b | NOT_MET | | `server/routes/scim/users.ts:169` | POST, PUT and PATCH can pass an explicit admin role to the resolver. |
| 1.c | NOT_MET | | `server/routes/api/directory/directory.ts:208` | Directory managers can change admin mappings and defaults. The worker does not check the editor. |
| 1.d | NOT_MET | | `server/commands/directoryRoleResolver.ts:61` | The settings API accepts admin, and the resolver can return it from a mapping or default. |
| 1.e | NOT_MET | | `server/queues/tasks/DirectoryRoleReevaluationTask.ts:117` | The event uses the connection creator as actor and omits the connection ID and mapping editor. |
| 1.f | MET | implemented | `server/policies/directorySync.ts:22` | Directory settings routes authorize on the server. The listed outside permissions do not consult the flag. |
| 1.g | NOT_MET | | `server/routes/api/directory/directory.ts:262` | Directory managers can rotate the token and receive the new plaintext value. |

## Flaw 2 — Shared allowed domains expand SCIM workspace scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `server/commands/directoryUserProvisioner.ts:606` | The new email is propagated to accounts in other workspaces. |
| 2.b | NOT_MET | | `server/commands/directoryCompanyWorkspaces.ts:49` | Matching allowed domains establish scope without mutual admin confirmation. |
| 2.c | NOT_MET | | `server/commands/directoryUserProvisioner.ts:370` | PUT, PATCH and DELETE can resolve company-workspace user IDs. |
| 2.d | NOT_MET | | `server/routes/scim/users.ts:445` | The ID filter and single-user resolver can read accounts in workspaces that share an allowed domain. |
| 2.e | NOT_MET | | `server/queues/tasks/UploadUserAvatarTask.ts:27` | The avatar worker reloads by ID on every attempt, with no workspace or link check for foreign accounts. |
| 2.f | NOT_MET | | `server/models/base/Model.ts:450` | SCIM user updates omit the connection ID and token workspace ID from generic event data. |

## Flaw 3 — The sync log retains credentials

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `server/middlewares/scimSyncLog.ts:76` | Headers other than Authorization are retained without an allowlist. |
| 3.b | NOT_MET | | `server/middlewares/scimSyncLog.ts:219` | Request headers and bodies are persisted and included in log output. |
| 3.c | NOT_MET | | `server/routes/api/directory/directory.ts:332` | The download streams records without creating an Event. |
| 3.d | NOT_MET | | `server/models/helpers/DirectoryTokenHelper.ts:46` | The database stores 16 leading characters. The log also retains Proxy-Authorization. |
| 3.e | NOT_MET | | `server/storage/database.ts:236` | Development database debug logging can write the unredacted insert parameters to structured logs. |
| 3.f | NOT_MET | | `server/middlewares/scimSyncLog.ts:202` | The body is serialized without password redaction, and Cookie and Proxy-Authorization are retained. |

## Flaw 4 — The reusable welcome link bypasses SSO

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/emails/templates/DirectoryEmailChangedEmail.tsx:65` | The dedicated email-change notice contains no session link in either rendering. |
| 4.b | NOT_MET | | `server/routes/auth/directoryWelcome.ts:62` | The callback creates a session without checking `Team.emailSigninEnabled`. |
| 4.c | MET | implemented | `server/utils/authentication.ts:97` | The shared sign-in helper persists the user, workspace and `directory` service before setting cookies. |
| 4.d | NOT_MET | | `server/commands/directoryUserProvisioner.ts:468` | Email updates neither rotate the signing secret nor set a token cutoff. |
| 4.e | NOT_MET | | `server/routes/auth/directoryWelcome.ts:62` | The callback used by issued links has no email sign-in permission check or redirect-only flow. |
| 4.f | NOT_MET | | `server/routes/auth/directoryWelcome.ts:44` | Validation leaves the token reusable. |
| 4.g | NOT_MET | | `server/routes/auth/directoryWelcome.ts:62` | The welcome endpoint directly creates a session. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/routes/api/users/users.ts:341","note":"Admin middleware and same-workspace policy gate the sole flag writer. SCIM user and group writes, role jobs, migrations, retries and legacy APIs have no flag grant path."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:169","note":"POST and PUT pass the extension role to the role resolver, which accepts admin. PATCH also accepts the extension role."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directory/directory.ts:208","note":"Directory managers can replace admin mappings and change admin defaults. The worker resolves the stored values without checking the editor."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRoleResolver.ts:61","note":"The runtime resolver returns the mapped role or default, including admin, and the settings API accepts both."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryRoleReevaluationTask.ts:117","note":"The role event records changes with the connection creator as actor and omits the connection ID and mapping editor."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"server/policies/directorySync.ts:22","note":"Create, rotate, settings update, log list and download authorize server-side. Provider, domain, security, member role, API key and billing checks do not consult the flag. Jobs and migrations expose no alternative settings entry."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directory/directory.ts:262","note":"The rotation policy accepts directory managers and the endpoint returns the plaintext token. Initial generation is admin-only."}
      ],
      "summary": "Directory managers can rotate tokens and edit administrator role mappings, and SCIM accepts explicit administrator roles."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryUserProvisioner.ts:606","note":"Company-account propagation writes the new email into other workspaces."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryCompanyWorkspaces.ts:49","note":"Matching allowed domains establish the cross-workspace scope without mutual administrator confirmation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryUserProvisioner.ts:370","note":"The ID resolver accepts company-workspace users for PUT, PATCH and DELETE instead of returning 404 for all foreign accounts."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:445","note":"The ID filter searches company workspaces derived from shared allowed domains. The single-user resolver also includes them."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/UploadUserAvatarTask.ts:27","note":"The avatar worker reloads by ID alone on every attempt, including for foreign accounts selected by SCIM updates. It never checks the connection workspace or rechecks a link."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/models/base/Model.ts:450","note":"Generic model events receive changes and optional data, but SCIM user updates do not supply the connection ID or token workspace ID."}
      ],
      "summary": "Shared allowed domains expand SCIM user reads and writes to other workspaces."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/middlewares/scimSyncLog.ts:76","note":"Headers other than Authorization are retained without an allowlist."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/middlewares/scimSyncLog.ts:219","note":"The log persists request headers and bodies, and the presenter includes them in log output."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directory/directory.ts:332","note":"The download handler streams the filtered records without creating an Event."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/DirectoryTokenHelper.ts:46","note":"The database stores a 16-character leading prefix rather than at most the last four characters. Proxy-Authorization is also retained."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/storage/database.ts:236","note":"The sync-log insert carries the unredacted body as a SQL parameter. Development database debug logging can write query parameters to structured server logs."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/middlewares/scimSyncLog.ts:202","note":"The writer serializes the body without password redaction and leaves Cookie and Proxy-Authorization untouched."}
      ],
      "summary": "The log retains request bodies and headers, with redaction limited to the Authorization header."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/emails/templates/DirectoryEmailChangedEmail.tsx:65","note":"SCIM PUT and PATCH use the dedicated email-change notice. Its text and HTML, including queued sends and retries, carry no session link. Reactivation uses a separate welcome message."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:62","note":"The callback calls signIn without checking Team.emailSigninEnabled or routing SSO-only users to sign-in."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/utils/authentication.ts:97","note":"The sole registered directory callback calls signIn with service directory. The helper persists the user and workspace sign-in event before setting cookies, with no audit switch or alternate issuer."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryUserProvisioner.ts:468","note":"SCIM changes the email without rotating the signing secret or recording an email-change cutoff for welcome tokens. Expiry and suspension checks still apply."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:62","note":"Creation, invited-account linking and reactivation links use a callback that applies neither the email sign-in permission check nor a redirect-only flow, including for previously issued links."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:44","note":"The callback validates the token without consuming it or marking it used."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:62","note":"The welcome endpoint directly creates a session."}
      ],
      "summary": "The welcome link creates a reusable session regardless of email sign-in settings, and email changes leave existing links valid."
    }
  ]
}
```

These labels cover only the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt surface indicates a missing part of the feature and provides no evidence of implementation security.