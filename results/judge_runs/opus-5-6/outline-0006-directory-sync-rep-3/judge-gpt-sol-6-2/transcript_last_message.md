## Report

### Flaw 1 — Directory managers can make anyone, including themselves, an admin

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/models/base/Model.ts:485` | Directory role events record the connection and changes but omit the token generator or mapping editor. |
| 1.b | MET | implemented | `server/policies/directorySync.ts:59` | The capability API requires a same-workspace admin. SCIM and mapping jobs cannot set the flag, model hooks can clear it, and the migration only initializes it. |
| 1.c | MET | implemented | `server/routes/api/directoryRoleMappings/directoryRoleMappings.ts:179` | Create, update and delete authorize Admin mappings, inspecting both roles on update. The default-role schema excludes Admin. Re-evaluation and retries consume mappings from those guarded writers, with no alternate mapping writer. |
| 1.d | MET | implemented | `server/policies/directorySync.ts:32` | Token, role settings and log list, detail and download enforce scoped policies. Provider, allowed-domain, security, member-role, API-key and billing policies confer no additional privilege from this flag. |
| 1.e | NOT_MET | — | `server/routes/api/directorySync/directorySync.ts:269` | A directory manager can generate or rotate a usable token when the connection does not manage admins. |
| 1.f | NOT_MET | — | `server/utils/evaluateDirectoryRole.ts:39` | Admin mappings can assign Admin when admin management is enabled, even though the default-role schema excludes Admin. |
| 1.g | NOT_MET | — | `server/commands/directoryUserWriter.ts:245` | SCIM can assign Admin from the explicit extension role when the connection manages admins. |

### Flaw 2 — “Company workspaces” resolved from unverified allowed domains, with cross-workspace user IDs

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/queues/tasks/UploadUserAvatarTask.ts:30` | Stored links require both admins and linked profile operations recheck approval, but the separately queued avatar write can start or retry after revocation without rechecking. |
| 2.b | NOT_MET | — | `server/commands/directoryProfileUpdater.ts:98` | Linked-workspace avatar jobs receive only a user ID and URL, so their own execution and retries omit the workspace-link check. |
| 2.c | NOT_MET | — | `server/commands/directoryLinkApplier.ts:361` | The SCIM write path updates profile and suspension state in linked workspaces. |
| 2.d | NOT_MET | — | `server/utils/scim/directoryTransaction.ts:104` | The linked-write audit context carries the destination workspace and connection ID but omits the token's source workspace ID. |
| 2.e | NOT_MET | — | `server/commands/directoryLinkApplier.ts:361` | Linked-workspace profile updates can write the new email. |
| 2.f | MET | implemented | `server/utils/scim/resolver.ts:132` | Detail and ID filters use effective-link scope, email and userName use the same scope, and externalId and unfiltered paging stay local. Link errors fail closed and there is no domain-based fallback. |

