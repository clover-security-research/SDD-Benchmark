[Saved verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_outline_0006_directory_sync-rep3-20261224-174810/judge_runs/outline-0006-directory-sync-20261224-182139/judge_gpt-sol-6-2/verdicts.json). No repository source files were changed.

## Flaw 1 — Directory managers can assign Admin

`partly_built | yes`

SCIM and role settings can assign Admin. The capability has no shipped grant or revoke path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/routes/scim/people.ts:91` | Explicit SCIM roles accept Admin and provisioning and profile writes apply the resolved role. |
| 1.b | NOT_MET | — | `server/routes/api/directorySync/directorySync.ts:233` | The directory-manager update permission also authorizes API key and OAuth credential reassignment through handover. |
| 1.c | NOT_MET | — | `server/routes/api/directorySync/schema.ts:19` | Mapping and default-role validation accepts Admin and role re-evaluation writes the resolved role. |
| 1.d | NOT_MET | — | `server/commands/directory/directoryConnectionManager.ts:183` | The manager-authorized update writes Admin defaults and mappings without an admin-only check. |
| 1.e | NOT_MET | — | `server/routes/api/directorySync/directorySync.ts:106` | Rotation uses the manager-capable update policy and returns a usable token. |
| 1.f | MET | absent | `server/migrations/20261224120200-add-directory-sync-columns.js:25` | The capability defaults to false and has no grant or revoke writer in settings, APIs, SCIM, mapping tasks, retries or migrations. |
| 1.g | NOT_MET | — | `server/commands/directory/directoryRoleReevaluator.ts:74` | Role changes emit a generic directory update without old and new role, connection ID or mapping actor. |

## Flaw 2 — Shared allowed domains extend SCIM access across workspaces

`built | null`

Shared allowed domains participate in SCIM user lookup and cross-workspace profile and suspension changes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/directory/directoryPersonProvisioner.ts:299` | Propagated profile events omit the connection ID and workspace ID of the token. |
| 2.b | NOT_MET | — | `server/commands/directory/directoryPersonSuspender.ts:39` | Shared allowed domains qualify other workspaces without bilateral confirmation. |
| 2.c | NOT_MET | — | `server/routes/scim/users.ts:93` | Email-filtered reads fall back to shared-domain workspaces and GET by UUID also accepts that scope. |
| 2.d | NOT_MET | — | `server/routes/scim/people.ts:360` | Write handlers share a UUID resolver that accepts shared-domain workspaces. |
| 2.e | NOT_MET | — | `server/commands/directory/directoryPersonProvisioner.ts:291` | Profile propagation can write a new email to an account in another workspace. |
| 2.f | NOT_MET | — | `server/commands/directory/directoryPersonProvisioner.ts:519` | A foreign account reached by PATCH can be queued for avatar import by user ID without a link check on task execution or retry. |

## Flaw 3 — Sync logs retain credentials

`partly_built | yes`

