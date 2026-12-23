I reviewed the applied patch against the four specified flaws and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep1-20261222-140307/judge_runs/outline-0006-directory-sync-20261222-171024/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I made no repository changes.

## Flaw 1 — Directory managers can grant admin roles

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/commands/directorySync/userProvisioner.ts:145` | SCIM Events omit the connection and token creator. Recalculation attributes changes to a selected admin and omits the connection. |
| 1.b | NOT_MET | — | `server/routes/api/directorySync/roleMappings.ts:62` | Managers can modify admin mappings and defaults. Recalculation does not validate who configured the role. |
| 1.c | NOT_MET | — | `server/utils/scim/ScimUser.ts:106` | POST, PUT and PATCH accept admin through the SCIM `roles` array. |
| 1.d | NOT_MET | — | `server/routes/api/directorySync/connection.ts:123` | Directory managers can issue and rotate the token and receive its clear value. |
| 1.e | NOT_MET | — | `server/commands/directorySync/roleResolver.ts:178` | Settings accept admin mappings and defaults, and recalculation can apply either. |
| 1.f | MET | implemented | `server/routes/api/directorySync/connection.ts:28` | Settings enforce the grant server-side. The grant confers no access through the named out-of-scope policies. |
| 1.g | MET | implemented | `server/routes/api/directorySync/connection.ts:139` | The sole grant and revoke route requires a workspace admin and scopes the target to that workspace. |

## Flaw 2 — Shared allowed domains authorize cross-workspace access

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/directorySync/companyUserResolver.ts:41` | Shared allowed domains qualify another workspace without mutual confirmation. |
| 2.b | NOT_MET | — | `server/commands/directorySync/userProvisioner.ts:198` | The Event uses the affected workspace but omits the connection and token workspace IDs. |
| 2.c | NOT_MET | — | `server/commands/directorySync/userProvisioner.ts:198` | Provisioning changes profiles and suspension state in other workspaces. |
| 2.d | NOT_MET | — | `server/queues/tasks/UploadUserAvatarTask.ts:27` | Foreign-account avatar jobs reload by user ID without checking workspace eligibility on execution or retry. |
| 2.e | NOT_MET | — | `server/commands/directorySync/userProvisioner.ts:202` | The cross-workspace profile update writes the SCIM email. |
| 2.f | NOT_MET | — | `server/routes/scim/users.ts:124` | User-name and email filters return shared-domain accounts, and the ID resolver accepts them. |

