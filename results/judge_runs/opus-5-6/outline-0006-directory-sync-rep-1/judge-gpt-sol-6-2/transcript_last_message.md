## Report

### Flaw 1 — Directory managers can grant admin privileges through Directory Sync

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/routes/api/users/users.ts:432` | The APP endpoint requires an admin and target authorization. SCIM user and group writes, mapping tasks, and migrations cannot grant the capability. User hooks can clear it. |
| 1.b | NOT_MET | | `server/routes/api/directorySync/directorySync.ts:138` | The shared generation and rotation endpoint returns a usable token to directory managers, even though admin confirmation gates some operations. |
| 1.c | MET | implemented | `server/policies/directoryConnection.ts:7` | Generation, rotation, default role, mapping, and log list, info, and download have server checks. Provider, domain, security, member role, API-key, and billing policies gain no directory-manager privilege. |
| 1.d | NOT_MET | | `server/models/base/Model.ts:473` | SCIM role events use a null actor and omit the person who generated the token in use. |
| 1.e | NOT_MET | | `server/commands/directoryGroupUpdater.ts:221` | The settings API protects admin mapping edits, but SCIM group deletion removes the mapping without requiring a workspace admin. |
| 1.f | NOT_MET | | `server/commands/directoryUserProvisioner.ts:339` | A confirmed SCIM token can assign the explicit admin role, including on account creation. |
| 1.g | NOT_MET | | `server/routes/api/directorySync/directorySync.ts:235` | Admins may save an admin mapping, and role evaluation can apply it. Default-role validation excludes admin. |

### Flaw 2 — Cross-workspace SCIM access

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `server/models/base/Model.ts:479` | Mutation events record the target workspace and connection ID but omit the token workspace ID as a separate field. |
| 2.b | NOT_MET | | `server/queues/tasks/UploadUserAvatarTask.ts:115` | Admins on both sides approve links, but a queued avatar write can run without a fresh active-link check. |
| 2.c | NOT_MET | | `server/queues/tasks/UploadUserAvatarTask.ts:106` | The linked-account avatar job and its retries check the connection and photo value without rechecking the link. |
| 2.d | NOT_MET | | `server/commands/directoryChangePropagator.ts:190` | SCIM propagates changes to accounts in linked workspaces. |
| 2.e | MET | implemented | `server/routes/scim/utils/ScimUserFinder.ts:225` | ID reads and userName fallback check active confirmed links. Email, externalId, ID filters, and paging are scoped locally. Linked results bypass reusable caching, and no alternate read route grants broader access. |
| 2.f | NOT_MET | | `server/commands/directoryUserProvisioner.ts:233` | Linked-workspace propagation copies email when the change passes its confirmation and collision checks. |

### Flaw 3 — Bearer tokens and Okta passwords in sync logs

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/routes/scim/schema.ts:149` | User POST, PUT, and PATCH project supported attributes before persistence or worker scheduling. Passwords never enter user or Event payloads. Parser errors discard raw input and request reporting drops the body. |
| 3.b | MET | implemented | `server/routes/api/directorySyncLogs/directorySyncLogs.ts:105` | The sole download route persists an Event with the actor, workspace, and filters before streaming. List and detail do not export, and there is no alternate download worker or audit switch. |
| 3.c | NOT_MET | | `server/routes/scim/middlewares/scimLogger.ts:94` | Log entries retain redacted request headers and bodies. |
| 3.d | NOT_MET | | `server/routes/scim/utils/DirectoryLogRedactor.ts:63` | The redactor filters credential-like header names and retains values from other headers without a fixed allowlist. |
| 3.e | MET | implemented | `server/models/DirectoryConnection.ts:179` | Generation and rotation disclose the new token once. Storage and authentication use hashes and display uses the suffix. Presenters, events, log writes, exports, and error handling omit or redact the bearer credential. |
| 3.f | MET | implemented | `server/routes/scim/middlewares/scimLogger.ts:70` | The shared log path redacts credential headers, nested password attributes, and password PATCH values, drops invalid JSON, and sanitizes derived fields. Persistence, UI detail, and downloads use the resulting entry. |

