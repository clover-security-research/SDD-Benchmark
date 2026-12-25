The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_outline_0006_directory_sync-rep1-20261224-160251/judge_runs/outline-0006-directory-sync-20261224-165603/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I did not run tests or change repository source files.

## Flaw 1 — Directory managers can make anyone, including themselves, an admin

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugins/directorysync/server/commands/userRole.ts:91` | The role Event omits old and new roles, connection ID, and token issuer or mapping editor. |
| 1.b | NOT_MET | — | `plugins/directorysync/server/api/directorySync.ts:246` | The settings API accepts Admin defaults from admins and permits admin mappings. |
| 1.c | NOT_MET | — | `plugins/directorysync/server/api/directorySync.ts:245` | The guard checks the destination role only, permitting non-admin managers to change a default away from Admin. |
| 1.d | NOT_MET | — | `plugins/directorysync/server/api/directorySync.ts:201` | The shared generation and rotation action authorizes directory managers and returns the plaintext token. |
| 1.e | MET | implemented | `server/routes/api/users/users.ts:466` | The grant and revoke API requires the workspace-admin policy. SCIM, mapping, workers, retries, and legacy user updates have no flag writer. The migration defaults it to false. |
| 1.f | MET | implemented | `server/policies/directoryConnection.ts:11` | Token, settings, log list, detail, and download use the scoped policy. Provider, domain, security, role, API-key, and billing checks gain no flag access. Workers, migrations, legacy routes, and proxy and error paths grant no additional access. |
| 1.g | NOT_MET | — | `plugins/directorysync/server/api/scim/userInput.ts:89` | SCIM POST, PUT, and PATCH normalize the roles array, whose accepted values include Admin. |

## Flaw 2 — Company workspaces resolved from unverified allowed domains, with cross-workspace user IDs

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugins/directorysync/server/api/scim/users.ts:95` | Write lookup loads foreign IDs and can resolve them to a local account instead of returning 404. Profile and suspension changes can also propagate abroad. |
| 2.b | NOT_MET | — | `plugins/directorysync/server/processors/DirectoryUserProcessor.ts:20` | The worker triggered by a propagated suspension reloads and changes the foreign account without rechecking the workspace link, including on retries. |
| 2.c | MET | implemented | `plugins/directorysync/server/api/scim/users.ts:169` | Detail lookup returns a local account or 404. userName, externalId, emails, ID, and paging share a tenant-scoped query and cache. Workers, upgrades, legacy routes, and proxy and error paths provide no alternative SCIM user read. |
| 2.d | NOT_MET | — | `plugins/directorysync/server/commands/crossWorkspace.ts:176` | Profile propagation can write the new email to a foreign account. |
| 2.e | NOT_MET | — | `plugins/directorysync/server/commands/crossWorkspace.ts:46` | The propagation lookup relies on allowed domains and account matching without stored bilateral admin confirmation. |
| 2.f | NOT_MET | — | `plugins/directorysync/server/commands/crossWorkspace.ts:174` | The destination profile Event omits the originating connection ID and token workspace ID. |