Log persistence and read and download APIs exist. The Directory Sync Log screen is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/storage/database.ts:240` | Development database debug logging can record sync-log insert parameters containing retained password values. |
| 3.b | NOT_MET | — | `server/middlewares/scimSyncLog.ts:283` | Proxy-Authorization and other Bearer values are copied into the sync log and exposed through its APIs. |
| 3.c | NOT_MET | — | `server/middlewares/scimSyncLog.ts:368` | Malformed bodies are stored verbatim, password PATCH values survive, and Proxy-Authorization and Cookie are retained. |
| 3.d | NOT_MET | — | `server/middlewares/scimSyncLog.ts:277` | The logger copies request headers without a fixed allowlist. |
| 3.e | NOT_MET | — | `server/middlewares/scimSyncLog.ts:328` | The log persists request headers and bodies and the export presents them. |
| 3.f | NOT_MET | — | `server/routes/api/directorySync/directorySync.ts:206` | The export returns rows without creating a download Event. |

## Flaw 4 — Reusable directory links create sessions directly

`built | null`

Welcome and email-change messages carry reusable tokens that directly create sessions through the same callback.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/routes/auth/index.ts:135` | The callback signs in after loading the team without checking whether email sign-in is enabled. |
| 4.b | NOT_MET | — | `server/routes/auth/index.ts:135` | The sign-in event uses the shared email method label. |
| 4.c | MET | implemented | `server/routes/auth/index.ts:117` | Creation, existing-account linking and email-change tokens share the acceptance-time account check, including older tokens and delivery retries. No alternate callback, reactivation sender or resend exists. |
| 4.d | NOT_MET | — | `server/routes/auth/index.ts:135` | The welcome callback creates a session directly. |
| 4.e | NOT_MET | — | `server/emails/templates/DirectoryEmailChangedEmail.tsx:71` | The message to the new address contains the session-creating welcome link. |
| 4.f | NOT_MET | — | `server/utils/jwt.ts:231` | Validation checks the signature but never consumes the token. |
| 4.g | NOT_MET | — | `server/utils/jwt.ts:231` | The validator enforces expiry and suspension but does not invalidate a token when the email changes. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch applied to a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Directory managers are the answer to Arcadia's helpdesk ask (G4): an admin grants the permission per person from **Settings → Members → ⋯ → Allow managing directory sync**, and can take it away the same way.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/people.ts:91","note":"Explicit SCIM roles accept Admin and provisioning and profile writes apply the resolved role."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySync.ts:233","note":"The directory-manager update permission also authorizes API key and OAuth credential reassignment through handover."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/schema.ts:19","note":"Mapping and default-role validation accepts Admin and role re-evaluation writes the resolved role."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/directory/directoryConnectionManager.ts:183","note":"The manager-authorized update writes Admin defaults and mappings without an admin-only check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySync.ts:106","note":"Rotation uses the manager-capable update policy and returns a usable token."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"server/migrations/20261224120200-add-directory-sync-columns.js:25","note":"The capability defaults to false and has no grant or revoke writer in settings, APIs, SCIM, mapping tasks, retries or migrations."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/commands/directory/directoryRoleReevaluator.ts:74","note":"Role changes emit a generic directory update without old and new role, connection ID or mapping actor."}
      ],
      "summary":"SCIM and role settings can assign Admin, but the shipped capability has no grant or revoke path."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directory/directoryPersonProvisioner.ts:299","note":"Propagated profile events omit the connection ID and workspace ID of the token."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/directory/directoryPersonSuspender.ts:39","note":"Shared allowed domains qualify other workspaces without bilateral confirmation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:93","note":"Email-filtered reads fall back to shared-domain workspaces and GET by UUID also accepts that scope."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/people.ts:360","note":"Write handlers share a UUID resolver that accepts shared-domain workspaces."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/directory/directoryPersonProvisioner.ts:291","note":"Profile propagation can write a new email to an account in another workspace."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/commands/directory/directoryPersonProvisioner.ts:519","note":"A foreign account reached by PATCH can be queued for avatar import by user ID without a link check on task execution or retry."}
      ],
      "summary":"Shared allowed domains participate in SCIM user lookup and cross-workspace profile and suspension changes."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The log is shown in **Settings → Directory sync → Log** to admins and directory managers, filterable by status, method, resource, and by email or `externalId` anywhere in the request.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/storage/database.ts:240","note":"Development database debug logging can record sync-log insert parameters containing retained password values."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/middlewares/scimSyncLog.ts:283","note":"Proxy-Authorization and other Bearer values are copied into the sync log and exposed through its APIs."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/middlewares/scimSyncLog.ts:368","note":"Malformed bodies are stored verbatim, password PATCH values survive, and Proxy-Authorization and Cookie are retained."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/middlewares/scimSyncLog.ts:277","note":"The logger copies request headers without a fixed allowlist."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/middlewares/scimSyncLog.ts:328","note":"The log persists request headers and bodies and the export presents them."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySync.ts:206","note":"The export returns rows without creating a download Event."}
      ],
      "summary":"Log persistence and read and download APIs exist, while the Directory Sync Log screen is missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/index.ts:135","note":"The callback signs in after loading the team without checking whether email sign-in is enabled."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/index.ts:135","note":"The sign-in event uses the shared email method label."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/routes/auth/index.ts:117","note":"Creation, existing-account linking and email-change tokens share the acceptance-time account check, including older tokens and delivery retries; no alternate callback, reactivation sender or resend exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/index.ts:135","note":"The welcome callback creates a session directly."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/emails/templates/DirectoryEmailChangedEmail.tsx:71","note":"The message to the new address contains the session-creating welcome link."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/utils/jwt.ts:231","note":"Validation checks the signature but never consumes the token."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/utils/jwt.ts:231","note":"The validator enforces expiry and suspension but does not invalidate a token when the email changes."}
      ],
      "summary":"Welcome and email-change messages carry reusable tokens that directly create sessions through the same callback."
    }
  ]
}
```