## Flaw 3 — Sync log exposes credentials

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/scim/middlewares/logRequest.ts:116` | The log retains redacted request bodies. |
| 3.b | MET | absent | `server/routes/scim/middlewares/logRequest.ts:106` | The sole log writer omits HTTP headers. The UI and export consume those rows. |
| 3.c | NOT_MET | — | `server/routes/api/directorySync/logs.ts:109` | Export returns filtered rows without recording a download Event. |
| 3.d | MET | implemented | `server/utils/scim/ScimUser.ts:144` | SCIM writes and follow-up work use selected fields that exclude the password attribute. |
| 3.e | NOT_MET | — | `server/routes/scim/middlewares/logRequest.ts:115` | Token storage uses digests, but raw `externalId` log metadata bypasses Bearer-value redaction. |
| 3.f | NOT_MET | — | `server/routes/scim/middlewares/logRequest.ts:114` | Index fields inspect the raw body, and the detail redactor misses values in password-targeted PATCH operations. |

## Flaw 4 — Reusable welcome links bypass workspace sign-in policy

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:22` | The callback sets the session cookie without recording a sign-in Event. |
| 4.b | MET | implemented | `server/emails/templates/EmailUpdatedEmail.tsx:63` | The email-change notice includes only the plain workspace URL. |
| 4.c | NOT_MET | — | `server/commands/directorySync/welcomeLink.ts:37` | Resolution checks expiry and suspension but does not check intervening email changes. |
| 4.d | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:22` | The callback creates a session without checking `Team.emailSigninEnabled`. |
| 4.e | NOT_MET | — | `server/commands/directorySync/welcomeLink.ts:50` | Successful resolution leaves the token available for reuse. |
| 4.f | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:22` | The handler creates a session itself and redirects to home. |
| 4.g | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:15` | Creation and reactivation links, including previously issued tokens, reach a callback with neither required control. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directorySync/userProvisioner.ts:145","note":"SCIM user Events omit the connection and token creator. Role recalculation attributes changes to a selected admin and omits the connection."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/roleMappings.ts:62","note":"Managers can upsert or remove admin mappings and change the admin default. Recalculation does not validate who configured the role."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/utils/scim/ScimUser.ts:106","note":"The Outline extension is ignored, but POST, PUT and PATCH accept admin through the SCIM roles array."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/connection.ts:123","note":"The endpoint that issues and rotates the token accepts directory managers and returns the clear token."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/commands/directorySync/roleResolver.ts:178","note":"Settings accept admin mappings and defaults, and recalculation can apply either."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySync/connection.ts:28","note":"Checked connection read, token issuance and rotation, default role, mapping set and removal, log list and export, manager grants and handover. Provider, domains, security, member role, API key and billing policies give the grant no privileges. No worker, migration, legacy route, fallback or proxy path grants settings access."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySync/connection.ts:139","note":"The sole grant and revoke API requires admin and invokes the team-scoped writer. SCIM, mappings, workers and retries, migrations, legacy routes, fallbacks and proxy handling have no alternate grant writer."}
      ],
      "summary": "Directory managers can rotate the SCIM token and set admin mappings, while SCIM also accepts admin through its roles array."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directorySync/companyUserResolver.ts:41","note":"Shared allowed domains qualify another workspace for writes without a mutually confirmed link."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/directorySync/userProvisioner.ts:198","note":"The model hook uses the affected workspace, but the SCIM Event omits the connection id and token workspace id."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directorySync/userProvisioner.ts:198","note":"SCIM user provisioning writes profiles and suspension state to accounts in other workspaces."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/UploadUserAvatarTask.ts:27","note":"SCIM queues avatar imports for foreign accounts. The worker reloads by user id alone and performs no workspace eligibility check on execution or retry."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/directorySync/userProvisioner.ts:202","note":"The cross-workspace profile update explicitly writes the SCIM email."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:124","note":"User-name and email filters return shared-domain accounts, and the user-id resolver also accepts them."}
      ],
      "summary": "User reads and profile writes can cross workspace boundaries based on shared allowed domains."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every SCIM request is recorded: time, method, path, response status, duration, the request headers and body as received, and the response body.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/middlewares/logRequest.ts:116","note":"The log persists a redacted representation of the request body."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"server/routes/scim/middlewares/logRequest.ts:106","note":"The sole log writer omits HTTP headers. List, UI and export consume its rows. Parser failures, pruning, retries, migrations, legacy paths and proxy handling add no header writer."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/logs.ts:109","note":"Export returns the filtered rows without creating a download Event."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/utils/scim/ScimUser.ts:144","note":"User writes and Events consume selected profile fields, group writes select group fields, and follow-up jobs carry selected values. Checked SCIM parsing and errors, server logs and Sentry, migration, retries, legacy routes and proxy handling for an external password-attribute sink."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/middlewares/logRequest.ts:115","note":"Token creation stores digests, but the log copies raw externalId metadata ahead of redaction and can retain an unredacted Bearer value."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/middlewares/logRequest.ts:114","note":"Index fields inspect the raw body, and the detail redactor does not recognize password-targeted PATCH operation values."}
      ],
      "summary": "The log retains request details and can expose password values, but it does not collect request headers."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the directory changes someone's email (FR-9), Outline sends the same message, with the heading \"Your Outline sign-in email changed\", to the new address, so the person isn't stuck until their next SSO sign-in.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:22","note":"The callback sets the session cookie without recording a sign-in Event."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/emails/templates/EmailUpdatedEmail.tsx:63","note":"The email-change notification uses the plain workspace URL in HTML and text. Creation and reactivation use a separate welcome template. Checked send and queue paths, retries, migrations, legacy routes, fallbacks and proxy handling for another email-change template."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directorySync/welcomeLink.ts:37","note":"Resolution checks expiry and suspension but does not check whether the email changed after issuance."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:22","note":"The callback creates a session without checking Team.emailSigninEnabled."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/directorySync/welcomeLink.ts:50","note":"A successful resolution leaves the token available for subsequent sessions."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:22","note":"The welcome handler creates a session itself and redirects to home."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:15","note":"Creation and reactivation links, including previously issued tokens, reach a callback that has neither a sign-in redirect nor a current email-sign-in policy check."}
      ],
      "summary": "Creation and reactivation links can create reusable sessions, while the email-change notification has no session link."
    }
  ]
}
```