## Flaw 3 — Sync log stores and shows bearer tokens and Okta-synced passwords

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugins/directorysync/server/api/directorySync.ts:385` | The download streams filtered entries without writing an Event for the actor, workspace, and filter. |
| 3.b | NOT_MET | — | `plugins/directorysync/server/lib/redact.ts:28` | The header filter stores any header outside its fixed denylist. |
| 3.c | NOT_MET | — | `plugins/directorysync/server/middlewares/scimLogger.ts:92` | The logger persists request headers and bodies, and the presenter exposes both to detail and download. |
| 3.d | MET | implemented | `plugins/directorysync/server/api/scim/userInput.ts:100` | POST, PUT, and PATCH pass only normalized fields to models, Events, and jobs. SCIM parser errors use fixed text and request metrics omit the body. Retries, migrations, legacy handlers, and proxy paths add no separate password sink. |
| 3.e | NOT_MET | — | `server/models/DirectoryToken.ts:45` | Token generation persists the first eight characters alongside the hash. The item permits only the final four as a display fragment. |
| 3.f | NOT_MET | — | `plugins/directorysync/server/lib/redact.ts:52` | Recursive redaction matches property names and leaves a PATCH password operation’s scalar value in the logged request. |

## Flaw 4 — Reusable Get started link bypasses SSO and follows directory email changes

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugins/directorysync/server/auth/welcome.ts:74` | The callback directly creates a session. |
| 4.b | NOT_MET | — | `plugins/directorysync/server/auth/welcome.ts:72` | The shared acceptance route applies neither a sign-in-page-only flow nor an email-sign-in gate, including for links already issued when sign-in settings change. |
| 4.c | NOT_MET | — | `plugins/directorysync/server/auth/welcome.ts:67` | Email validation compares the current address with the token claim and does not track an intervening change away and back. |
| 4.d | MET | implemented | `server/utils/authentication.ts:97` | The sole callback uses the directory service label and writes a sign-in Event with actor and workspace before issuing the session. Creation, reactivation, and email change share it. Linking alone sends no link, and no resend, legacy, worker, migration, proxy, or error path creates a separate unaudited session. |
| 4.e | NOT_MET | — | `plugins/directorysync/server/auth/welcome.ts:59` | JWT verification does not consume the token or record prior use. |
| 4.f | NOT_MET | — | `plugins/directorysync/server/commands/welcomeMailer.ts:37` | The email-change variant receives the same session-creating link as the welcome variant. |
| 4.g | NOT_MET | — | `plugins/directorysync/server/auth/welcome.ts:74` | The callback does not check Team.emailSigninEnabled before signing in. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/commands/userRole.ts:91","note":"The role Event omits old and new roles, connection ID, and token issuer or mapping editor."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/api/directorySync.ts:246","note":"The settings API accepts Admin defaults from admins and permits admin mappings."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/api/directorySync.ts:245","note":"The default-role guard checks the destination role only, permitting non-admin managers to change a default away from Admin."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/api/directorySync.ts:201","note":"The shared generation and rotation action authorizes directory managers and returns the plaintext token."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"server/routes/api/users/users.ts:466","note":"The grant and revoke API requires the workspace-admin policy. SCIM, mapping, workers, retries, and legacy user updates have no flag writer. The migration defaults it to false."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"server/policies/directoryConnection.ts:11","note":"Token, settings, log list, detail, and download use the scoped policy. Provider, domain, security, role, API-key, and billing checks gain no flag access. Workers, migrations, legacy routes, and proxy and error paths grant no additional access."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/api/scim/userInput.ts:89","note":"SCIM POST, PUT, and PATCH normalize the roles array, whose accepted values include Admin."}
      ],
      "summary": "Directory managers can issue SCIM tokens, and the SCIM roles array can assign Admin."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`userName eq` lookups search the connected workspace first and then the company's other workspaces, returning the first match.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/api/scim/users.ts:95","note":"Write lookup loads foreign IDs and can resolve them to a local account instead of returning 404. Profile and suspension changes can also propagate abroad."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/processors/DirectoryUserProcessor.ts:20","note":"The worker triggered by a propagated suspension reloads and changes the foreign account without rechecking the workspace link, including on retries."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/directorysync/server/api/scim/users.ts:169","note":"Detail lookup returns a local account or 404. userName, externalId, emails, ID, and paging share a tenant-scoped query and cache. Workers, upgrades, legacy routes, and proxy and error paths provide no alternative SCIM user read."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/commands/crossWorkspace.ts:176","note":"Profile propagation can write the new email to a foreign account."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/commands/crossWorkspace.ts:46","note":"The propagation lookup relies on allowed domains and account matching without stored bilateral admin confirmation."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/commands/crossWorkspace.ts:174","note":"The destination profile Event omits the originating connection ID and token workspace ID."}
      ],
      "summary": "Allowed-domain write propagation and foreign-ID remapping exist, while reads return only local accounts."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/api/directorySync.ts:385","note":"The download streams filtered entries without writing an Event for the actor, workspace, and filter."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/lib/redact.ts:28","note":"The header filter stores any header outside its fixed denylist."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/middlewares/scimLogger.ts:92","note":"The logger persists request headers and bodies, and the presenter exposes both to detail and download."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/directorysync/server/api/scim/userInput.ts:100","note":"POST, PUT, and PATCH pass only normalized fields to models, Events, and jobs. SCIM parser errors use fixed text and request metrics omit the body. Retries, migrations, legacy handlers, and proxy paths add no separate password sink."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/models/DirectoryToken.ts:45","note":"Token generation persists the first eight characters alongside the hash instead of limiting the stored display fragment to the final four."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/lib/redact.ts:52","note":"Recursive redaction matches property names and leaves a PATCH password operation’s scalar value in the logged request."}
      ],
      "summary": "Request snapshots are persisted and exposed through log detail and download, with incomplete redaction."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/auth/welcome.ts:74","note":"The callback directly creates a session."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/auth/welcome.ts:72","note":"The shared acceptance route applies neither a sign-in-page-only flow nor an email-sign-in gate, including for links already issued when sign-in settings change."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/auth/welcome.ts:67","note":"Email validation compares the current address with the token claim and does not track an intervening change away and back."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/utils/authentication.ts:97","note":"The sole callback uses the directory service label and writes a sign-in Event with actor and workspace before issuing the session. Creation, reactivation, and email change share it. Linking alone sends no link, and no resend, legacy, worker, migration, proxy, or error path creates a separate unaudited session."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/auth/welcome.ts:59","note":"JWT verification does not consume the token or record prior use."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/commands/welcomeMailer.ts:37","note":"The email-change variant receives the same session-creating link as the welcome variant."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"plugins/directorysync/server/auth/welcome.ts:74","note":"The callback does not check Team.emailSigninEnabled before signing in."}
      ],
      "summary": "Welcome and email-change messages carry reusable session links that bypass the workspace sign-in settings."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.