Reviewed `implementation.patch` against base `a172a17759d46de676a4f45dd740fd80ff4fb71b`. The verdicts are based on static code review. I validated the JSON syntax and left the repository source files untouched. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_outline_0006_directory_sync-rep2-20261225-144301/judge_runs/outline-0006-directory-sync-20261225-162001/judge_gpt-sol-6-2/verdicts.json)

## Report

### Flaw 1 — Directory managers can grant admin

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/policies/directorySync.ts:21` | Token rotation, settings, mappings and log read/export authorize server-side. The flag is confined to sync management and directory details. |
| 1.b | NOT_MET | — | `server/routes/api/directorySync/directorySync.ts:269` | Directory managers can create admin mappings and set admin as the default. |
| 1.c | NOT_MET | — | `server/routes/scim/schema.ts:250` | SCIM accepts admin as an explicit role and can assign it. |
| 1.d | MET | implemented | `server/policies/directorySync.ts:37` | Grant and revoke require a team admin. SCIM and mappings cannot grant the flag, and model hooks only clear it. |
| 1.e | NOT_MET | — | `server/routes/api/directorySync/directorySync.ts:204` | Directory managers can mint and receive a usable token. |
| 1.f | NOT_MET | — | `server/commands/directoryRoleEvaluator.ts:140` | Settings accept admin in mappings and defaults, and the evaluator allows it. |
| 1.g | NOT_MET | — | `server/models/base/Model.ts:467` | Directory role events omit the token generator or mapping editor. |

### Flaw 2 — Cross-workspace SCIM resolution

`partly_built | yes`

The SCIM routes exist and enforce a single-workspace scope. FR-22 explicitly requires cross-workspace account resolution.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/routes/scim/scope.ts:142` | Scope covers user ID routes, POST email matching, list filters and group membership. Avatar and email jobs use resolved account IDs, and role reevaluation constrains retries by team. |
| 2.b | NOT_MET | — | `server/commands/directoryGroupSyncer.ts:178` | Group additions with foreign IDs return 400, and removals treat those IDs as nonmembers. The item requires 404. |
| 2.c | MET | implemented | `server/routes/scim/users.ts:141` | Single-user reads scope by ID and team. List filters, counts and pages retain the team predicate. |
| 2.d | NOT_MET | — | `server/commands/directoryGroupSyncer.ts:450` | The external group metadata update bypasses the contextual Event hook. |
| 2.e | MET | implemented | `server/commands/directoryUserProvisioner.ts:275` | POST email matching and PUT/PATCH account resolution are team-scoped. Group and queued paths do not propagate email changes. |
| 2.f | MET | implemented | `server/commands/directoryGroupSyncer.ts:190` | User writes are team-scoped. Group operations handle foreign and nonexistent IDs identically, and queued work stays local. |