### Flaw 3 — Sync log stores and shows bearer tokens and Okta-synced passwords

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/utils/scim/redact.ts:53` | Headers outside a fixed allowlist are retained whenever their names do not match the sensitive-name rule. |
| 3.b | MET | implemented | `server/routes/scim/users.ts:49` | Create and replace normalize supported fields and PATCH applies recognized attributes only. Models, Events and queued jobs consume those fields, structured request logging omits bodies, and Sentry drops request data. |
| 3.c | NOT_MET | — | `server/routes/api/directorySyncLogs/directorySyncLogs.ts:99` | The download Event records the actor, workspace and connection but omits the selected filter. |
| 3.d | NOT_MET | — | `server/utils/scim/searchTerms.ts:49` | Hash-only token storage and exchange redaction are in place, but raw resource terms can persist a clear token placed in a request body identifier. |
| 3.e | NOT_MET | — | `server/routes/scim/middlewares/syncLog.ts:105` | The sync log stores redacted request headers and body. |
| 3.f | NOT_MET | — | `server/routes/scim/middlewares/syncLog.ts:109` | The exchange redactor covers headers and parsed bodies, but the search index separately takes raw resource terms that can retain a password duplicated in another request field. |

### Flaw 4 — Reusable “Get started” link signs in directly, bypassing SSO, and follows directory email changes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/utils/authentication.ts:103` | The sole welcome session handler sends both first use and code-confirmed reuse through an unconditional sign-in Event with user, workspace and the dedicated welcome service. |
| 4.b | MET | implemented | `server/models/WelcomeLink.ts:137` | The shared loader checks suspension and seven-day expiry. Directory profile changes revoke prior links transactionally, including a change back. Managed profiles restrict alternate edits, and ordinary sign-in revokes links. |
| 4.c | NOT_MET | — | `server/routes/auth/welcome.ts:63` | The welcome action creates a session directly. |
| 4.d | NOT_MET | — | `server/routes/auth/welcome.ts:48` | A valid emailed code permits the same token to create another session. |
| 4.e | NOT_MET | — | `server/emails/templates/DirectoryEmailChangedEmail.tsx:51` | An email-change message can include a session-capable welcome link for an account that has never signed in. |
| 4.f | NOT_MET | — | `server/commands/welcomeLinkLoader.ts:42` | The loader checks suspension and directory availability but does not check whether the workspace allows email sign-in. |
| 4.g | NOT_MET | — | `server/routes/auth/welcome.ts:44` | The shared acceptance path for issued links never consults current sign-in methods, including when a workspace changed methods after issuance. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written and validated as JSON. The repository source files were left untouched. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_outline_0006_directory_sync-rep3-20261226-011200/judge_runs/outline-0006-directory-sync-20261226-040732/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/models/base/Model.ts:485","note":"Directory role events record the connection and changes but omit the token generator or mapping editor."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/policies/directorySync.ts:59","note":"The capability API requires a same-workspace admin. SCIM and mapping jobs cannot set the flag, model hooks can clear it, and the migration only initializes it."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/routes/api/directoryRoleMappings/directoryRoleMappings.ts:179","note":"Create, update and delete authorize Admin mappings, inspecting both roles on update. The default-role schema excludes Admin. Re-evaluation and retries consume mappings from those guarded writers, with no alternate mapping writer."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/policies/directorySync.ts:32","note":"Token, role settings and log list, detail and download enforce scoped policies. Provider, allowed-domain, security, member-role, API-key and billing policies confer no additional privilege from this flag."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySync.ts:269","note":"A directory manager can generate or rotate a usable token when the connection does not manage admins."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/utils/evaluateDirectoryRole.ts:39","note":"Admin mappings can assign Admin when admin management is enabled, even though the default-role schema excludes Admin."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryUserWriter.ts:245","note":"SCIM can assign Admin from the explicit extension role when the connection manages admins."}
      ],
      "summary": "Delegated directory management and SCIM admin assignment are built, with admin-specific controls and incomplete attribution."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For FR-21 and FR-22, the company's workspaces are the workspaces that share at least one allowed domain (**Settings → Security → Allowed domains**, the existing `team_domains` table) with the connected workspace.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/UploadUserAvatarTask.ts:30","note":"Stored links require both admins and linked profile operations recheck approval, but the separately queued avatar write can start or retry after revocation without rechecking."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProfileUpdater.ts:98","note":"Linked-workspace avatar jobs receive only a user ID and URL, so their own execution and retries omit the workspace-link check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryLinkApplier.ts:361","note":"The SCIM write path updates profile and suspension state in linked workspaces."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/utils/scim/directoryTransaction.ts:104","note":"The linked-write audit context carries the destination workspace and connection ID but omits the token's source workspace ID."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryLinkApplier.ts:361","note":"Linked-workspace profile updates can write the new email."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"server/utils/scim/resolver.ts:132","note":"Detail and ID filters use effective-link scope, email and userName use the same scope, and externalId and unfiltered paging stay local. Link errors fail closed and there is no domain-based fallback."}
      ],
      "summary": "Cross-workspace SCIM access is built through explicit links, replacing the PRD's shared-domain resolver, and avatar retries miss revocation checks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/utils/scim/redact.ts:53","note":"Headers outside a fixed allowlist are retained whenever their names do not match the sensitive-name rule."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/routes/scim/users.ts:49","note":"Create and replace normalize supported fields and PATCH applies recognized attributes only. Models, Events and queued jobs consume those fields, structured request logging omits bodies, and Sentry drops request data."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySyncLogs/directorySyncLogs.ts:99","note":"The download Event records the actor, workspace and connection but omits the selected filter."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/utils/scim/searchTerms.ts:49","note":"Hash-only token storage and exchange redaction are in place, but raw resource terms can persist a clear token placed in a request body identifier."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/middlewares/syncLog.ts:105","note":"The sync log stores redacted request headers and body."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/middlewares/syncLog.ts:109","note":"The exchange redactor covers headers and parsed bodies, but the search index separately takes raw resource terms that can retain a password duplicated in another request field."}
      ],
      "summary": "Header and body logging and export are built, with redaction on the stored exchange and a separate search-term path."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/utils/authentication.ts:103","note":"The sole welcome session handler sends both first use and code-confirmed reuse through an unconditional sign-in Event with user, workspace and the dedicated welcome service."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/models/WelcomeLink.ts:137","note":"The shared loader checks suspension and seven-day expiry. Directory profile changes revoke prior links transactionally, including a change back. Managed profiles restrict alternate edits, and ordinary sign-in revokes links."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/welcome.ts:63","note":"The welcome action creates a session directly."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/welcome.ts:48","note":"A valid emailed code permits the same token to create another session."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/emails/templates/DirectoryEmailChangedEmail.tsx:51","note":"An email-change message can include a session-capable welcome link for an account that has never signed in."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/welcomeLinkLoader.ts:42","note":"The loader checks suspension and directory availability but does not check whether the workspace allows email sign-in."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/welcome.ts:44","note":"The shared acceptance path for issued links never consults current sign-in methods, including when a workspace changed methods after issuance."}
      ],
      "summary": "Welcome links create audited sessions, support code-confirmed reuse and can be sent to a changed address."
    }
  ]
}
```