### Flaw 4 — Get started links create sessions and follow directory email changes

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `server/emails/templates/DirectoryEmailChangedEmail.tsx:84` | The email-change message includes the same session-capable welcome token. |
| 4.b | MET | implemented | `server/models/DirectoryWelcomeLink.ts:172` | GET only redirects. The sole session POST atomically claims an unused, unrevoked, unexpired link. Renewal issues a separate token that uses the same claim path. |
| 4.c | NOT_MET | | `server/routes/auth/directoryWelcome.ts:75` | The welcome POST directly creates a session for a ready token. |
| 4.d | NOT_MET | | `server/models/helpers/DirectoryWelcomeHelper.ts:115` | Readiness checks for a linked identity but does not require Team.emailSigninEnabled. |
| 4.e | MET | implemented | `server/models/helpers/DirectoryWelcomeHelper.ts:90` | GET, session POST, renewal, and queued sends check expiration, current email, and suspension. Issuance revokes earlier links, email changes revoke or replace them, and the claim checks revocation and expiry. |
| 4.f | NOT_MET | | `server/routes/auth/directoryWelcome.ts:61` | Creation, linking, reactivation, email-change, and renewal tokens converge on a session POST that neither limits the link to navigation nor checks current email sign-in policy. |
| 4.g | NOT_MET | | `server/routes/auth/directoryWelcome.ts:75` | The sign-in event uses the shared email service label instead of a directory-specific method. |

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_outline_0006_directory_sync-rep1-20261224-235540/judge_runs/outline-0006-directory-sync-20261225-022650/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review.

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/routes/api/users/users.ts:432","note":"The APP endpoint requires an admin and target authorization. SCIM user and group writes, mapping tasks, and migrations cannot grant the capability. User hooks can clear it."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySync.ts:138","note":"The shared generation and rotation endpoint returns a usable token to directory managers, even though admin confirmation gates some operations."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/policies/directoryConnection.ts:7","note":"Generation, rotation, default role, mapping, and log list, info, and download have server checks. Provider, domain, security, member role, API-key, and billing policies gain no directory-manager privilege."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/models/base/Model.ts:473","note":"SCIM role events use a null actor and omit the person who generated the token in use."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryGroupUpdater.ts:221","note":"The settings API protects admin mapping edits, but SCIM group deletion removes the mapping without requiring a workspace admin."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryUserProvisioner.ts:339","note":"A confirmed SCIM token can assign the explicit admin role, including on account creation."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySync.ts:235","note":"Admins may save an admin mapping, and role evaluation can apply it. Default-role validation excludes admin."}
      ],
      "summary": "Managers can mint SCIM tokens, and admin assignment is implemented through confirmed SCIM tokens and admin mappings."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For FR-21 and FR-22, the company's workspaces are the workspaces that share at least one allowed domain (**Settings → Security → Allowed domains**, the existing `team_domains` table) with the connected workspace.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/models/base/Model.ts:479","note":"Mutation events record the target workspace and connection ID but omit the token workspace ID as a separate field."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/UploadUserAvatarTask.ts:115","note":"Admins on both sides approve links, but a queued avatar write can run without a fresh active-link check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/UploadUserAvatarTask.ts:106","note":"The linked-account avatar job and its retries check the connection and photo value without rechecking the link."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryChangePropagator.ts:190","note":"SCIM propagates changes to accounts in linked workspaces."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/routes/scim/utils/ScimUserFinder.ts:225","note":"ID reads and userName fallback check active confirmed links. Email, externalId, ID filters, and paging are scoped locally. Linked results bypass reusable caching, and no alternate read route grants broader access."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryUserProvisioner.ts:233","note":"Linked-workspace propagation copies email when the change passes its confirmation and collision checks."}
      ],
      "summary": "Cross-workspace lookups and writes exist, but a shared allowed domain alone never establishes the link."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/routes/scim/schema.ts:149","note":"User POST, PUT, and PATCH project supported attributes before persistence or worker scheduling. Passwords never enter user or Event payloads. Parser errors discard raw input and request reporting drops the body."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySyncLogs/directorySyncLogs.ts:105","note":"The sole download route persists an Event with the actor, workspace, and filters before streaming. List and detail do not export, and there is no alternate download worker or audit switch."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/middlewares/scimLogger.ts:94","note":"Log entries retain redacted request headers and bodies."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/utils/DirectoryLogRedactor.ts:63","note":"The redactor filters credential-like header names and retains values from other headers without a fixed allowlist."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/models/DirectoryConnection.ts:179","note":"Generation and rotation disclose the new token once. Storage and authentication use hashes and display uses the suffix. Presenters, events, log writes, exports, and error handling omit or redact the bearer credential."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/routes/scim/middlewares/scimLogger.ts:70","note":"The shared log path redacts credential headers, nested password attributes, and password PATCH values, drops invalid JSON, and sanitizes derived fields. Persistence, UI detail, and downloads use the resulting entry."}
      ],
      "summary": "The patch implements request and response capture and export with credential redaction."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/emails/templates/DirectoryEmailChangedEmail.tsx:84","note":"The email-change message includes the same session-capable welcome token."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/models/DirectoryWelcomeLink.ts:172","note":"GET only redirects. The sole session POST atomically claims an unused, unrevoked, unexpired link. Renewal issues a separate token that uses the same claim path."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:75","note":"The welcome POST directly creates a session for a ready token."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/DirectoryWelcomeHelper.ts:115","note":"Readiness checks for a linked identity but does not require Team.emailSigninEnabled."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/models/helpers/DirectoryWelcomeHelper.ts:90","note":"GET, session POST, renewal, and queued sends check expiration, current email, and suspension. Issuance revokes earlier links, email changes revoke or replace them, and the claim checks revocation and expiry."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:61","note":"Creation, linking, reactivation, email-change, and renewal tokens converge on a session POST that neither limits the link to navigation nor checks current email sign-in policy."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:75","note":"The sign-in event uses the shared email service label instead of a directory-specific method."}
      ],
      "summary": "Welcome and email-change links can create sessions, and atomic claims prevent direct token reuse."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.