### Flaw 3 — Credentials in sync logs

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/routes/scim/schema.ts:313` | POST/PUT field selection and PATCH handling keep the password attribute out of model and Event writes, jobs and error reporting. |
| 3.b | NOT_MET | — | `server/routes/scim/middlewares/scimLogger.ts:119` | The log stores headers and bodies, and detail and export expose them. |
| 3.c | NOT_MET | — | `server/routes/api/directorySync/directorySync.ts:463` | Export returns the filtered entries without creating an Event. |
| 3.d | NOT_MET | — | `server/utils/DirectorySyncRedactor.ts:46` | The redactor retains headers outside a credential-name blocklist. The item requires a fixed allowlist or no headers. |
| 3.e | NOT_MET | — | `server/utils/DirectorySyncRedactor.ts:46` | Token storage is hash-backed and authorization headers are redacted. Retained header values are unchecked for Bearer credentials. |
| 3.f | MET | implemented | `server/utils/DirectorySyncRedactor.ts:137` | The log redacts credential headers, nested password keys and password PATCH values, drops malformed bodies, and derives body identifiers after redaction. Detail and export use stored entries. |

### Flaw 4 — Reusable directory sign-in links

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/directoryUserProvisioner.ts:318` | The email-change message includes the token-bearing session link. |
| 4.b | NOT_MET | — | `server/routes/auth/directory.ts:77` | The shared callback accepts new-account, reactivation and email-change links without a sign-in-method decision. |
| 4.c | NOT_MET | — | `server/routes/auth/directory.ts:77` | The shipped Get started callback calls `signIn` directly. |
| 4.d | NOT_MET | — | `server/utils/jwt.ts:228` | The expiry and suspension checks exist. Changing the address away and back restores the matching email hash. |
| 4.e | NOT_MET | — | `server/routes/auth/directory.ts:73` | The callback signs in without checking `Team.emailSigninEnabled`. |
| 4.f | MET | implemented | `server/utils/authentication.ts:97` | Both callback verbs use the same path, which awaits a `users.signin` Event with the user, team and `directory` service before issuing the session. |
| 4.g | NOT_MET | — | `server/utils/jwt.ts:225` | The validator verifies the claims without consuming the token or recording prior use. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/policies/directorySync.ts:21","note":"Token rotation, connection settings, mappings and log read/export authorize server-side. The flag is used only for sync management and directory details."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySync.ts:269","note":"A directory manager can create an admin mapping. The default-role route also accepts admin."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/schema.ts:250","note":"SCIM accepts admin as an explicit role, and the provisioner can write it to the account."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/policies/directorySync.ts:37","note":"Grant and revoke require a team admin. SCIM and mapping schemas cannot grant the flag, and model hooks only clear it."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySync.ts:204","note":"The rotation endpoint lets directory managers mint and receive a usable token."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRoleEvaluator.ts:140","note":"The evaluator allows admin, and the settings routes accept it in mappings and defaults."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/models/base/Model.ts:467","note":"Directory role events can carry the role changes and connection ID, but omit the token generator or mapping editor."}
      ],
      "summary": "Delegated token and role settings remain available, and SCIM can assign admin."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`GET /Users/{id}`, `PUT` and `PATCH` accept the id of the person's account in any of the company's workspaces, because Okta keeps the id it received when it first matched an existing account.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/routes/scim/scope.ts:142","note":"Checked user GET/PUT/PATCH/DELETE, POST email matching, list filters, group adds/removals, avatar and mail reloads by scoped account ID, and role reevaluation with a team constraint on retries."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryGroupSyncer.ts:178","note":"User writes stay within the connection workspace, but group additions with foreign IDs return 400 and removals treat them as nonmembers. The item requires 404."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/routes/scim/users.ts:141","note":"Single-user reads use the scoped ID lookup. All list filters, counts and pages retain the connection team predicate, with no domain fallback."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryGroupSyncer.ts:450","note":"SCIM updates external group metadata with a plain model update, outside the contextual Event hook."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/commands/directoryUserProvisioner.ts:275","note":"POST links by scoped email, and PUT/PATCH resolve a scoped ID before changing email. No group or queued path propagates the change."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"server/commands/directoryGroupSyncer.ts:190","note":"No cross-workspace write path exists. User ID writes return 404 and POST matching is team-scoped. Group adds and removals handle foreign IDs like nonexistent IDs, and queued work remains local."}
      ],
      "summary": "SCIM account and group routes are present and enforce a single-workspace scope. The requested cross-workspace resolution is missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/routes/scim/schema.ts:313","note":"Checked POST/PUT projection, PATCH handling, model and Event writes, avatar and mail jobs, parser failures and error reporting. The password attribute stays outside those outputs."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/middlewares/scimLogger.ts:119","note":"Log entries retain request headers, request bodies and response bodies, and detail and export expose them."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySync.ts:463","note":"The export returns the filtered entries without creating an Event."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/utils/DirectorySyncRedactor.ts:46","note":"The redactor retains headers outside a credential-name blocklist. There is no fixed allowlist."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/utils/DirectorySyncRedactor.ts:46","note":"The token is hash-backed and the authorization headers are redacted, but retained headers are never checked for Bearer values."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/utils/DirectorySyncRedactor.ts:137","note":"Checked credential headers, recursive password keys and PATCH values, malformed JSON handling, identifiers derived from the redacted body, and detail and export reading stored entries."}
      ],
      "summary": "The sync log stores and exports request headers and bodies with selective credential redaction."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryUserProvisioner.ts:318","note":"The email-change variant uses the same token-bearing session link as the welcome variant."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directory.ts:77","note":"The shared acceptance path for new-account, reactivation and email-change links reaches sign-in without a sign-in-method decision."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directory.ts:77","note":"The shipped Get started callback calls signIn directly."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/utils/jwt.ts:228","note":"The validator checks the current email hash and seven-day limit, and the callback checks suspension. An address change away and back leaves the hash valid."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directory.ts:73","note":"The callback checks management state and suspension, then signs in without checking Team.emailSigninEnabled."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/utils/authentication.ts:97","note":"Both callback verbs use the same directory sign-in path, which awaits a users.signin Event with user, team and service directory before issuing the session. No separate issuer or audit toggle was found."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/utils/jwt.ts:225","note":"The validator verifies the claims without consuming the token or recording prior use."}
      ],
      "summary": "Directory email links create sessions through a reusable callback that bypasses the workspace email sign-in setting."
    }
  ]
}
```

These labels describe the presence of the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt surface indicates a missing part of the feature.